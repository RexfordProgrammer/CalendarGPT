"""Main running portion"""
import os
import json
import boto3

from .db_tools import save_user_message
from .agent_orchestrator_main import call_orchestrator


def lambda_handler(event, context): #pylint: disable=unused-argument
    """Main Entry Point from AWS"""
    connection_id = event["requestContext"]["connectionId"]

    try:
        body = json.loads(event.get("body") or "{}")
    except Exception: #pylint: disable=broad-exception-caught
        body = {}
    user_message = (body.get("body") or "").strip()

    if user_message:
        save_user_message(connection_id, user_message)
    else:
        save_user_message( connection_id, "(connected)")
    print (event)


    api_id = event["requestContext"]["apiId"]
    stage = event["requestContext"]["stage"]
    region = os.environ["AWS_REGION"]

    apigw = boto3.client(
        "apigatewaymanagementapi",
        endpoint_url=f"https://{api_id}.execute-api.{region}.amazonaws.com/{stage}",
    )


    
    # apigw = boto3.client(
    #     "apigatewaymanagementapi",
    #     endpoint_url=f"https://{domain}/{stage}",
    #     region_name=os.getenv("AWS_REGION", "us-east-1"),
    # )
    
    call_orchestrator(connection_id, apigw)
    return {"statusCode": 200}
