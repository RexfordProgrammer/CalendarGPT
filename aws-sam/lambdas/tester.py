from datetime import datetime
from on_send_message.tools.gsuite_tools.gsuite_auth import get_calendar_service
from on_send_message.tools.gsuite_tools.gsuite_calendar_tools import create_calendar_event, get_calendar_events
from zoneinfo import ZoneInfo

if __name__ == "__main__":
    service = get_calendar_service("rex")
    # create_calendar_event(service)
    stdate = (
        datetime(2025, 3, 7, 4, 5, tzinfo=ZoneInfo("America/New_York"))
        .isoformat(timespec="seconds")
    )
    enddate = (
        datetime(2025, 3, 7, 4, 5, tzinfo=ZoneInfo("America/New_York"))
        .isoformat(timespec="seconds")
    )
    
    get_calendar_events(service, stdate, enddate)
    
    # service = get_calendar_service("rex")
    
    # create_calendar_event(service,
    #                       summary = "",
    #                       location = "",
    #                       description = "",
    #                       startdate=stdate,
    #                       enddate=eddate,)
    
    #get_calendar_service()
    #Token Aquired
    # create_calendar_event()
    # BASE_DIR = Path(__file__).resolve().parent
    # TEMP_PATH = BASE_DIR/"token.pickle"
    # with open(BASE_DIR/"token.pickle", "rb") as token: # So this line reads bytes from local, loads the pickle and sends it to s3
    #     creds = pickle.load(token)
    #     write_pickle_to_s3("rex",creds)
    # with open (TEMP_PATH, "rb") as token:
    #     creds = pickle.load(token)
    # print (has_pickle("rex"))
    # print (get_pickle("rex"))