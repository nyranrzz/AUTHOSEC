import pytest

from backend.app.parsers.ssh_parser import parse_ssh_login


@pytest.mark.parametrize("process", ["sshd", "sshd-session", "sshd-auth"])
def test_journal_login_with_compact_timezone(process):
    line = (
        f"2026-12-07T18:20:01.123456+0400 kali {process}[2450]: "
        "Accepted publickey for analyst from 192.0.2.20 port 51430 ssh2"
    )

    event = parse_ssh_login(line)

    assert event is not None
    assert event.timestamp_utc == "2026-12-07T14:20:01.123456Z"
    assert event.username == "analyst"
    assert event.outcome == "success"
