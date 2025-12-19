"""
Local WebSocket server that simulates API Gateway + Lambda routes
"""

import asyncio
import base64
import json
import uuid
from collections import defaultdict
from typing import Any, Awaitable, Callable, Dict, Optional
from urllib.parse import parse_qs, urlparse

import websockets

from on_file_upload.entry_point import save_user_file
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
        connection_store: Dict[str, Any],
        loop: asyncio.AbstractEventLoop,
    ):

        self.connections = connection_store
        self.loop = loop

    def post_to_connection(self, ConnectionId: str, Data: Any) -> None:
        """
        Synchronous method by contract.
        Internally schedules async websocket send.
        """
        ws = self.connections.get(ConnectionId)
        if not ws:
            return

        if isinstance(Data, (bytes, bytearray)):
            Data = Data.decode("utf-8", errors="replace")
        elif not isinstance(Data, str):
            # be forgiving: allow dict/object
            Data = json.dumps(Data)

        asyncio.run_coroutine_threadsafe(ws.send(Data), self.loop)

# -----------------------------
# Lambda Route Handlers
# -----------------------------

locks = defaultdict(asyncio.Lock)

async def on_connect(connection_id: str, token: Optional[str] = None) -> None:
    """On connect simulator"""
    print(f"[CONNECT] {connection_id}" + (f" token={token}" if token else ""))

async def on_disconnect(connection_id: str) -> None:
    """On disconnect simulator"""
    print(f"[DISCONNECT] {connection_id}")

async def route_send_message(connection_id: str, payload: Dict[str, Any], apigw: LocalApiGateway) -> None:
    """
    Emulates a WebSocket route Lambda for `send_message`.
    Expects payload["body"] (or text/message).
    """
    body = (
        payload.get("body")
        or payload.get("text")
        or payload.get("message")
        or ""
    )

    async with locks[connection_id]:
        save_user_message(connection_id, body)

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,  # default thread pool
            call_orchestrator,
            connection_id,
            apigw,
            True,
        )

async def route_upload_file(connection_id: str, payload: Dict[str, Any],
                            apigw: LocalApiGateway) -> None:
    """
    Emulates a WebSocket route Lambda for `upload_file`.
    Expects:
      - payload["file_name"]
      - payload["file_base64"]  (recommended)
    Optionally:
      - payload["body"] (caption / message)
    """
    file_name = payload.get("file_name") or payload.get("filename") or "upload.bin"
    file_b64 = payload.get("file_base64") or payload.get("base64") or payload.get("data")

    # Optional user text alongside file
    body = (
        payload.get("body")
        or payload.get("text")
        or payload.get("message")
        or ""
    )

    if not file_b64:
        apigw.post_to_connection(
            connection_id,
            {
                "type": "error",
                "error": "upload_file missing file_base64",
            },
        )
        return

    try:
        file_bytes = base64.b64decode(file_b64)
    except Exception as e: #pylint: disable=broad-exception-caught
        apigw.post_to_connection(
            connection_id,
            {
                "type": "error",
                "error": f"Invalid base64 for upload_file: {e}",
            },
        )
        return
    async with locks[connection_id]:
        # If you want to log a caption, do it here.
        if body:
            save_user_message(connection_id, body)

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,  # default thread pool
            save_user_file,
            connection_id,
            apigw,
            file_bytes,
            file_name,
        )

async def route_default(connection_id: str, payload: Dict[str, Any], 
                        apigw: LocalApiGateway) -> None:
    """Default route"""
    apigw.post_to_connection(
        connection_id,
        {
            "type": "error",
            "error": "Unknown route",
            "received_action": payload.get("action") or payload.get("route"),
        },
    )

# -----------------------------
# Route Table (API Gateway Emulation)
# -----------------------------

RouteHandler = Callable[[str, Dict[str, Any], LocalApiGateway], Awaitable[None]]

ROUTES: Dict[str, RouteHandler] = {
    "send_message": route_send_message,
    "upload_file": route_upload_file,
    "$default": route_default,
}

# -----------------------------
# WebSocket Server
# -----------------------------

connections: Dict[str, any] = {}

def _get_token_from_path(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    parsed = urlparse(path)
    qs = parse_qs(parsed.query)
    return qs.get("token", [None])[0]

def _coerce_payload(raw: Any) -> Dict[str, Any]:
    """
    Accepts:
      - JSON strings
      - plain text strings
      - bytes (utf-8)
    Returns a dict payload.
    """
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", errors="replace")

    if isinstance(raw, str):
        # try JSON first
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                return obj
            return {"body": raw}
        except Exception: #pylint: disable=broad-exception-caught
            return {"body": raw}

    # fallback
    return {"body": str(raw)}

async def handler(ws, path: Optional[str] = None) -> None:
    """handler of local connection"""
    actual_path = getattr(ws, "path", None) or path
    token = _get_token_from_path(actual_path)

    connection_id = str(uuid.uuid4())
    connections[connection_id] = ws

    loop = asyncio.get_running_loop()
    apigw = LocalApiGateway(connections, loop)

    await on_connect(connection_id, token)

    try:
        async for raw in ws:
            payload = _coerce_payload(raw)
            action = payload.get("action") or payload.get("route") or "send_message"

            handler_fn = ROUTES.get(action) or ROUTES["$default"]
            await handler_fn(connection_id, payload, apigw)

    finally:
        await on_disconnect(connection_id)
        connections.pop(connection_id, None)

async def main() -> None:
    """driver method"""
    host = "localhost"
    port = 8765
    print(f"Local WebSocket running on ws://{host}:{port}")
    async with websockets.serve(handler, host, port):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())
