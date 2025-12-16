"""
Local WebSocket server that simulates API Gateway + Lambda routes
"""

import asyncio
import json
import uuid
from typing import Dict, Optional
from urllib.parse import urlparse, parse_qs

import websockets

from on_send_message.agent_orchestrator_main import call_orchestrator
from on_send_message.db_tools import save_user_message

# -----------------------------
# Fake API Gateway Management
# -----------------------------

class LocalApiGateway:
    """
    Synchronous API Gateway–compatible adapter.
    Matches boto3.apigatewaymanagementapi.post_to_connection(...)
    """
    def __init__(
        self,
        connections: Dict[str, websockets.WebSocketServerProtocol],
        loop: asyncio.AbstractEventLoop,
    ):
        self.connections = connections
        self.loop = loop

    def post_to_connection(self, ConnectionId, Data):
        """
        Synchronous method by contract.
        Internally schedules async websocket send.
        """
        ws = self.connections.get(ConnectionId)
        if not ws:
            return

        if isinstance(Data, (bytes, bytearray)):
            Data = Data.decode("utf-8", errors="replace")

        # Schedule send safely on the running loop
        asyncio.run_coroutine_threadsafe(ws.send(Data), self.loop)

# -----------------------------
# Lambda Route Handlers
# -----------------------------

async def on_connect(connection_id: str, token: Optional[str] = None):
    print(f"[CONNECT] {connection_id}" + (f" token={token}" if token else ""))

async def on_disconnect(connection_id: str):
    print(f"[DISCONNECT] {connection_id}")

from collections import defaultdict
import asyncio

locks = defaultdict(asyncio.Lock)

async def on_send_message(connection_id: str, message: str, apigw: LocalApiGateway):
    async with locks[connection_id]:  # ensures 1 in-flight per connection
        save_user_message(connection_id, message)

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,  # default thread pool
            call_orchestrator,
            connection_id,
            apigw,
            True,
        )

# -----------------------------
# WebSocket Server
# -----------------------------

connections: Dict[str, websockets.WebSocketServerProtocol] = {}

def _get_token_from_path(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    parsed = urlparse(path)
    qs = parse_qs(parsed.query)
    return qs.get("token", [None])[0]

async def handler(ws, path: Optional[str] = None):
    actual_path = getattr(ws, "path", None) or path
    token = _get_token_from_path(actual_path)

    connection_id = str(uuid.uuid4())
    connections[connection_id] = ws

    loop = asyncio.get_running_loop()
    apigw = LocalApiGateway(connections, loop)

    await on_connect(connection_id, token)

    try:
        async for raw in ws:
            action = "send_message"
            body = ""

            if isinstance(raw, (bytes, bytearray)):
                raw = raw.decode("utf-8", errors="replace")

            try:
                payload = json.loads(raw)
                action = payload.get("action") or payload.get("route") or "send_message"
                body = (
                    payload.get("body")
                    or payload.get("text")
                    or payload.get("message")
                    or ""
                )
            except Exception:
                body = raw

            if action == "send_message":
                await on_send_message(connection_id, body, apigw)
            else:
                ws.send(
                    json.dumps(
                        {"type": "error", "error": f"Unknown action: {action}"}
                    )
                )

    finally:
        await on_disconnect(connection_id)
        connections.pop(connection_id, None)

async def main():
    host = "localhost"
    port = 8765
    print(f"Local WebSocket running on ws://{host}:{port}")
    async with websockets.serve(handler, host, port):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())
