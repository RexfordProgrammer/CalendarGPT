import json
import logging
from typing import Any
from pydantic import BaseModel

# Configure logger
logger = logging.getLogger(__name__)

# Constants
MAX_FRAME_BYTES = 28_000  # API Gateway limit is 32KB, keep safety buffer

class Emitter:
    """
    Streamlined WebSocket emitter.
    Separates user-facing 'chat' messages from developer-facing 'debug' logs.
    """

    def __init__(self, apigw: Any, connection_id: str, debug: bool = True):
        self.apigw = apigw
        self.connection_id = connection_id
        self.debug_mode = debug

        if not self.apigw and self.connection_id:
             raise ValueError("API Gateway client required for remote connections.")

    def emit(self, content: Any) -> bool:
        """Sends a message to the MAIN chat window."""
        text = self._serialize(content)
        # This type triggers the chat bubble in frontend
        return self._send_in_chunks(text, msg_type="bedrock_reply")

    def debug_emit(self, label: str, data: Any) -> None:
        """Sends data to the DEBUG pane only (ignored by chat window)."""
        if not self.debug_mode:
            return

        text = f"{label}:\n{self._serialize(data)}"
        # This type is IGNORED by the chat window logic
        self._send_in_chunks(text, msg_type="debug_log")

    # ==========================================================
    # INTERNAL HELPERS
    # ==========================================================

    def _send_in_chunks(self, text: str, msg_type: str) -> bool:
        """Splits large text into frames and sends them over WebSocket."""
        encoded = text.encode("utf-8")
        total_len = len(encoded)
        
        # If small enough, send in one go
        if total_len <= MAX_FRAME_BYTES:
            return self._post_to_socket({
                "type": msg_type,
                "reply": text
            })

        # Chunking Logic
        success = True
        total_chunks = (total_len + MAX_FRAME_BYTES - 1) // MAX_FRAME_BYTES
        
        for idx in range(total_chunks):
            start = idx * MAX_FRAME_BYTES
            end = min(start + MAX_FRAME_BYTES, total_len)
            chunk_str = encoded[start:end].decode("utf-8", errors="ignore")
            
            payload = {
                "type": msg_type,
                "reply": f"[{idx + 1}/{total_chunks}] {chunk_str}"
            }
            if not self._post_to_socket(payload):
                success = False

        return success

    def _post_to_socket(self, data: dict) -> bool:
        """Raw Boto3 call."""
        try:
            self.apigw.post_to_connection(
                ConnectionId=self.connection_id,
                Data=json.dumps(data).encode("utf-8")
            )
            return True
        except Exception as e:
            if self.debug_mode:
                logger.error(f"WebSocket Emit Failed: {e}")
            return False

    def _serialize(self, obj: Any) -> str:
        """Cleanly converts Pydantic models, dicts, or strings to text."""
        if isinstance(obj, str):
            return obj
        if isinstance(obj, BaseModel):
            return obj.model_dump_json(exclude_none=True)
        try:
            return json.dumps(obj, default=str, indent=2, ensure_ascii=False)
        except Exception:
            return str(obj)