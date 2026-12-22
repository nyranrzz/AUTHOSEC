"""Verify delivery of a fresh local file event through the dashboard proxy."""
import asyncio
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from websockets.asyncio.client import connect

PANEL = "http://127.0.0.1:5173"


def read_events(path):
    with urlopen(PANEL + path, timeout=5) as response:
        result = json.load(response)
    if not isinstance(result, list):
        raise ValueError("Expected a list from the API.")
    return result


async def verify(watch):
    read_events("/api/v1/alerts?limit=1")
    async with connect("ws://127.0.0.1:5173/ws/alerts", origin=PANEL, open_timeout=6) as ws:
        if await asyncio.wait_for(ws.recv(), timeout=10) != "ready":
            raise RuntimeError("Live connection is not ready.")
        with NamedTemporaryFile(dir=watch, prefix="authosec-final-", delete=False) as sample:
            name = Path(sample.name).name
        print("Test file:", name, flush=True)
        async with asyncio.timeout(95):
            while True:
                if await ws.recv() == "fim_changed":
                    events = read_events("/api/v1/fim/events?kind=ADDED&limit=100")
                    if any(row["relative_path"] == name and row["root_dir"] == str(watch)
                           for row in events):
                        print("PASS — file confirmed via PostgreSQL, WebSocket and the dashboard API.")
                        return


if __name__ == "__main__":
    try:
        asyncio.run(verify((Path.home() / ".local/share/authosec/fim/watch").resolve()))
    except TimeoutError:
        sys.exit("Timed out. Check the timer and authosec-fim.service logs.")
    except Exception as error:
        sys.exit(f"Check failed: {error}")
