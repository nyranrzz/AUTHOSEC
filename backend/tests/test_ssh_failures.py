from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from backend.app.detection.ssh_failures import detect_ssh_failures
from backend.app.parsers.ssh_parser import SSHLoginEvent


START = datetime(2026, 12, 7, 14, 20, tzinfo=timezone.utc)


def login(seconds):
    stamp = (START + timedelta(seconds=seconds)).isoformat()
    return SSHLoginEvent(
        timestamp_raw=stamp, timestamp_utc=stamp, host="kali",
        username="demo", source_ip="192.0.2.10", source_port=51422,
        method="password", outcome="failure",
    )


@pytest.mark.parametrize(("seconds", "expected"), [
    ([0, 10, 20, 30], 0),
    ([0, 10, 20, 30, 60], 1),
    ([0, 10, 20, 30, 60.000001], 0),
    ([0, 1, 2, 3, 4, 5], 1),
    ([0, 1, 2, 3, 4, 70, 71, 72, 73, 74], 2),
])
def test_threshold(seconds, expected):
    assert len(detect_ssh_failures(login(s) for s in seconds)) == expected


@pytest.mark.parametrize("change", [
    {"host": "server-2"},
    {"source_ip": "192.0.2.20"},
    {"outcome": "success"},
    {"timestamp_utc": None},
])
def test_unrelated_fifth_event(change):
    events = [login(s) for s in range(4)]
    events.append(replace(login(4), **change))
    assert detect_ssh_failures(events) == []


def test_alert_contains_ordered_evidence():
    events = [login(s) for s in (0, 10, 20, 30, 60)]
    alert, = detect_ssh_failures(reversed(events))
    assert (alert.host, alert.source_ip) == ("kali", "192.0.2.10")
    assert alert.triggered_at == START + timedelta(seconds=60)
    assert alert.evidence == tuple(events)
