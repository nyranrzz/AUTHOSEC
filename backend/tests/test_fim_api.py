from contextlib import nullcontext
import os

from fastapi.testclient import TestClient
import pytest

from backend.app import fim_api, main


@pytest.mark.skipif(os.environ.get("AUTHOSEC_TEST_POSTGRES") != "1", reason="PostgreSQL integration")
def test_fim_api(monkeypatch):
    with fim_api.open_connection() as conn, conn.transaction(force_rollback=True):
        monkeypatch.setattr(fim_api, "open_connection", lambda: nullcontext(conn))
        ids = []
        for kind in ("MODIFIED", "RESTORED"):
            row = conn.execute("""
                INSERT INTO public.fim_events
                    (scope_key, source_host, root_dir, relative_path, kind)
                VALUES ('step29-test', 'step29', '/demo', %s, %s) RETURNING id
            """, (b'settings.conf', kind)).fetchone()
            ids.append(row[0])

        with TestClient(main.app) as client:
            path = "/api/v1/fim/events"
            page = client.get(path, params={"before_id": ids[1] + 1, "limit": 2})
            assert page.status_code == 200
            assert [e["id"] for e in page.json()] == ids[::-1]
            assert page.json()[0]["relative_path"] == "settings.conf"
            filtered = client.get(path, params={"before_id": ids[1], "kind": "MODIFIED", "limit": 1})
            assert filtered.status_code == 200
            assert filtered.json()[0]["id"] == ids[0]
            assert client.get(path, params={"kind": "OTHER"}).status_code == 422
            assert client.get(path, params={"limit": 101}).status_code == 422
            assert client.get(path, params={"before_id": 1}).json() == []
