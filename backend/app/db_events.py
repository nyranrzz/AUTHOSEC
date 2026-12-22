import psycopg
from backend.app.database import PG_DSN
from psycopg.rows import class_row

from .parsers.ssh_parser import SSHLoginEvent


SELECT_EVENTS = """
    SELECT
        ((extract(epoch FROM occurred_at) * 1000000)::bigint)::text AS timestamp_raw,
        host,
        username,
        host(source_ip) AS source_ip,
        source_port,
        method,
        outcome,
        to_char(
            occurred_at AT TIME ZONE 'UTC',
            'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'
        ) AS timestamp_utc
    FROM public.ssh_events
    WHERE (NOT %s OR outcome = 'failure')
    ORDER BY occurred_at DESC, journal_cursor DESC
    LIMIT %s OFFSET %s
"""


def read_db_events(
    limit: int | None,
    offset: int = 0,
    failures_only: bool = False,
) -> list[SSHLoginEvent]:
    with psycopg.connect(
        PG_DSN,
        row_factory=class_row(SSHLoginEvent),
    ) as connection:
        return connection.execute(
            SELECT_EVENTS, (failures_only, limit, offset)
        ).fetchall()
