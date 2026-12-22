from datetime import datetime

import psycopg
from backend.app.database import PG_DSN
from fastapi import HTTPException
from pydantic import BaseModel
from psycopg.rows import dict_row

from .parsers.ssh_parser import SSHLoginEvent


class StoredSSHAlert(BaseModel):
    id: int
    rule_id: str
    host: str
    source_ip: str
    triggered_at: datetime
    created_at: datetime
    evidence: list[SSHLoginEvent]


QUERY = """
    WITH page AS (
        SELECT id, rule_id, trigger_cursor, created_at
        FROM public.ssh_alerts
        WHERE (%s::bigint IS NULL OR id = %s)
        ORDER BY id DESC
        LIMIT %s OFFSET %s
    )
    SELECT p.id, p.rule_id, p.created_at, t.host, host(t.source_ip) AS source_ip,
           t.occurred_at AS triggered_at, proof.evidence
    FROM page p
    JOIN public.ssh_events t ON t.journal_cursor = p.trigger_cursor
    CROSS JOIN LATERAL (
        SELECT coalesce(jsonb_agg(jsonb_build_object(
            'timestamp_raw', ((extract(epoch FROM e.occurred_at) * 1000000)::bigint)::text,
            'timestamp_utc', to_char(e.occurred_at AT TIME ZONE 'UTC',
                                     'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
            'host', e.host, 'username', e.username, 'source_ip', host(e.source_ip),
            'source_port', e.source_port, 'method', e.method, 'outcome', e.outcome
        ) ORDER BY link.position), '[]'::jsonb) AS evidence
        FROM public.ssh_alert_evidence link
        JOIN public.ssh_events e ON e.journal_cursor = link.event_cursor
        WHERE link.alert_id = p.id
    ) proof
    ORDER BY p.id DESC
"""


def open_connection():
    return psycopg.connect(PG_DSN)


def read_stored_alerts(
    limit: int, offset: int = 0, alert_id: int | None = None,
) -> list[StoredSSHAlert]:
    try:
        with open_connection() as conn, conn.cursor(row_factory=dict_row) as db:
            db.execute(QUERY, (alert_id, alert_id, limit, offset))
            return [StoredSSHAlert(**row) for row in db]
    except psycopg.OperationalError as exc:
        raise HTTPException(503, "Alert database is unavailable.") from exc
