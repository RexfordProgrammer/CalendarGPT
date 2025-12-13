import os
import json
import time
import jwt
import boto3
import urllib.request
import urllib.parse

_cached_secret = None

def get_jwt_secret():
    global _cached_secret
    if _cached_secret:
        return _cached_secret

    secret_name = os.environ.get("JWT_SECRET_NAME", "JWT_SIGNING_SECRET")
    region_name = os.environ.get("AWS_REGION", "us-east-1")

    client = boto3.client("secretsmanager", region_name=region_name)
    response = client.get_secret_value(SecretId=secret_name)
    _cached_secret = response["SecretString"]
    return _cached_secret

def make_response(status_code, body_dict=None):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,POST",
        },
        "body": json.dumps(body_dict or {}),
    }

def get_method(event):
    if "httpMethod" in event:
        return event["httpMethod"]
    if "requestContext" in event and "http" in event["requestContext"]:
        return event["requestContext"]["http"].get("method")
    return None

def lambda_handler(event, context):
    try:
        print("Incoming event:", json.dumps(event))

        method = get_method(event)

        if method == "OPTIONS":
            return make_response(200)

        raw_body = event.get("body") or "{}"
        if isinstance(raw_body, str):
            body = json.loads(raw_body or "{}")
        elif isinstance(raw_body, dict):
            body = raw_body
        else:
            body = {}

        action = body.get("action")

        if action == "exchange_code":
            code = body.get("code")
            redirect_uri = body.get("redirect_uri")

            if not code:
                return make_response(400, {"error": "Code is required"})

            cognito_domain = os.environ.get(
                "COGNITO_DOMAIN",
                "https://us-east-1xbyyq90s9.auth.us-east-1.amazoncognito.com",
            )
            client_id = os.environ.get(
                "COGNITO_CLIENT_ID", "qq6j5jolii9r3tovdim90la9u"
            )

            token_url = f"{cognito_domain}/oauth2/token"
            data = urllib.parse.urlencode(
                {
                    "grant_type": "authorization_code",
                    "client_id": client_id,
                    "code": code,
                    "redirect_uri": redirect_uri,
                }
            ).encode()

            try:
                req = urllib.request.Request(
                    token_url,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                with urllib.request.urlopen(req) as resp:
                    token_data = json.loads(resp.read())
                    return make_response(
                        200,
                        {
                            "access_token": token_data.get("access_token"),
                            "id_token": token_data.get("id_token"),
                            "refresh_token": token_data.get("refresh_token"),
                        },
                    )
            except urllib.error.HTTPError as e:
                error_body = e.read().decode()
                return make_response(
                    400, {"error": f"Token exchange failed: {error_body}"}
                )
            except Exception as e:
                return make_response(500, {"error": str(e)})

        return make_response(400, {"error": "Unknown action"})

    except Exception as e:
        print("Error:", str(e))
        return make_response(500, {"error": str(e)})
