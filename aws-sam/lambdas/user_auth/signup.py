import os
import json
import time
import base64
import boto3
import bcrypt

dynamodb = boto3.resource("dynamodb")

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

        if len(password) < 8:
            return make_response(400, {"error": "Password too short"})

        table = dynamodb.Table(os.environ["USER_CREDENTIALS_TABLE"])

        # Check for existing user
        existing = table.get_item(Key={"username": username})
        if "Item" in existing:
            return make_response(409, {"error": "User already exists"})

        pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        encoded_hash = base64.b64encode(pw_hash).decode()

        now = int(time.time())

        table.put_item(
            Item={
                "username": username,
                "password_hash": encoded_hash,
                "created_at": now,
                "disabled": False
            },
            ConditionExpression="attribute_not_exists(username)"
        )

        return make_response(201, {"message": "Account created"})

    except Exception as e:
        print("SIGNUP ERROR:", str(e))
        return make_response(500, {"error": "Internal server error"})
