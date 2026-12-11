from fastapi.testclient import TestClient

from app.main import app


def test_api_and_websocket_roundtrip():
    with TestClient(app) as c:
        assert c.get("/api/health").json() == {"status": "ok"}
        assert c.get("/api/world").json()["width"] == 96
        animals = c.get("/api/animals").json()
        assert animals
        with c.websocket_connect("/api/ws") as ws:
            welcome = ws.receive_json()
            assert welcome["type"] == "welcome"
            aid = welcome["animals"][0]["id"]
            ws.send_json({"type": "follow", "id": aid})
            upd = ws.receive_json()
            assert upd["animal"]["status"] == "following"
