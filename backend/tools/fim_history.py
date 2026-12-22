"""Record changes since the last scan and show recent file-integrity events."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import sys

import psycopg

from backend.app.stored_alerts import open_connection
from backend.tools.file_integrity import file_changes, load_baseline, scan


def get_scope(root, path):
    if not root.is_dir() or path.resolve().is_relative_to(root):
        raise ValueError("Select a monitored directory and an external baseline file.")
    baseline = load_baseline(root, path)
    host = socket.gethostname()
    identity = json.dumps([host, str(root), baseline], sort_keys=True, separators=(",", ":"))
    return host, hashlib.sha256(identity.encode("ascii")).hexdigest(), baseline


def record(conn, root, host, key, baseline):
    # Serialize scans of this baseline before reading the previous committed state.
    conn.execute("SELECT pg_advisory_xact_lock(%s::bigint)",
                 (int.from_bytes(bytes.fromhex(key[:16]), signed=True, byteorder="big"),))
    previous = baseline.copy()
    last_rows = conn.execute("""
        SELECT DISTINCT ON (relative_path) relative_path, after_sha256
        FROM public.fim_events WHERE scope_key = %s
        ORDER BY relative_path, id DESC
    """, (key,))
    for stored_name, digest in last_rows:
        name = os.fsdecode(bytes(stored_name))
        if digest is None:
            previous.pop(name, None)
        else:
            previous[name] = digest

    current = scan(root)
    events = []
    for name, kind in file_changes(previous, current):
        before, after = previous.get(name), current.get(name)
        if after == baseline.get(name):
            kind = "RESTORED"
        # Persist only paths and digests, so file contents stay on the host.
        root_display = str(root).encode("utf-8", errors="backslashreplace").decode("utf-8")
        events.append((key, host, root_display, os.fsencode(name), kind, before, after))
    if events:
        with conn.cursor() as cursor:
            cursor.executemany("""
                INSERT INTO public.fim_events
                    (scope_key, source_host, root_dir, relative_path, kind, before_sha256, after_sha256)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, events)
    return [(row[4], os.fsdecode(row[3])) for row in events]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "history"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("baseline", type=Path)
    args = parser.parse_args()
    try:
        root = args.directory.resolve(strict=True)
        host, key, baseline = get_scope(root, args.baseline)
        with open_connection() as conn:
            if args.command == "record":
                events = record(conn, root, host, key, baseline)
            else:
                rows = conn.execute("""
                    SELECT id, observed_at, kind, relative_path
                    FROM public.fim_events WHERE scope_key = %s ORDER BY id DESC LIMIT 20
                """, (key,)).fetchall()
        if args.command == "record":
            for kind, name in events:
                print(kind, json.dumps(name))
            print("Yeni qeyd:", len(events))
        else:
            for event_id, observed_at, kind, name in rows:
                print(event_id, observed_at.isoformat(), kind, json.dumps(os.fsdecode(bytes(name))))
            if not rows:
                print("No history yet.")
        return 0
    except (OSError, ValueError, psycopg.Error) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
