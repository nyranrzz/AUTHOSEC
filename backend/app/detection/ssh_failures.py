from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from backend.app.parsers.ssh_parser import SSHLoginEvent


THRESHOLD = 5
WINDOW = timedelta(seconds=60)


@dataclass(frozen=True)
class SSHFailureAlert:
    host: str
    source_ip: str
    triggered_at: datetime
    evidence: tuple[SSHLoginEvent, ...]


def detect_ssh_failures(events: Iterable[SSHLoginEvent]) -> list[SSHFailureAlert]:
    failures = []
    for event in events:
        if event.outcome == "failure" and event.timestamp_utc is not None:
            when = datetime.fromisoformat(event.timestamp_utc)
            failures.append((when, event))

    failures.sort(key=lambda item: item[0])
    windows = defaultdict(lambda: deque(maxlen=THRESHOLD))
    alerts = []

    for when, event in failures:
        window = windows[(event.host, event.source_ip)]
        while window and when - window[0][0] > WINDOW:
            window.popleft()

        crosses_threshold = len(window) == THRESHOLD - 1
        window.append((when, event))

        if crosses_threshold:
            alerts.append(SSHFailureAlert(
                host=event.host,
                source_ip=event.source_ip,
                triggered_at=when,
                evidence=tuple(record for _, record in window),
            ))

    return alerts
