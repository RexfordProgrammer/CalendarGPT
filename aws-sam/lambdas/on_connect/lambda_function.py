import json
import jwt
import os
import boto3
import logging
import time
import traceback

logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

dynamodb = boto3.resource("dynamodb")
secrets = boto3.client("secretsmanager")

_cached_secret = None

def get_jwt_secret():
    global _cached_secret
    if _cached_secret:
        return _cached_secret

    secret_name = os.environ["JWT_SECRET_NAME"]
    resp = secrets.get_secret_value(SecretId=secret_name)
    _cached_secret = resp["SecretString"]
    return _cached_secret


def lambda_handler(event, context):
    logger.info("=== $connect START ===")

    try:
        connection_id = event["requestContext"]["connectionId"]
        qs = event.get("queryStringParameters") or {}
        token = qs.get("token")

        if not token:
            logger.warning("Missing JWT")
            return {"statusCode": 401}

        # Validate JWT
        try:
            decoded = jwt.decode(
                token,
                get_jwt_secret(),
                algorithms=["HS256"],
                options={"require": ["exp", "iat", "sub"]}
            )
        except jwt.ExpiredSignatureError:
            logger.warning("JWT expired")
            return {"statusCode": 401}
        except jwt.InvalidTokenError as e:
            logger.warning("Invalid JWT: %s", str(e))
            return {"statusCode": 401}

        user_id = decoded["sub"]
        exp = decoded["exp"]

        table = dynamodb.Table(os.environ["WS_CONNECTIONS_TABLE"])

        table.put_item(
            Item={
                "connection_id": connection_id,
                "user_id": user_id,
                "connected_at": int(time.time()),
                "jwt_exp": exp,
            }
        )

        logger.info("Connection %s authenticated as %s", connection_id, user_id)
        return {"statusCode": 200}

    except Exception as e:
        logger.error("Unhandled error in $connect: %s", str(e))
        logger.error(traceback.format_exc())
        return {"statusCode": 500}

    finally:
        logger.info("=== $connect END ===")
