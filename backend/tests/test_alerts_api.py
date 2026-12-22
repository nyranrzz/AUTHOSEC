from pathlib import Path
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend.app import main


client = TestClient(main.app)
DEMO_LOG = Path(__file__).parent / "fixtures" / "ssh-alert-demo.txt"


def test_alert_contains_the_five_failed_events(monkeypatch):
    monkeypatch.setattr(main, "LOG_SOURCE", DEMO_LOG)

    response = client.get("/api/v1/alerts")

    assert response.status_code == 200
    alert, = response.json()
    assert alert["host"] == "kali"
    assert alert["source_ip"] == "192.0.2.10"
    assert datetime.fromisoformat(alert["triggered_at"]) == datetime(
        2026, 12, 7, 14, 21, tzinfo=timezone.utc
    )

    evidence = alert["evidence"]
    assert [event["source_port"] for event in evidence] == [
        51001, 51002, 51003, 51005, 51006,
    ]
    assert all(event["outcome"] == "failure" for event in evidence)


def test_four_failures_return_no_alert(tmp_path, monkeypatch):
    source = tmp_path / "four-failures.log"
    lines = DEMO_LOG.read_text(encoding="utf-8").splitlines()
    source.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
    monkeypatch.setattr(main, "LOG_SOURCE", source)

    response = client.get("/api/v1/alerts")

    assert response.status_code == 200
    assert response.json() == []


def test_missing_alert_source_returns_503(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "LOG_SOURCE", tmp_path / "missing.log")

    response = client.get("/api/v1/alerts")

    assert response.status_code == 503
