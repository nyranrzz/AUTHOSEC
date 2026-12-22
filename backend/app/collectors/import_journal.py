import argparse
import json
from datetime import datetime, timedelta, timezone
from getpass import getpass
from pathlib import Path

import psycopg
from backend.app.database import PG_DSN

from backend.app.parsers.ssh_parser import parse_ssh_login


EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

INSERT_EVENT = """
    INSERT INTO public.ssh_events
        (journal_cursor, occurred_at, host, username,
         source_ip, source_port, method, outcome)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (journal_cursor) DO NOTHING
"""


def import_entries(connection, lines):
    inserted = duplicates = skipped = 0
    last_cursor = None

    with connection.cursor() as db:
        for line in lines:
            entry = json.loads(line)
            last_cursor = entry["__CURSOR"]

            message = entry.get("MESSAGE")
            if not isinstance(message, str):
                skipped += 1
                continue

            occurred_at = EPOCH + timedelta(
                microseconds=int(entry["__REALTIME_TIMESTAMP"])
            )
            host = entry["_HOSTNAME"]
            process = entry.get("SYSLOG_IDENTIFIER", "")
            pid = entry.get("SYSLOG_PID") or entry.get("_PID", "")
            record = f"{occurred_at.isoformat()} {host} {process}[{pid}]: {message}"

            event = parse_ssh_login(record)
            if event is None:
                skipped += 1
                continue

            db.execute(INSERT_EVENT, (
                last_cursor, occurred_at, event.host, event.username,
                event.source_ip, event.source_port, event.method, event.outcome,
            ))
            if db.rowcount == 1:
                inserted += 1
            else:
                duplicates += 1

    return inserted, duplicates, skipped, last_cursor


def import_journal(connection, source):
    with source.open(encoding="utf-8") as journal:
        inserted, duplicates, skipped, _ = import_entries(connection, journal)
    return inserted, duplicates, skipped

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    args = parser.parse_args()

    with psycopg.connect(
        PG_DSN,
        password=getpass("Password for authosec_app: "),
    ) as connection:
        inserted, duplicates, skipped = import_journal(connection, args.source)

    print(f"Inserted: {inserted} | Duplicates: {duplicates} | Skipped: {skipped}")


if __name__ == "__main__":
    main()
