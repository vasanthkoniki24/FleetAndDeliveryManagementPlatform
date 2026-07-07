import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from redis.asyncio import Redis

from app.core.redis_client import get_redis

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WebSocket"])


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, delivery_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(delivery_id, []).append(websocket)

    def disconnect(self, delivery_id: str, websocket: WebSocket):
        connections = self.active_connections.get(delivery_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections and delivery_id in self.active_connections:
            del self.active_connections[delivery_id]

    async def broadcast(self, delivery_id: str, message: dict):
        connections = self.active_connections.get(delivery_id, [])
        stale = []
        for connection in connections:
            try:
                await connection.send_json(message)
            except Exception:
                stale.append(connection)
        for conn in stale:
            self.disconnect(delivery_id, conn)


manager = ConnectionManager()


@router.websocket("/ws/tracking/{delivery_id}")
async def tracking_websocket(websocket: WebSocket, delivery_id: str):
    redis: Redis = get_redis()
    await manager.connect(delivery_id, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"error": "Invalid JSON payload"})
                continue

            required = {"lat", "lng", "speed", "status"}
            if not required.issubset(data.keys()):
                await websocket.send_json({"error": f"Missing fields, required: {required}"})
                continue

            await redis.set(
                f"driver:location:{delivery_id}", json.dumps(data), ex=60
            )
            await manager.broadcast(delivery_id, data)
    except WebSocketDisconnect:
        manager.disconnect(delivery_id, websocket)
        logger.info(f"WebSocket disconnected for delivery {delivery_id}")
    except Exception as exc:
        logger.error(f"WebSocket error for delivery {delivery_id}: {exc}")
        manager.disconnect(delivery_id, websocket)
        try:
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        except Exception:
            pass
