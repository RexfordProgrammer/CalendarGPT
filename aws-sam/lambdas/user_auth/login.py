import os
import json
import time
import base64
import jwt
import boto3
import bcrypt

dynamodb = boto3.resource("dynamodb")
secrets = boto3.client("secretsmanager")

_cached_secret = None

def get_jwt_secret():
    global _cached_secret
    if _cached_secret:
        return _cached_secret

    secret_name = os.environ.get("JWT_SECRET_NAME")
    if not secret_name:
        print("JWT_SECRET_NAME not configured")
        return {"statusCode": 500}
    resp = secrets.get_secret_value(SecretId=secret_name)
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
        username = body.get("username")
        password = body.get("password")

        if not username or not password:
            return make_response(400, {"error": "Missing username or password"})

        table = dynamodb.Table(os.environ["USER_CREDENTIALS_TABLE"])
        resp = table.get_item(Key={"username": username})

        item = resp.get("Item")
        if not item:
            return make_response(401, {"error": "Invalid credentials"})

        stored_hash = base64.b64decode(item["password_hash"])

        if not bcrypt.checkpw(password.encode(), stored_hash):
            return make_response(401, {"error": "Invalid credentials"})

        now = int(time.time())
        payload = {
            "sub": username,
            "iat": now,
            "exp": now + 900,   # 15 min
            "scope": "user"
        }

        token = jwt.encode(payload, get_jwt_secret(), algorithm="HS256")

        table.update_item(
            Key={"username": username},
            UpdateExpression="SET last_login = :t",
            ExpressionAttributeValues={":t": now}
        )

        return make_response(200, {"token": token})

    except Exception as e:
        print("LOGIN ERROR:", str(e))
        return make_response(500, {"error": "Internal server error"})
