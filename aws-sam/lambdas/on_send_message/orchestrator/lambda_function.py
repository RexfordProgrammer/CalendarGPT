"""Main running portion"""
import os
import json
import boto3

from .db_tools import save_user_message
from .agent_orchestrator_main import call_orchestrator

dynamodb = boto3.resource("dynamodb")


def lambda_handler(event, context):  # pylint: disable=unused-argument
    """Main Entry Point from AWS"""

    request_context = event["requestContext"]
    connection_id = request_context["connectionId"]

    # -----------------------------
    # AUTH: resolve identity from connection_id
    # -----------------------------
    connections_table = dynamodb.Table(os.environ["WS_CONNECTIONS_TABLE"])

    resp = connections_table.get_item(Key={"connection_id": connection_id})
    identity = resp.get("Item")

    if not identity:
        # Connection is not authenticated — reject silently
        print(f"Unauthenticated connection: {connection_id}")
        return {"statusCode": 401}

    user_id = identity["user_id"]

    # -----------------------------
    # Parse incoming message
    # -----------------------------
    try:
        body = json.loads(event.get("body") or "{}")
    except Exception:  # pylint: disable=broad-exception-caught
        body = {}

    user_message = (body.get("body") or "").strip()

    if user_message:
        save_user_message(connection_id, user_message)
    else:
        save_user_message(connection_id, "(connected)")

    # -----------------------------
    # API Gateway management client
    # -----------------------------
    api_id = request_context["apiId"]
    stage = request_context["stage"]
    region = os.environ["AWS_REGION"]

    apigw = boto3.client(
        "apigatewaymanagementapi",
        endpoint_url=f"https://{api_id}.execute-api.{region}.amazonaws.com/{stage}",
    )

    # -----------------------------
    # Orchestrator call (trusted identity)
    # -----------------------------
    call_orchestrator(
        connection_id=connection_id,
        apigw=apigw,
        user_id=user_id,
    )

    return {"statusCode": 200}
