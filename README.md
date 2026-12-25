# Yankı · Voice assistant

[Live demo](https://navycoder70.github.io/yanki/?lang=en) · [Türkçe](README.tr.md) · [Review](ENGINEERING_REVIEW.md)

Try “Yankı, son 12 haftada satışları düşen mağazaları göster”, “July forecast”, “Kargo”, “24 * 8”, “note: buy coffee” or “task: send report”. Use Notes or Tasks to list saved entries. Only explicit confirmation writes a note or task. Weather asks before requesting Ankara data from [Open-Meteo](https://open-meteo.com/). Browser speech recognition can use a browser-managed cloud service. Text works without a microphone.

![Desktop](docs/desktop.png)

## Architecture

Browser recognition → character-trigram nearest centroid → read-only tools / optional WebSocket → speech synthesis

## Run locally

Install Python 3.12 and Node 20. Run `pip install -r requirements.txt`, `python train.py`, `node verify-model.js`, `python -m pytest -q` and `python -m uvicorn service:app`. Open http://127.0.0.1:8000/?server=1 for model fallback. For Compose copy .env.example to .env and run `docker compose up --build`. For direct Python runs use exported environment variables and a localhost LLM_URL. Keep the service loopback only.

## Protocol & privacy

Send `{"text":"calc 8*6"}` to WS /chat. Commands calc, time and search run in the gateway. Other text streams from an OpenAI-compatible /v1 endpoint, including local Ollama. Delta frames precede done, elapsed milliseconds and usage when available. Set INPUT_PER_MILLION and OUTPUT_PER_MILLION for a simple USD estimate excluding audio fees and cache discounts. No prices are assumed. The last 12 messages live in per-socket in-memory SQLite. Stopping closes that session.

POST /transcribe accepts up to 4 MB of WebM for a configured Whisper-compatible STT_URL. POST /speak accepts a text field and needs ELEVEN_KEY and an authorized VOICE_ID. Only enable provider controls when authorized to send data and pay for requests. Device choice controls waveform and Whisper capture. Browser speech recognition may choose its own device. History is opt-in and local. Recap is extractive. Delete history clears notes and tasks too.

## Evidence

16/16 curated bilingual commands classified correctly across four known intents. Inspect web/intent.json and train.py. The sample is tiny and excludes open-world false activations. Case data are fixed synthetic excerpts from the Atlas evaluation, Mercek dialog and Pusula trace. No live enterprise service is connected. Run python benchmark.py for 100 local calculator round trips. No microphone or provider latency is inferred from this benchmark.

## Verification

3 Python tests passed. 16/16 labeled routing cases matched, with browser parity. Calculator p95 was 1.987 ms on 100 local in-process calls.

Live cloud TTS, STT, microphone hardware and local LLM output were not tested. Add independent intent evaluation, production authentication and persistent opt-in sessions before multi-user use.

[Mobile screenshot](docs/mobile.png)
