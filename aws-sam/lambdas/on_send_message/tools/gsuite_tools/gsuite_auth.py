"""This is a mechanism for authenticating with gsuite svcs"""

from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from on_send_message.tools.gsuite_tools.s3_db_tools import has_pickle, get_pickle, set_pickle
# from datetime import datetime, timedelta

SCOPES = ["https://www.googleapis.com/auth/calendar"]
BASE_DIR = Path(__file__).resolve().parent
CREDENTIALS_PATH = BASE_DIR / "credentials.json"
TOKEN_PATH = BASE_DIR / "token.pickle"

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
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_PATH, SCOPES
            )
            creds = flow.run_local_server(port=0)
        print("Setting Pickle in S3")
        set_pickle("rex",creds)

    return build("calendar", "v3", credentials=creds)
