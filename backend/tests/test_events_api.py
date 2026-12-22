from fastapi.testclient import TestClient

from backend.app import main


client = TestClient(main.app)


def test_events_returns_parsed_logins(tmp_path, monkeypatch):
    source = tmp_path / "ssh.log"
    source.write_text(
        "Dec  7 14:20:01 kali sshd[1842]: Failed password for invalid user "
        "demo from 192.0.2.10 port 51422 ssh2\n"
        "Dec  7 14:20:09 kali sshd[1851]: Accepted publickey for "
        "analyst from 192.0.2.20 port 51430 ssh2\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(main, "LOG_SOURCE", source)

    response = client.get("/api/v1/events")

    assert response.status_code == 200
    events = response.json()
    assert [(event["username"], event["outcome"]) for event in events] == [
        ("demo", "failure"),
        ("analyst", "success"),
    ]
    assert events[0]["source_port"] == 51422


def test_events_returns_empty_list_for_service_message(tmp_path, monkeypatch):
    source = tmp_path / "ssh.log"
    source.write_text(
        "Dec  7 14:19:55 kali sshd[1800]: Server listening on 0.0.0.0 port 22.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(main, "LOG_SOURCE", source)

    response = client.get("/api/v1/events")

    assert response.status_code == 200
    assert response.json() == []


def test_events_reports_missing_source(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "LOG_SOURCE", tmp_path / "missing.log")

    response = client.get("/api/v1/events")

    assert response.status_code == 503
    assert response.json()["detail"] == "SSH log source is unavailable."
