from typing import Dict, Any, List
from datetime import datetime
from zoneinfo import ZoneInfo

from on_send_message.pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
    JsonContent,
)

from on_send_message.tools.gsuite_tools.gsuite_auth import get_calendar_service
from on_send_message.tools.gsuite_tools.gsuite_calendar_tools import get_calendar_events


# ==========================================================
# Tool SPEC (AUTHORITATIVE RANGE TOOL)
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="get_calendar_events",
        description=(
            "Retrieve ALL Google Calendar events within a REQUIRED time range. "
            "This tool MUST be used before answering any questions involving "
            "dates, availability, conflicts, or scheduling. "
            "The returned events represent the COMPLETE and AUTHORITATIVE "
            "calendar data for the specified range."
        ),
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "range": {
                        "type": "object",
                        "description": (
                            "Inclusive start and exclusive end time range. "
                            "ALL calendar reasoning must be based on this range."
                        ),
                        "properties": {
                            "start": {
                                "type": "string",
                                "format": "date-time",
                                "description": (
                                    "Start of range (inclusive), ISO 8601 with timezone. "
                                    "Example: 2025-12-18T00:00:00-05:00"
                                ),
                            },
                            "end": {
                                "type": "string",
                                "format": "date-time",
                                "description": (
                                    "End of range (exclusive), ISO 8601 with timezone. "
                                    "Must be strictly AFTER start."
                                ),
                            },
                        },
                        "required": ["start", "end"],
                        "additionalProperties": False,
                    }
                },
                "required": ["range"],
                "additionalProperties": False,
            }
        ),
    )
)

# ==========================================================
# Normalization helpers
# ==========================================================

def normalize_calendar_events(raw_events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Normalize Google Calendar API events into a stable, LLM-friendly format.
    Deduplicates recurring instances safely.
    """
    normalized: List[Dict[str, Any]] = []
    seen_keys = set()

    for event in raw_events:
        start = event["start"].get("dateTime") or event["start"].get("date")
        end = event["end"].get("dateTime") or event["end"].get("date")

        # Unique key: recurring series + start time
        unique_key = (
            event.get("recurringEventId") or event.get("id"),
            start,
        )

        if unique_key in seen_keys:
            continue

        seen_keys.add(unique_key)

        normalized.append(
            {
                "id": event.get("id"),
                "seriesId": event.get("recurringEventId"),
                "title": event.get("summary"),
                "start": start,
                "end": end,
                "allDay": "date" in event["start"],
                "calendar": event.get("calendarName"),
                "isRecurring": "recurringEventId" in event,
            }
        )

    return normalized


# ==========================================================
# Tool handler
# ==========================================================

def handle(
    connection_id: str,
    tool_input: Dict[str, Any],
    tool_use_id: str,
) -> ToolResultContentBlock:
    """
    Retrieve Google Calendar events for a single authoritative time range.
    """

    # ---- Parse and validate range ----
    try:
        start_dt = datetime.fromisoformat(tool_input["range"]["start"])
        end_dt = datetime.fromisoformat(tool_input["range"]["end"])
    except Exception as exc:
        raise ValueError(f"Invalid ISO datetime range: {exc}") from exc

    if end_dt <= start_dt:
        raise ValueError("Calendar range end must be AFTER start")

    # Ensure timezone awareness (defensive)
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=ZoneInfo("America/New_York"))
    if end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=ZoneInfo("America/New_York"))

    # ---- Fetch events ----
    service = get_calendar_service("rex")

    raw_events = get_calendar_events(
        service=service,
        start_dt=start_dt,
        end_dt=end_dt,
    )

    events = normalize_calendar_events(raw_events)

    # ---- Return authoritative result ----
    return ToolResultContentBlock(
        toolResult=ToolResult(
            toolUseId=tool_use_id,
            content=[
                JsonContent(
                    datajson={
                        "source": "google_calendar",
                        "type": "calendar_events",
                        "timeZone": str(start_dt.tzinfo),
                        "range": {
                            "start": start_dt.isoformat(),
                            "end": end_dt.isoformat(),
                        },
                        "eventCount": len(events),
                        "events": events,
                    }
                )
            ],
        )
    )
