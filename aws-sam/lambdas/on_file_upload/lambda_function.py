"""Main running portion"""
import os
import json
import boto3

from .db_tools import save_file


def lambda_handler(event, context): #pylint: disable=unused-argument
    """Main Entry Point from AWS"""
    connection_id = event["requestContext"]["connectionId"]
    domain = event["requestContext"]["domainName"]
    stage = event["requestContext"]["stage"]

    try:
        body = json.loads(event.get("body") or "{}")
    except Exception: #pylint: disable=broad-exception-caught
        body = {}

    user_message = (body.get("text") or "").strip()
    if user_message:
        save_file(connection_id, file_bytes, file_name)
    else:
        save_file( connection_id, "(connected)")

    apigw = boto3.client(
        "apigatewaymanagementapi",
        endpoint_url=f"https://{domain}/{stage}",
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )
    save_file(connection_id, apigw)
    return {"statusCode": 200}
