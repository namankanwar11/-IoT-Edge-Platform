from fastapi import WebSocket
import asyncio
from typing import List

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_to(self, client_id: WebSocket, message: dict):
        await client_id.send_json(message)

    async def broadcast(self, message: dict):
        if len(self.active_connections) > 0:
            await asyncio.gather(*[conn.send_json(message) for conn in self.active_connections])

