import pytest

from backend.app.collectors.file_collector import read_log_lines
from backend.app.parsers.ssh_parser import SSHLoginEvent, parse_ssh_login


FAILED_LOGIN = (
    "Dec  7 14:20:01 kali sshd[1842]: Failed password for invalid user "
    "demo from 192.0.2.10 port 51422 ssh2"
)

ACCEPTED_LOGIN = (
    "Dec  7 14:20:09 kali sshd[1851]: Accepted publickey for "
    "analyst from 192.0.2.20 port 51430 ssh2"
)

SERVICE_MESSAGE = (
    "Dec  7 14:19:55 kali sshd[1800]: Server listening on 0.0.0.0 port 22."
)


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        pytest.param(
            FAILED_LOGIN,
            SSHLoginEvent(
                timestamp_raw="Dec  7 14:20:01",
                host="kali",
                username="demo",
                source_ip="192.0.2.10",
                source_port=51422,
                method="password",
                outcome="failure",
            ),
            id="failed-password-invalid-user",
        ),
        pytest.param(
            ACCEPTED_LOGIN,
            SSHLoginEvent(
                timestamp_raw="Dec  7 14:20:09",
                host="kali",
                username="analyst",
                source_ip="192.0.2.20",
                source_port=51430,
                method="publickey",
                outcome="success",
            ),
            id="accepted-publickey",
        ),
    ],
)
def test_parse_ssh_login(line, expected):
    assert parse_ssh_login(line) == expected


@pytest.mark.parametrize(
    "line",
    [
        pytest.param(SERVICE_MESSAGE, id="service-message"),
        pytest.param(
            FAILED_LOGIN.replace("192.0.2.10", "999.0.2.10"),
            id="invalid-ip",
        ),
        pytest.param(FAILED_LOGIN.replace("51422", "0"), id="port-zero"),
        pytest.param(FAILED_LOGIN.replace("51422", "65536"), id="port-too-high"),
    ],
)
def test_parser_skips_unsupported_or_invalid_lines(line):
    assert parse_ssh_login(line) is None


def test_collector_and_parser_handle_mixed_log(tmp_path):
    source = tmp_path / "ssh.log"
    source.write_text(
        "\n".join([FAILED_LOGIN, "", SERVICE_MESSAGE, ACCEPTED_LOGIN]) + "\n",
        encoding="utf-8",
    )

    records = list(read_log_lines(source))
    assert records == [FAILED_LOGIN, SERVICE_MESSAGE, ACCEPTED_LOGIN]

    events = []
    for record in records:
        event = parse_ssh_login(record)
        if event is not None:
            events.append(event)

    assert [(event.username, event.outcome) for event in events] == [
        ("demo", "failure"),
        ("analyst", "success"),
    ]
