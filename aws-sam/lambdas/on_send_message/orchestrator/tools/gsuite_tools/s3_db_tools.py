"""Tools for interacting with S3 Buckets"""
from pathlib import Path
import pickle
import boto3
from botocore.exceptions import ClientError

s3 = boto3.client("s3")
BUCKET = "callstorm-pickles"
KEY_BASE = "/users/"


#TODO: 
def set_pickle(username:str, obj):
    """writes a pickle to storage"""
    data = pickle.dumps(obj)
    pickkey = KEY_BASE+username
    s3.put_object(
        Bucket=BUCKET,
        Key=pickkey,
        Body=data,
        ContentType="application/octet-stream"
    )
 
def has_pickle(username:str):
    """checks if there is a stored pickle"""
    pickkey = KEY_BASE+username
    try:
        s3.head_object(
            Bucket=BUCKET,
            Key=pickkey
        )
        return True
    except ClientError:
        return False

SCOPES = ["https://www.googleapis.com/auth/calendar"]
BASE_DIR = Path(__file__).resolve().parent
CREDENTIALS_PATH = BASE_DIR / "credentials.json"
TOKEN_PATH = BASE_DIR / "token.pickle"

# pickle.dump(creds, body) this is used for what, creating the pickle?

def get_pickle(username:str):
    """gets the pickle for a user"""
    pickkey = KEY_BASE+username
    response = s3.get_object(
        Bucket = BUCKET,
        Key = pickkey,
    )
    body = response["Body"]
    creds = pickle.load(body)    
    return creds