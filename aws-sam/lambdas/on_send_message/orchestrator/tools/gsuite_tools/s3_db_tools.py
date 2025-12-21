import json
import boto3
from botocore.exceptions import ClientError

s3 = boto3.client("s3")

BUCKET = "callstorm-pickles"
KEY_PREFIX = "users/oauth/"


def _key(user_id: str) -> str:
    return f"{KEY_PREFIX}{user_id}.json"


def has_token(user_id: str) -> bool:
    try:
        s3.head_object(Bucket=BUCKET, Key=_key(user_id))
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] in ("404", "NoSuchKey"):
            return False
        raise


def set_user_refresh_token(user_id: str, refresh_token: str) -> None:
    s3.put_object(
        Bucket=BUCKET,
        Key=_key(user_id),
        Body=json.dumps({
            "refresh_token": refresh_token,
        }),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )


def get_user_refresh_token(user_id: str) -> str | None:
    try:
        obj = s3.get_object(Bucket=BUCKET, Key=_key(user_id))
    except ClientError as e:
        if e.response["Error"]["Code"] in ("404", "NoSuchKey"):
            return None
        raise

    data = json.loads(obj["Body"].read())
    return data.get("refresh_token")
