"""WebSocket-based progress broadcasting."""

import asyncio
import json
from collections import defaultdict

from fastapi import WebSocket

from app.utils.logger import get_logger

logger = get_logger(__name__)


class ProgressManager:
    """Manages WebSocket connections and broadcasts progress updates."""

    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def connect(self, job_id: str, websocket: WebSocket) -> None:
        """Register a WebSocket connection for a job."""
        await websocket.accept()
        async with self._lock:
            self._connections[job_id].append(websocket)
        logger.info("WebSocket connected for job %s", job_id)

    async def disconnect(self, job_id: str, websocket: WebSocket) -> None:
        """Remove a WebSocket connection."""
        async with self._lock:
            conns = self._connections.get(job_id, [])
            if websocket in conns:
                conns.remove(websocket)
            if not conns:
                self._connections.pop(job_id, None)

    async def broadcast(
        self,
        job_id: str,
        status: str,
        progress: float,
        step: str,
        message: str | None = None,
    ) -> None:
        """Send a progress update to all connected clients for a job."""
        payload = json.dumps(
            {
                "job_id": job_id,
                "status": status,
                "progress": round(progress, 1),
                "current_step": step,
                "message": message or "",
            }
        )
        async with self._lock:
            conns = self._connections.get(job_id, [])
            dead: list[WebSocket] = []
            for ws in conns:
                try:
                    await ws.send_text(payload)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                conns.remove(ws)

    async def close_all(self, job_id: str) -> None:
        """Close all connections for a job."""
        async with self._lock:
            for ws in self._connections.pop(job_id, []):
                try:
                    await ws.close()
                except Exception:
                    pass


progress_manager = ProgressManager()
