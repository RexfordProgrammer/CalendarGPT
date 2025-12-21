import json
import os
import urllib.parse
import boto3
import secrets
import time

SECRETS_ARN = os.environ["oauth_server_secret"]

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar",
]

s3 = boto3.client("s3")
STATE_BUCKET = "callstorm-oauth-state"
STATE_PREFIX = "pending/"

secrets_client = boto3.client("secretsmanager")

_cached_oauth_config = None


def get_oauth_config():
    global _cached_oauth_config
    if _cached_oauth_config is None:
        resp = secrets_client.get_secret_value(SecretId=SECRETS_ARN)
        _cached_oauth_config = json.loads(resp["SecretString"])
    return _cached_oauth_config


def lambda_handler(event, context):
    cfg = get_oauth_config()

    # CSRF protection token
    state = secrets.token_urlsafe(32)

    # Persist state (expires logically in callback)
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

    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": cfg["redirect_uri"],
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
