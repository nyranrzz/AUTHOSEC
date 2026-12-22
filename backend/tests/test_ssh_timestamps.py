import pytest

from backend.app.parsers.ssh_parser import parse_ssh_login


SSH_MESSAGE = (
    " kali sshd[1842]: Failed password for invalid user "
    "demo from 192.0.2.10 port 51422 ssh2"
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Dec  7 14:20:01", None),
        ("2027-01-01T00:00:10+04:00", "2026-12-31T20:00:10Z"),
        ("2026-12-07T14:20:01Z", "2026-12-07T14:20:01Z"),
        ("2026-12-07T14:20:01.123456Z", "2026-12-07T14:20:01.123456Z"),
    ],
)
def test_ssh_event_preserves_raw_time_and_normalizes_utc(raw, expected):
    event = parse_ssh_login(raw + SSH_MESSAGE)

    assert event is not None
    assert event.timestamp_raw == raw
    assert event.timestamp_utc == expected


def test_invalid_calendar_date_is_skipped():
    event = parse_ssh_login("2026-02-30T14:20:01Z" + SSH_MESSAGE)

    assert event is None
