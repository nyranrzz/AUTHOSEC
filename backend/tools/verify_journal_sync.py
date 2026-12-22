"""Compare a sample of local journalctl JSON lines with persisted SSH events."""
import json
import sys
from datetime import timezone

from backend.app.stored_alerts import open_connection


def read_cursors(source):
    cursors = set()
    for number, line in enumerate(source, start=1):
        if not line.strip():
            continue
        entry = json.loads(line)
        cursor = entry.get("__CURSOR") if isinstance(entry, dict) else None
        if not isinstance(cursor, str) or not cursor:
            raise ValueError(f"Missing __CURSOR on line {number}.")
        cursors.add(cursor)
    return sorted(cursors)


def main():
    try:
        cursors = read_cursors(sys.stdin)
    except ValueError as exc:
        print(f"Could not read journal output: {exc}", file=sys.stderr)
        return 1

    if not cursors:
        print("No readable SSH journal entries in the selected interval.")
        return 2

    with open_connection() as conn:
        count, last_time = conn.execute(
            """
            SELECT count(*), max(occurred_at)
            FROM public.ssh_events
            WHERE journal_cursor = ANY(%s::text[])
            """,
            (cursors,),
        ).fetchone()

    print(f"Journal entries checked: {len(cursors)}")
    print(f"Stored SSH events with matching cursors: {count}")
    if count:
        print("Last match (UTC):", last_time.astimezone(timezone.utc).isoformat())
        print("PASS — local SSH event found in the database.")
        return 0
    print("No match. The sample does not confirm SSH ingestion.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
