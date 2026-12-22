from datetime import datetime
from typing import Literal

import psycopg
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from .stored_alerts import open_connection


Kind = Literal["ADDED", "MODIFIED", "REMOVED", "RESTORED"]
router = APIRouter(prefix="/api/v1/fim", tags=["File integrity"])


class FimEvent(BaseModel):
    id: int
    observed_at: datetime
    source_host: str
    root_dir: str
    relative_path: str
    kind: Kind


@router.get("/events", response_model=list[FimEvent])
def list_events(limit: int = Query(20, ge=1, le=100),
                before_id: int | None = Query(None, ge=1, le=2**63-1),
                kind: Kind | None = None):
    sql = """
        SELECT id, observed_at, source_host, root_dir, relative_path, kind
        FROM public.fim_events
        WHERE (%s::bigint IS NULL OR id < %s)
          AND (%s::text IS NULL OR kind = %s)
        ORDER BY id DESC LIMIT %s
    """
    try:
        with open_connection() as conn:
            rows = conn.execute(sql, (before_id, before_id, kind, kind, limit)).fetchall()
    except psycopg.OperationalError as exc:
        raise HTTPException(503, "File history database unavailable.") from exc
    return [FimEvent(id=i, observed_at=at, source_host=host, root_dir=root,
                     relative_path=bytes(name).decode("utf-8", errors="backslashreplace"), kind=action)
            for i, at, host, root, name, action in rows]
