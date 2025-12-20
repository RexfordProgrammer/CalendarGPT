import json
import jwt
import os
import boto3
import logging
import traceback
from dynamo_db_helpers import initialize_session_messages

logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
_cached_secret = None

def oauth_callback_handler(event, context):
    params = event["queryStringParameters"]
    code = params["code"]
    state = params["state"]

    username = lookup_user_from_state(state)

    flow = Flow.from_client_secrets_file(
        CREDENTIALS_PATH,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
    )

    flow.fetch_token(code=code)
    creds = flow.credentials

    # Store token in S3 (you already do this)
    set_pickle(username, creds)

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "text/html"},
        "body": "<h2>Authorization complete. You may close this window.</h2>",
    }


def lambda_handler(event, context):
    """Handles WebSocket $connect route."""
    logger.info("=== $connect EVENT START ===")

    try:
        # Log raw event
        logger.info("Incoming event: %s", json.dumps(event, indent=2))

        # Extract connection ID
        connection_id = event.get("requestContext", {}).get("connectionId")
        logger.info("Connection ID: %s", connection_id)

        # Initialize conversation/session state
        try:
            initialize_session_messages(connection_id)
            logger.info("✅ Initialized DynamoDB session for connection: %s", connection_id)
        except Exception as e:
            logger.warning("⚠️ Failed to initialize session messages: %s", str(e))

        # Parse token from query string
        qs = event.get("queryStringParameters") or {}
        token = qs.get("token")
        logger.info("Token present: %s", bool(token))

        if not token:
            logger.warning("Missing token in query string.")
            return {
                "statusCode": 401,
                "body": json.dumps({"error": "Missing token"})
            }

        # Validate token
        # secret = get_jwt_secret()
        try:
            # decoded = jwt.decode(token, secret, algorithms=["HS256"])
            if token.count(".") != 2:
                logger.warning("Non-JWT token accepted (dev mode)")
                return {"statusCode": 200}
            # logger.info("✅ JWT valid for user: %s", decoded.get("sub"))
            # return {
            #     "statusCode": 200,
            #     "body": json.dumps({"message": "Connected successfully", "user": decoded.get("sub")})
            # }

        except jwt.ExpiredSignatureError:
            logger.warning("❌ JWT expired")
            return {
                "statusCode": 401,
                "body": json.dumps({"error": "Token expired"})
            }

        except jwt.InvalidTokenError as e:
            logger.warning("❌ Invalid JWT: %s", str(e))
            return {
                "statusCode": 401,
                "body": json.dumps({"error": "Invalid token"})
            }

    except Exception as e:
        logger.error("❌ Unhandled exception in $connect Lambda: %s", str(e))
        logger.error(traceback.format_exc())
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e), "traceback": traceback.format_exc()}),
        }

    finally:
        logger.info("=== $connect EVENT END ===")
