import os
from contextlib import nullcontext
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app import main, stored_alerts


@pytest.mark.skipif(
    os.environ.get("AUTHOSEC_TEST_POSTGRES") != "1",
    reason="Set AUTHOSEC_TEST_POSTGRES=1 to run the PostgreSQL integration test",
)
def test_stored_alert_list_and_detail(monkeypatch):
    monkeypatch.setenv("AUTHOSEC_EVENT_SOURCE", "postgres")
    host = "step18-" + uuid4().hex

    with stored_alerts.open_connection() as conn, conn.transaction(force_rollback=True):
        # Calls from TestClient see the uncommitted fixture in this transaction.
        monkeypatch.setattr(stored_alerts, "open_connection", lambda: nullcontext(conn))
        conn.execute("""
            INSERT INTO public.ssh_events
                (journal_cursor, occurred_at, host, username, source_ip,
                 source_port, method, outcome)
            SELECT %s::text || i, TIMESTAMPTZ '2000-01-01 00:00:00+00'
                   + i * interval '15 seconds', %s, 'demo', '192.0.2.77',
                   51000 + i, 'password', 'failure'
            FROM generate_series(0, 4) AS i
        """, (host, host))
        alert_id, = conn.execute("""
            SELECT id FROM public.ssh_alerts
            WHERE rule_id = 'ssh.failed_login_burst.v1' AND trigger_cursor = %s
        """, (host + "4",)).fetchone()

        with TestClient(main.app) as client:
            detail = client.get(f"/api/v1/alerts/{alert_id}")
            assert detail.status_code == 200, detail.text
            alert = detail.json()
            assert (alert["id"], alert["rule_id"], alert["host"]) == (
                alert_id, "ssh.failed_login_burst.v1", host,
            )
            assert [e["source_port"] for e in alert["evidence"]] == list(range(51000, 51005))

            page = client.get("/api/v1/alerts", params={"limit": 1})
            assert page.status_code == 200, page.text
            assert page.json() == [alert]
            assert client.get("/api/v1/alerts/9223372036854775807").status_code == 404
            assert client.get("/api/v1/alerts?limit=0").status_code == 422
