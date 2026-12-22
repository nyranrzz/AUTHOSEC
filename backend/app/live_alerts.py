import asyncio
import logging
import os

import psycopg
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from .stored_alerts import PG_DSN

router = APIRouter()
logger = logging.getLogger(__name__)
PANEL_ORIGINS = {"http://127.0.0.1:5173", "http://localhost:5173"}


async def forward_changes(socket: WebSocket) -> None:
    async with await psycopg.AsyncConnection.connect(PG_DSN, autocommit=True) as conn:
        await conn.execute("LISTEN authosec_ssh_alerts")
        await conn.execute("LISTEN authosec_fim_events")
        await socket.send_text("ready")
        async for notice in conn.notifies():
            if notice.channel == "authosec_fim_events":
                await socket.send_text("fim_changed")
            elif notice.channel == "authosec_ssh_alerts":
                await socket.send_text("changed")


async def wait_for_disconnect(socket: WebSocket) -> None:
    while (await socket.receive())["type"] != "websocket.disconnect":
        pass


@router.websocket("/ws/alerts")
async def live_alerts(socket: WebSocket) -> None:
    if (socket.headers.get("origin") not in PANEL_ORIGINS
            or os.environ.get("AUTHOSEC_EVENT_SOURCE") != "postgres"):
        await socket.close(code=1008)
        return

    await socket.accept()
    tasks = [asyncio.create_task(forward_changes(socket)),
             asyncio.create_task(wait_for_disconnect(socket))]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    except WebSocketDisconnect:
        pass
    except psycopg.Error:
        logger.warning("PostgreSQL alert listener disconnected", exc_info=True)
        try:
            await socket.close(code=1013)
        except (WebSocketDisconnect, OSError):
            pass
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
