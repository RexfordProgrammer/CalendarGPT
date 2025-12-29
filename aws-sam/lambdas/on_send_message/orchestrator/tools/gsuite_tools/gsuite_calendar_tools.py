from datetime import datetime
from typing import List, Dict, Any

"""helpers for interacting with calendar service"""
def create_calendar_event(service, summary="", 
                          location="", description="", 
                          startdate="2025-12-20T14:00:00",
                          enddate =  "2025-12-20T15:00:00",
                          timezone="America/New_York"):
    """Create Calendar Event"""
    event = {
        "summary": summary,
        "location": location,
        "description": description,
        "start": {
            "dateTime": startdate,
            "timeZone": timezone,
        },
        "end": {
            "dateTime":enddate,
            "timeZone": timezone,
        },
    }

    created_event = service.events().insert(
        calendarId="primary",
        body=event
    ).execute()

    print("Event created:")
    print(created_event.get("htmlLink"))

def get_calendar_events(service, start_dt: datetime, end_dt: datetime) -> List[Dict]:
    all_events = []

    calendars = service.calendarList().list().execute().get("items", [])

    for cal in calendars:
        cal_id = cal["id"]

        events_result = service.events().list(
            calendarId=cal_id,
            timeMin=start_dt.isoformat(),
            timeMax=end_dt.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        for event in events_result.get("items", []):
            event["calendarId"] = cal_id
            event["calendarName"] = cal.get("summary")
            all_events.append(event)

    return all_events

def get_calendar_event(service, event_id: str) -> Dict[str, Any]:
    return service.events().get(calendarId="primary", eventId=event_id).execute()


def update_calendar_event(
    service,
    event_id: str,
    event_body: Dict[str, Any],
    apply_to_series: bool = False,
):
    if apply_to_series and event_body.get("recurringEventId"):
        event_id = event_body["recurringEventId"]

    return service.events().patch(
        calendarId="primary",
        eventId=event_id,
        body=event_body,
    ).execute()
    
def delete_calendar_event(service, event_id: str) -> None:
    service.events().delete(
        calendarId="primary",
        eventId=event_id,
    ).execute()
