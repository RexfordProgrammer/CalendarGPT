"""
Server-side Google Calendar auth using stored refresh tokens
"""

import json
import os
import boto3

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from .s3_db_tools import get_user_refresh_token

# =========================
# Config
# =========================

SECRETS_ID = os.environ["OAUTH_SERVER_SECRET"]

SCOPES = ["https://www.googleapis.com/auth/calendar"]
TOKEN_URI = "https://oauth2.googleapis.com/token"

secrets_client = boto3.client("secretsmanager")
_cached_oauth_config = None


# =========================
# Helpers
# =========================

def get_oauth_config():
    global _cached_oauth_config
    if _cached_oauth_config is None:
        resp = secrets_client.get_secret_value(SecretId=SECRETS_ID)
        _cached_oauth_config = json.loads(resp["SecretString"])
    return _cached_oauth_config


# =========================
# Calendar service
# =========================

def get_calendar_service(user_id: str):
    refresh_token = get_user_refresh_token(user_id)

    if not refresh_token:
        raise RuntimeError(f"No Google OAuth token for user {user_id}")

    cfg = get_oauth_config()

    # Handle Google "web" client_secrets.json format
    if "web" in cfg:
        client_id = cfg["web"]["client_id"]
        client_secret = cfg["web"]["client_secret"]
    else:
        client_id = cfg["client_id"]
        client_secret = cfg["client_secret"]

    creds = Credentials(
        token=None,  # access token fetched via refresh
        refresh_token=refresh_token,
        token_uri=TOKEN_URI,
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )

    # Refresh if needed
    if not creds.valid:
        creds.refresh(Request())

    return build("calendar", "v3", credentials=creds)
