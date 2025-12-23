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
        resp = secrets_client.get_secret_value(SecretId=SECRETS_ID)
        _cached_oauth_config = json.loads(resp["SecretString"])
    return _cached_oauth_config

def load_and_validate_state(state: str) -> dict:
    """
    Fetches the state from S3, validates TTL, and deletes it (one-time use).
    """
    key = f"{STATE_PREFIX}{state}"

    try:
        obj = s3.get_object(Bucket=STATE_BUCKET, Key=key)
    except s3.exceptions.NoSuchKey:
        raise ValueError("Invalid or expired OAuth state (File not found)")

    data = json.loads(obj["Body"].read())
    issued_at = data.get("issued_at")

    # Check expiration
    if not issued_at or (time.time() - issued_at > STATE_TTL_SECONDS):
        s3.delete_object(Bucket=STATE_BUCKET, Key=key)
        raise ValueError("OAuth state expired")

    # One-time use: delete after successful read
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

    # Handle Google-reported errors
    if "error" in params:
        return {
            "statusCode": 400,
            "body": f"OAuth error from Google: {params['error']}",
        }

    code = params.get("code")
    state = params.get("state")

    if not code or not state:
        return {
            "statusCode": 400,
            "body": "Missing authorization code or state",
        }

    # 1. Validate State and get user info (ONLY CALL THIS ONCE)
    try:
        state_data = load_and_validate_state(state)
        user_id = state_data.get("user")
    except ValueError as e:
        return {
            "statusCode": 400,
            "body": str(e),
        }

    if not user_id:
        return {"statusCode": 400, "body": "User ID not found in state data"}

    # 2. Exchange code for tokens
    cfg = get_oauth_config()
    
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

    if not token_resp.ok:
        return {
            "statusCode": token_resp.status_code,
            "body": f"Failed to exchange code: {token_resp.text}"
        }

    token_data = token_resp.json()
    refresh_token = token_data.get("refresh_token")

    # 3. Handle missing refresh token (usually happens if already authorized)
    if not refresh_token:
        # Note: In production, you might want to look up the existing token 
        # instead of failing, but this is standard for a fresh link.
        return {
            "statusCode": 400,
            "body": "No refresh token returned. Revoke access in Google settings to reset.",
        }

    # 4. Save to your 'pickles' bucket
    store_refresh_token(user_id, refresh_token)

    # 5. Send user back home
    return {
        "statusCode": 302,
        "headers": {
            "Location": "https://www.rexdorchester.com/?google=connected",
            "Cache-Control": "no-store",
        },
    }