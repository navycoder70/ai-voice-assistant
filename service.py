"""Single-user local gateway. No audio files or credentials are written."""
import os, json, sqlite3, re, asyncio, time
from datetime import datetime
from typing import Protocol
from pathlib import Path
import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Response, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(title="Yankı · Local gateway")
CLOCK = time.perf_counter


class LanguageModelProvider(Protocol):
    def stream(self, messages: list[dict]): ...


class SpeechToTextProvider(Protocol):
    async def transcribe(self, audio: bytes) -> str: ...


class TextToSpeechProvider(Protocol):
    async def synthesize(self, text: str) -> bytes: ...


class MemoryProvider(Protocol):
    def save(self, role: str, text: str): ...
    def recent(self) -> list: ...


class ToolProvider(Protocol):
    def __call__(self, text: str) -> str: ...


class Memory:
    def __init__(self, limit=12):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE messages(role,text)")
        self.limit = min(40,max(0,limit))

    def save(self, role, text):
        self.db.execute("INSERT INTO messages VALUES (?,?)",(role,text))
        self.db.execute("DELETE FROM messages WHERE rowid NOT IN (SELECT rowid FROM messages ORDER BY rowid DESC LIMIT ?)",(self.limit,))

    def recent(self):
        return [dict(role=r,content=x) for r,x in self.db.execute("SELECT role,text FROM messages ORDER BY rowid")]


def calculate(text):
    m=re.fullmatch(r"\s*(-?\d{1,9}(?:\.\d{1,6})?)\s*([+*/-])\s*(-?\d{1,9}(?:\.\d{1,6})?)\s*",text)
    if not m:
        raise ValueError("Expected two numbers")
    a,b=float(m[1]),float(m[3])
    if m[2]=="/" and b==0:
        raise ValueError("Division by zero")
    return str({"+":lambda:a+b,"-":lambda:a-b,"*":lambda:a*b,"/":lambda:a/b}[m[2]]())


def search(text):
    docs=json.loads(Path("web/knowledge.json").read_text("utf8"))
    terms=set(text.lower().split())
    return "\n".join(r for r in docs if terms.intersection(r.lower().split())) or "No match"


TOOLS={"calc":calculate,"time":lambda _:datetime.now().astimezone().isoformat(),"search":search}


class Compatible:
    async def stream(self, messages):
        base=os.getenv("LLM_URL","http://localhost:11434/v1").rstrip("/")
        body=dict(model=os.getenv("LLM_MODEL","llama3.2"),messages=messages,stream=True,
                  stream_options={"include_usage":True},max_tokens=400)
        headers={"Authorization":"Bearer "+os.getenv("LLM_KEY","local")}
        async with httpx.AsyncClient(timeout=30) as client:
            async with client.stream("POST",base+"/chat/completions",json=body,headers=headers) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"): continue
                    if line[5:].strip()=="[DONE]": break
                    event=json.loads(line[5:])
                    if event.get("usage"): yield event["usage"]
                    if event.get("choices"):
                        piece=event["choices"][0]["delta"].get("content")
                        if piece: yield piece


class Whisper:
    async def transcribe(self,audio):
        async with httpx.AsyncClient(timeout=30) as client:
            r=await client.post(os.environ["STT_URL"],headers={"Authorization":"Bearer "+os.getenv("STT_KEY","local")},
              data={"model":os.getenv("STT_MODEL","whisper-1")},files={"file":("audio.webm",audio,"audio/webm")})
            r.raise_for_status()
            return r.json()["text"]


class Eleven:
    async def synthesize(self,text):
        async with httpx.AsyncClient(timeout=30) as client:
            r=await client.post("https://api.elevenlabs.io/v1/text-to-speech/"+os.environ["VOICE_ID"],
             headers={"xi-api-key":os.environ["ELEVEN_KEY"]},json={"text":text,"model_id":"eleven_multilingual_v2"})
            r.raise_for_status()
            return r.content


class Speech(BaseModel):
    text: str=Field(min_length=1,max_length=1500)


def same_origin(req):
    return req.headers.get("origin") in (None,"http://"+req.headers["host"],"https://"+req.headers["host"])


@app.post("/transcribe")
async def transcribe(req:Request):
    if not same_origin(req) or not os.getenv("STT_URL"): raise HTTPException(403)
    if not req.headers.get("content-type","").startswith("audio/webm"): raise HTTPException(415)
    data=bytearray()
    async for chunk in req.stream():
        data.extend(chunk)
        if len(data)>4000000: raise HTTPException(413)
    return {"text":await Whisper().transcribe(bytes(data))}


@app.post("/speak")
async def speak(body:Speech,req:Request):
    if not same_origin(req) or not os.getenv("ELEVEN_KEY") or not os.getenv("VOICE_ID"): raise HTTPException(403)
    return Response(await Eleven().synthesize(body.text),media_type="audio/mpeg",headers={"Cache-Control":"no-store"})


model=Compatible()


@app.websocket("/chat")
async def chat(ws:WebSocket):
    if not same_origin(ws):
        await ws.close(code=1008)
        return
    await ws.accept()
    memory=Memory()
    try:
        while True:
            data=await ws.receive_json()
            if not isinstance(data,dict) or not isinstance(data.get("text"),str) or not 0<len(data["text"])<=1500:
                await ws.send_json({"error":"Invalid message"})
                continue
            text=data["text"]
            start=CLOCK()
            tool,_,arg=text.partition(" ")
            output=""
            usage={}
            try:
                if tool in TOOLS:
                    output=TOOLS[tool](arg)
                    await ws.send_json({"delta":output,"tool":tool,"tool_ms":(CLOCK()-start)*1000})
                else:
                    async with asyncio.timeout(45):
                        async for part in model.stream(memory.recent()+[dict(role="user",content=text)]):
                            if isinstance(part,dict): usage=part
                            else:
                                output+=part
                                await ws.send_json({"delta":part})
                    if not output: raise ValueError()
                memory.save("user",text)
                memory.save("assistant",output)
                cost=None
                if usage and os.getenv("INPUT_PER_MILLION") and os.getenv("OUTPUT_PER_MILLION"):
                    cost=(usage["prompt_tokens"]*float(os.environ["INPUT_PER_MILLION"])+usage["completion_tokens"]*float(os.environ["OUTPUT_PER_MILLION"]))/1e6
                await ws.send_json({"estimate_usd":cost,"done":True,"ms":round((CLOCK()-start)*1000,2),"usage":usage})
            except (KeyError,ValueError,TimeoutError,httpx.HTTPError):
                await ws.send_json({"error":"Tool or provider unavailable. Check configuration or retry."})
    except WebSocketDisconnect:
        pass
    finally:
        memory.db.close()


app.mount("/",StaticFiles(directory="web",html=True),name="site")
