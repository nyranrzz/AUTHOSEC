from collections.abc import Iterator
from pathlib import Path


def read_log_lines(path: Path) -> Iterator[str]:
    """Yield each non-empty log line from a UTF-8 file."""
    with path.open("r", encoding="utf-8") as log_file:
        for line in log_file:
            record = line.rstrip("\r\n")
            if record.strip():
                yield record
