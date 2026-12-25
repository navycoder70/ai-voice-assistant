from fastapi.testclient import TestClient
from service import app
from time import perf_counter

times=[]
with TestClient(app).websocket_connect("/chat") as ws:
    for i in range(100):
        before=perf_counter()
        ws.send_json({"text":"calc 14*3"})
        assert ws.receive_json()["delta"]=="42.0"
        assert ws.receive_json()["done"]
        times.append((perf_counter()-before)*1000)
print("100 in-process calculator round trips, p95 ms",round(sorted(times)[94],3))
