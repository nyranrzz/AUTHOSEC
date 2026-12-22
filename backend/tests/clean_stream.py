"""Exercise committed notifications only inside verify-clean's disposable DB."""
import json
import os
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.collectors.import_journal import import_entries
from backend.app.main import app
from backend.app.stored_alerts import open_connection


def check():
    if not os.environ.get("AUTHOSEC_DB_PORT") or not __debug__:
        raise RuntimeError("Run via deploy/verify-clean.sh without Python optimization")
    host = "fixture-" + uuid4().hex
    lines = [
        json.dumps({
            "__CURSOR": f"{host}-{i}",
            "__REALTIME_TIMESTAMP": str(946684800000000 + i * 10000000),
            "_HOSTNAME": host,
            "SYSLOG_IDENTIFIER": "sshd",
            "_PID": "1200",
            "MESSAGE": f"Failed password for demo from 192.0.2.50 port {51000+i} ssh2",
        }) for i in range(5)
    ]
    with TestClient(app) as client, client.websocket_connect(
        "/ws/alerts", headers={"origin": "http://127.0.0.1:5173"}
    ) as ws:
        assert ws.receive_text() == "ready"
        with open_connection() as db:
            assert import_entries(db, lines)[:3] == (5, 0, 0)
            assert import_entries(db, lines)[:3] == (0, 5, 0)
        assert ws.receive_text() == "changed"
        response = client.get("/api/v1/alerts")
        response.raise_for_status()
        alert, = [row for row in response.json() if row["host"] == host]
        detail = client.get(f"/api/v1/alerts/{alert['id']}")
        detail.raise_for_status()
        assert [e["source_port"] for e in detail.json()["evidence"]] == list(range(51000, 51005))
        with open_connection() as db:
            db.execute("""
                INSERT INTO public.fim_events
                    (scope_key, source_host, root_dir, relative_path, kind)
                VALUES (%s, %s, '/demo', %s, 'MODIFIED')
            """, (host, host, b"example.txt"))
        assert ws.receive_text() == "fim_changed"
        files = client.get("/api/v1/fim/events", params={"kind": "MODIFIED"})
        files.raise_for_status()
        assert files.json()[0]["relative_path"] == "example.txt"
    print("PASS: synthetic collector, replay, both notifications, alert detail and file filter")


if __name__ == "__main__":
    check()
