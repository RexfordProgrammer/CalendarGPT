import json
import os
import time
import boto3
import requests

# =========================
# Config
# =========================

SECRETS_ID = os.environ["OAUTH_SERVER_SECRET"]

STATE_BUCKET = "callstorm-oauth-state"
STATE_PREFIX = "pending/"
STATE_TTL_SECONDS = 600  # 10 minutes

TOKEN_BUCKET = "callstorm-pickles"
TOKEN_PREFIX = "users/oauth/"

# =========================
# AWS clients
# =========================


s3 = boto3.client("s3")
secrets_client = boto3.client("secretsmanager")

_cached_oauth_config = None


# =========================
# Helpers
# =========================

def get_oauth_config():
    global _cached_oauth_config
    if _cached_oauth_config is None:
        resp = secrets_client.get_secret_value(
            SecretId=SECRETS_ID
        )
        _cached_oauth_config = json.loads(resp["SecretString"])
    return _cached_oauth_config


def load_and_validate_state(state: str) -> dict:
    key = f"{STATE_PREFIX}{state}"

    try:
        obj = s3.get_object(Bucket=STATE_BUCKET, Key=key)
    except s3.exceptions.NoSuchKey:
        raise ValueError("Invalid or expired OAuth state")

    data = json.loads(obj["Body"].read())

    issued_at = data.get("issued_at")
    if not issued_at or time.time() - issued_at > STATE_TTL_SECONDS:
        s3.delete_object(Bucket=STATE_BUCKET, Key=key)
        raise ValueError("Expired OAuth state")

    # One-time use
    s3.delete_object(Bucket=STATE_BUCKET, Key=key)
    return data


def store_refresh_token(user_id: str, refresh_token: str) -> None:
    s3.put_object(
        Bucket=TOKEN_BUCKET,
        Key=f"{TOKEN_PREFIX}{user_id}.json",
        Body=json.dumps({
            "refresh_token": refresh_token,
            "stored_at": int(time.time()),
        }),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )


# =========================
# Handler
# =========================

def lambda_handler(event, context):
    params = event.get("queryStringParameters") or {}

    if "error" in params:
        return {
            "statusCode": 400,
            "body": f"OAuth error: {params['error']}",
        }

    code = params.get("code")
    state = params.get("state")

    if not code or not state:
        return {
            "statusCode": 400,
            "body": "Missing authorization code or state",
        }

    # Validate CSRF state
    try:
        state_data = load_and_validate_state(state)
    except ValueError as e:
        return {
            "statusCode": 400,
            "body": str(e),
        }

    user_id = state_data.get("user", "rex")  # TEMP

    cfg = get_oauth_config()

    # Exchange code → tokens
    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": cfg["web"]["client_id"],
            "client_secret": cfg["web"]["client_secret"],
            "code": code,
            "redirect_uri": cfg["web"]["redirect_uris"][0],
            "grant_type": "authorization_code",
        },
        timeout=10,
    )

    token_resp.raise_for_status()
    token_data = token_resp.json()

    refresh_token = token_data.get("refresh_token")
    if not refresh_token:
        return {
            "statusCode": 400,
            "body": "No refresh token returned from Google",
        }

    # Store refresh token only
    store_refresh_token(user_id, refresh_token)

    return {
        "statusCode": 302,
        "headers": {
            "Location": "https://www.rexdorchester.com/settings?google=connected",
            "Cache-Control": "no-store",
        },
    }
