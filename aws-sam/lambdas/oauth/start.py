"""This is the powerhouse behind my auth process, this starts the proccess """
import json
import secrets
import time
import os
import urllib.parse
import boto3

# =========================
# Config
# =========================

SECRETS_ID = os.environ["OAUTH_SERVER_SECRET"]

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar",
]

STATE_BUCKET = "callstorm-oauth-state"
STATE_PREFIX = "pending/"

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
    """
    Fetch OAuth client config from Secrets Manager.
    Cached for the lifetime of the Lambda container.
    """
    global _cached_oauth_config

    if _cached_oauth_config is None:
        resp = secrets_client.get_secret_value(
            SecretId=SECRETS_ID
        )
        _cached_oauth_config = json.loads(resp["SecretString"])

    return _cached_oauth_config


# =========================
# Handler
# =========================

def lambda_handler(event, context):
    cfg = get_oauth_config()

    # Strong CSRF protection token
    state = secrets.token_urlsafe(32)

    # Persist state (validated + expired in callback)
    s3.put_object(
        Bucket=STATE_BUCKET,
        Key=f"{STATE_PREFIX}{state}",
        Body=json.dumps({
            "issued_at": int(time.time()),
            "user": "rex",  # TEMP until real identity exists
        }),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )
    # print (cfg)
    web = cfg["web"]
    params = {
        "client_id": web["client_id"],
        "redirect_uri": web["redirect_uris"][0],
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }

    auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urllib.parse.urlencode(params)
    )

    return {
        "statusCode": 302,
        "headers": {
            "Location": auth_url,
            "Cache-Control": "no-store",
        },
    }
