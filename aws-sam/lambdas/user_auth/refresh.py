import os
import json
import time
import jwt
import boto3

_cached_secret = None

def get_jwt_secret():
    global _cached_secret
    if _cached_secret:
        return _cached_secret

    secret_name = os.environ.get("JWT_SECRET_NAME")
    if not secret_name:
        return None
    resp = boto3.client("secretsmanager").get_secret_value(SecretId=secret_name)
    _cached_secret = resp["SecretString"]
    return _cached_secret

def make_response(status, body=None):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,POST"
        },
        "body": json.dumps(body or {})
    }

def lambda_handler(event, context):
    try:
        method = event["requestContext"]["http"]["method"]

        if method == "OPTIONS":
            return make_response(200)

        if method != "POST":
            return make_response(405, {"error": "Method not allowed"})

        body = json.loads(event.get("body") or "{}")
        old_token = body.get("token")

        if not old_token:
            return make_response(400, {"error": "Missing token"})

        secret = get_jwt_secret()
        if not secret:
            return make_response(500, {"error": "Server misconfiguration"})

        try:
            decoded = jwt.decode(old_token, secret, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            now = int(time.time())
            decoded = jwt.decode(old_token, secret, algorithms=["HS256"], options={"verify_exp": False})
            if decoded.get("exp", 0) < now - 300:
                return make_response(401, {"error": "Token too old to refresh"})
        except jwt.InvalidTokenError:
            return make_response(401, {"error": "Invalid token"})

        now = int(time.time())
        payload = {
            "sub": decoded.get("sub"),
            "iat": now,
            "exp": now + 900,
            "scope": decoded.get("scope", "user")
        }

        new_token = jwt.encode(payload, secret, algorithm="HS256")
        return make_response(200, {"token": new_token})

    except Exception as e:
        print("REFRESH ERROR:", str(e))
        return make_response(500, {"error": "Internal server error"})
