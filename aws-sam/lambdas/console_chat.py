""" This is just a simple local tester which sets some envs and runs orchestrator"""
import os

# ==========================
# ENV MUST BE SET FIRST
# ==========================
os.environ.setdefault("AWS_REGION", "us-east-1")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("OAUTH_SERVER_SECRET", "google/oauth/client")

# ==========================
# NOW SAFE TO IMPORT
# ==========================
import json
import textwrap
from datetime import datetime
import random
import string
from typing import List

from on_send_message.orchestrator.db_tools import save_user_message
from on_send_message.orchestrator.agent_orchestrator_main import call_orchestrator


import json
import textwrap
from datetime import datetime

class DummyApiGw:
    """Pretty terminal renderer for WebSocket payloads"""

    def post_to_connection(self, ConnectionId, Data):
        # 1. Decode bytes → str
        if isinstance(Data, (bytes, bytearray)):
            Data = Data.decode("utf-8")

        # 2. Try parsing JSON
        try:
            payload = json.loads(Data)
        except json.JSONDecodeError:
            print(Data)
            return

        msg_type = payload.get("type")
        reply = payload.get("reply", "")

        # 3. Render nicely
        if msg_type == "bedrock_reply":
            self._print_assistant(reply)

        elif msg_type == "debug_log":
            self._print_debug(reply)

        else:
            print(f"[{msg_type}] {reply}")

    # -------------------------
    # Render helpers
    # -------------------------

    def _print_assistant(self, text: str):
        print("\n🤖 Assistant")
        print("─" * 60)
        print(textwrap.fill(text, width=80))
        print("─" * 60)

    def _print_debug(self, text: str):
        # comment this out if you want silence
        print("\n⚙️  Debug")
        print(textwrap.fill(text, width=90))





def generate_random_string(length: int = 10) -> str:
    """Generates a random token for connecting to dynamodb"""
    characters: str = string.ascii_letters
    random_chars: List[str] = [random.choice(characters) for _ in range(length)]
    random_string: str = "".join(random_chars)
    return random_string

# ==========================
# LOCAL TEST HARNESS
# ==========================
if __name__ == "__main__":
    TEST_CONNECTION_ID = generate_random_string()

    dummy_apigw = DummyApiGw()
    print ("\n\n\n\n\n\n============Local Session Sandbox============\n\n\n\n")
    while True:
        somebs = input("User: ")
        save_user_message( TEST_CONNECTION_ID, somebs)
        call_orchestrator(TEST_CONNECTION_ID, dummy_apigw, True, user_id="rex.dorchester@proton.me")
