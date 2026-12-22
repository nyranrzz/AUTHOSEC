import subprocess
from pathlib import Path

import psycopg
from backend.app.database import PG_DSN

from .import_journal import import_entries
import os

def sync_journal(connection):
    machine_id = Path("/etc/machine-id").read_text().strip()
    source_name = f"{machine_id}:ssh"

    connection.execute(
        """
        INSERT INTO public.collector_positions (source_name)
        VALUES (%s)
        ON CONFLICT (source_name) DO NOTHING
        """,
        (source_name,),
    )

    position = connection.execute(
        """
        SELECT last_cursor
        FROM public.collector_positions
        WHERE source_name = %s
        FOR UPDATE
        """,
        (source_name,),
    ).fetchone()[0]

    command = [
        "/usr/bin/journalctl", "--system", "--no-pager", "--quiet",
        "-o", "json", "-t", "sshd", "-t", "sshd-session", "-t", "sshd-auth",
    ]
    if os.environ.get("AUTHOSEC_JOURNAL_DIRECT") != "1":
        command = ["sudo", "-n", *command]

    if position is None:
        command.extend(["--since", "7 days ago"])
    else:
        command.append(f"--after-cursor={position}")

    with subprocess.Popen(
        command, stdout=subprocess.PIPE, text=True, encoding="utf-8"
    ) as process:
        inserted, duplicates, skipped, last_cursor = import_entries(
            connection, process.stdout
        )
        if process.wait() != 0:
            raise RuntimeError("journalctl failed.")

    if last_cursor is not None:
        connection.execute(
            """
            UPDATE public.collector_positions
            SET last_cursor = %s
            WHERE source_name = %s
            """,
            (last_cursor, source_name),
        )

    return inserted, duplicates, skipped


def main():
    with psycopg.connect(
        PG_DSN,
    ) as connection:
        inserted, duplicates, skipped = sync_journal(connection)

    print(f"Inserted: {inserted} | Duplicates: {duplicates} | Skipped: {skipped}")


if __name__ == "__main__":
    main()
