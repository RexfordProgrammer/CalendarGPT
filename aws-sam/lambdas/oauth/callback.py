import json
import os
import boto3
import requests

from google.oauth2.credentials import Credentials

SECRETS_ARN = os.environ["oauth_server_secret"]

secrets_client = boto3.client("secretsmanager")

_cached_oauth_config = None


def get_oauth_config():
    global _cached_oauth_config
    if _cached_oauth_config is None:
        resp = secrets_client.get_secret_value(SecretId=SECRETS_ARN)
        _cached_oauth_config = json.loads(resp["SecretString"])
    return _cached_oauth_config


def lambda_handler(event, context):
    params = event.get("queryStringParameters") or {}

    # -----------------------------
    # Handle OAuth errors
    # -----------------------------
    if "error" in params:
        return {
            "statusCode": 400,
            "body": f"OAuth error: {params['error']}",
        }

    code = params.get("code")
    state = params.get("state")

    if not code:
        return {
            "statusCode": 400,
            "body": "Missing authorization code",
        }

    # TODO: validate `state` against what was issued in /oauth/start

    cfg = get_oauth_config()

    # -----------------------------
    # Exchange code → tokens
    # -----------------------------
    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "code": code,
            "redirect_uri": cfg["redirect_uri"],
            "grant_type": "authorization_code",
        },
        timeout=10,
    )

    token_resp.raise_for_status()
    token_data = token_resp.json()

    refresh_token = token_data.get("refresh_token")

    if not refresh_token:
        # This can happen if Google thinks the user already consented
        # but since you used prompt=consent, treat this as fatal
        raise RuntimeError("No refresh token returned from Google")

    # -----------------------------
    # Construct Google Credentials
    # -----------------------------
    creds = Credentials(
        token=token_data.get("access_token"),
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=cfg["client_id"],
        client_secret=cfg["client_secret"],
        scopes=[
            "https://www.googleapis.com/auth/calendar",
            "https://www.googleapis.com/auth/gmail.readonly",
        ],
    )

    # -----------------------------
    # Persist credentials (pickle)
    # -----------------------------
    from s3_db_tools import set_user_credentials

    # TEMP: hardcoded user until identity wiring exists
    set_user_credentials("rex", creds)

    # -----------------------------
    # Redirect back to frontend
    # -----------------------------
    return {
        "statusCode": 302,
        "headers": {
            "Location": "https://www.rexdorchester.com/settings?google=connected",
            "Cache-Control": "no-store",
        },
    }
