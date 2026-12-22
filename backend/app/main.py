import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException

from .collectors.file_collector import read_log_lines
from .parsers.ssh_parser import SSHLoginEvent, parse_ssh_login
import os

from .detection.ssh_failures import SSHFailureAlert, detect_ssh_failures
import psycopg
from fastapi import Query

from .db_events import read_db_events

from fastapi import Path as PathParam
from .stored_alerts import StoredSSHAlert, read_stored_alerts

app = FastAPI(title="AUTHOSEC API", version="0.1.0")
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOG_SOURCE = Path(
    os.environ.get("AUTHOSEC_LOG_SOURCE", PROJECT_ROOT / "data" / "samples" / "ssh.log")
)


def load_events() -> list[SSHLoginEvent]:
    events = []

    try:
        for line in read_log_lines(LOG_SOURCE):
            event = parse_ssh_login(line)
            if event is not None:
                events.append(event)
    except (OSError, UnicodeError) as error:
        logger.exception("Could not read SSH log source")
        raise HTTPException(
            status_code=503,
            detail="SSH log source is unavailable.",
        ) from error

    return events

def database_events(
    limit: int | None,
    offset: int = 0,
    failures_only: bool = False,
) -> list[SSHLoginEvent]:
    try:
        return read_db_events(limit, offset, failures_only)
    except psycopg.OperationalError as error:
        logger.exception("Could not read events from PostgreSQL")
        raise HTTPException(
            status_code=503,
            detail="Event database is unavailable.",
        ) from error


@app.get("/api/v1/events", response_model=list[SSHLoginEvent])
def list_events(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[SSHLoginEvent]:
    if os.environ.get("AUTHOSEC_EVENT_SOURCE") == "postgres":
        return database_events(limit, offset)

    return load_events()[offset:offset + limit]


@app.get("/api/v1/alerts", response_model=list[StoredSSHAlert | SSHFailureAlert])
def list_alerts(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    if os.environ.get("AUTHOSEC_EVENT_SOURCE") == "postgres":
        return read_stored_alerts(limit, offset)

    return detect_ssh_failures(load_events())[offset:offset + limit]


@app.get("/api/v1/alerts/{alert_id}", response_model=StoredSSHAlert)
def get_alert(alert_id: int = PathParam(ge=1, le=9223372036854775807)):
    if os.environ.get("AUTHOSEC_EVENT_SOURCE") == "postgres":
        rows = read_stored_alerts(1, alert_id=alert_id)
        if rows:
            return rows[0]

    raise HTTPException(status_code=404, detail="Stored alert not found.")

from .live_alerts import router as live_alerts_router

app.include_router(live_alerts_router)

from .fim_api import router as fim_history_router

app.include_router(fim_history_router)
