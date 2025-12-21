"""
Persistent storage for Google OAuth Credentials using S3.

WARNING:
- Only pickle google.oauth2.credentials.Credentials
- Bucket MUST be private
- IAM MUST be tightly scoped
"""

import pickle
import boto3
from botocore.exceptions import ClientError
from google.oauth2.credentials import Credentials

s3 = boto3.client("s3")

BUCKET = "callstorm-pickles"
KEY_PREFIX = "users/oauth/"


# -----------------------------
# Helpers
# -----------------------------

def _key(username: str) -> str:
    return f"{KEY_PREFIX}{username}.pickle"


# -----------------------------
# Write credentials
# -----------------------------

def set_user_credentials(username: str, creds: Credentials) -> None:
    """
    Persist Google OAuth Credentials for a user.

    creds MUST be an instance of google.oauth2.credentials.Credentials
    """
    if not isinstance(creds, Credentials):
        raise TypeError("Only google.oauth2.credentials.Credentials may be pickled")

    data = pickle.dumps(creds, protocol=pickle.HIGHEST_PROTOCOL)

    s3.put_object(
        Bucket=BUCKET,
        Key=_key(username),
        Body=data,
        ContentType="application/octet-stream",
        ServerSideEncryption="AES256",
    )


# -----------------------------
# Check existence
# -----------------------------

def has_credentials(username: str) -> bool:
    try:
        s3.head_object(
            Bucket=BUCKET,
            Key=_key(username),
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "404":
            return False
        raise


# -----------------------------
# Load credentials
# -----------------------------

def get_user_credentials(username: str) -> Credentials:
    """
    Load Google OAuth Credentials for a user.
    """
    response = s3.get_object(
        Bucket=BUCKET,
        Key=_key(username),
    )

    body = response["Body"].read()
    creds = pickle.loads(body)

    if not isinstance(creds, Credentials):
        raise ValueError("Stored pickle is not a Google Credentials object")

    return creds
