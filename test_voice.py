from fastapi.testclient import TestClient
import service
import pytest


def test_memory_and_tools():
    m=service.Memory(1)
    m.save("user","A")
    m.save("assistant","B")
    assert m.recent()==[{"role":"assistant","content":"B"}]
    assert service.calculate("3 * 4")=="12.0"
    for s in ["1/0","exec()","2**3"]:
        with pytest.raises(ValueError):service.calculate(s)


def test_stream(monkeypatch):
    class Fake:
        async def stream(self,messages):
            assert messages[-1]["content"]=="hello"
            yield "ok"
    monkeypatch.setattr(service,"model",Fake())
    with TestClient(service.app).websocket_connect("/chat") as ws:
        for text,expected in [("calc 6*7","42.0"),("hello","ok")]:
            ws.send_json({"text":text})
            assert ws.receive_json()["delta"]==expected
            assert ws.receive_json()["done"]
        ws.send_json({"text":"calc 1/0"})
        assert "error" in ws.receive_json()


def test_origin():
    assert TestClient(service.app).post("/speak",json={"text":"x"},headers={"origin":"https://example.org"}).status_code==403
