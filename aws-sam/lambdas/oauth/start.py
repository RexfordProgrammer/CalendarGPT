import json
import secrets
import time
import os
import urllib.parse
import boto3
import jwt  # Ensure this is in your Lambda Layer

# =========================
# Config from Environment
# =========================
OAUTH_SECRET_ID = os.environ.get("OAUTH_SERVER_SECRET")
# This variable contains the NAME of the secret in Secrets Manager
JWT_SECRET_NAME_PTR = "JWT_SIGNING_SECRET"# os.environ.get("JWT_SECRET_NAME") 

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar",
]

STATE_BUCKET = "callstorm-oauth-state"
STATE_PREFIX = "pending/"

# =========================
# AWS clients & Cache
# =========================
s3 = boto3.client("s3")
sm = boto3.client("secretsmanager")

# Global cache to persist across warm Lambda invocations
_cache = {
    "oauth_config": None,
    "jwt_signing_secret": None
}

# =========================
# Helpers
# =========================

def fetch_secret(secret_id):
    """Retrieves the SecretString from AWS Secrets Manager."""
    try:
        resp = sm.get_secret_value(SecretId=secret_id)
        return resp.get("SecretString")
    except Exception as e:
        print(f"Error fetching secret {secret_id}: {e}")
        return None

def load_all_secrets():
    """Initializes cached secrets if they are missing."""
    if _cache["oauth_config"] is None:
        raw_oauth = fetch_secret(OAUTH_SECRET_ID)
        if raw_oauth:
            _cache["oauth_config"] = json.loads(raw_oauth)
            
    if _cache["jwt_signing_secret"] is None:
        # We use the name found in the environment variable to fetch the real key
        _cache["jwt_signing_secret"] = fetch_secret(JWT_SECRET_NAME_PTR)

def get_verified_user(params):
    token = params.get("token")
    if not token or not _cache["jwt_signing_secret"]:
        return None
    
    try:
        # Pass the secret. Ensure it's a string or bytes.
        key = _cache["jwt_signing_secret"]
        decoded = jwt.decode(token, key, algorithms=["HS256"])
        return decoded.get("username") or decoded.get("sub")
    except jwt.ExpiredSignatureError:
        print("JWT Error: Token has expired")
        return None
    except jwt.InvalidSignatureError:
        print(f"JWT Error: Invalid Signature. Using key: {key[:4]}...")
        return None
    except Exception as e:
        print(f"JWT Verification failed: {type(e).__name__} - {e}")
        return None
# =========================
# Main Handler
# =========================

def lambda_handler(event, context):
    # Ensure secrets are loaded into memory
    load_all_secrets()
    
    if not _cache["oauth_config"] or not _cache["jwt_signing_secret"]:
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Configuration error: Secrets could not be loaded"})
        }

    params = event.get("queryStringParameters") or {}

    # 1. Identify the user securely
    username = get_verified_user(params)
    if not username:
        return {
            "statusCode": 401,
            "body": json.dumps({"error": "Unauthorized: Valid token required"})
        }

    # 2. Generate and store state
    state = secrets.token_urlsafe(32)
    s3.put_object(
        Bucket=STATE_BUCKET,
        Key=f"{STATE_PREFIX}{state}",
        Body=json.dumps({
            "issued_at": int(time.time()),
            "user": username,
        }),
        ContentType="application/json"
    )

    # 3. Build Google Auth URL
    web = _cache["oauth_config"]["web"]
    auth_params = {
        "client_id": web["client_id"],
        "redirect_uri": web["redirect_uris"][0],
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }

    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(auth_params)

    return {
        "statusCode": 302,
        "headers": {
            "Location": auth_url,
            "Cache-Control": "no-store",
        }
    }