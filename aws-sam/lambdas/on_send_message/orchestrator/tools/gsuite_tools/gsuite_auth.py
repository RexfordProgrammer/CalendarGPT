"""This is a mechanism for authenticating with gsuite svcs"""

from pathlib import Path
from google_auth_oauthlib.flow import Flow, InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from .s3_db_tools import has_pickle, get_pickle, set_pickle

SCOPES = ["https://www.googleapis.com/auth/calendar"]
BASE_DIR = Path(__file__).resolve().parent
CREDENTIALS_PATH = BASE_DIR / "credentials.json"
# TOKEN_PATH = BASE_DIR / "token.pickle"


REDIRECT_URI = "https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/oauth/callback"

# def get_oauth_url(username: str) -> str:
#     flow = Flow.from_client_secrets_file(
#         CREDENTIALS_PATH,
#         scopes=SCOPES,
#         redirect_uri=REDIRECT_URI,
#     )

#     auth_url, state = flow.authorization_url(
#         access_type="offline",
#         include_granted_scopes="true",
#         prompt="consent",
#     )

#     # Store `state` temporarily (DynamoDB or in-memory cache)
#     store_oauth_state(username, state)

#     return auth_url


def get_calendar_service(username:str):
    """gets service"""
    creds = None
    
    if has_pickle(username):
        print ("pickle exists")
        creds = get_pickle(username)
        print ("got pickle")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print ("Refreshed pickle")
            creds.refresh(Request())
        else:
            print ("trying to get a pickle")
            print (CREDENTIALS_PATH)
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_PATH, SCOPES
            )
            creds = flow.run_local_server(port=0)
        print("Setting Pickle in S3")
        set_pickle("rex",creds)

    return build("calendar", "v3", credentials=creds)
