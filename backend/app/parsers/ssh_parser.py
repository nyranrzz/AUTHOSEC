import re
from dataclasses import dataclass
from ipaddress import ip_address
from datetime import datetime, timezone

@dataclass(frozen=True)
class SSHLoginEvent:
    timestamp_raw: str
    host: str
    username: str
    source_ip: str
    source_port: int
    method: str
    outcome: str
    timestamp_utc: str | None = None

LOGIN_PATTERN = re.compile(
    r"(?P<timestamp>"
    r"[A-Z][a-z]{2} +\d{1,2} \d{2}:\d{2}:\d{2}|"
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:?\d{2})) "
    r"(?P<host>\S+) sshd(?:-session|-auth)?\[\d+\]: "
    r"(?P<action>Failed|Accepted) "
    r"(?P<method>password|publickey|keyboard-interactive(?:/pam)?) "
    r"for (?:invalid user )?(?P<username>\S+) "
    r"from (?P<ip>\S+) port (?P<port>[0-9]{1,5}) ssh2(?:: .+)?"
)


def parse_ssh_login(line: str) -> SSHLoginEvent | None:
    match = LOGIN_PATTERN.fullmatch(line)
    if match is None:
        return None

    try:
        address = ip_address(match["ip"])
    except ValueError:
        return None

    port = int(match["port"])
    if not 1 <= port <= 65535:
        return None

    timestamp_raw = match["timestamp"]
    timestamp_utc = None

    if timestamp_raw[0].isdigit():
        try:
            parsed_time = datetime.fromisoformat(timestamp_raw)
        except ValueError:
            return None

        timestamp_utc = (
            parsed_time.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )

    return SSHLoginEvent(
        timestamp_raw=timestamp_raw,
        timestamp_utc=timestamp_utc,
        host=match["host"],
        username=match["username"],
        source_ip=str(address),
        source_port=port,
        method=match["method"],
        outcome="success" if match["action"] == "Accepted" else "failure",
    )
