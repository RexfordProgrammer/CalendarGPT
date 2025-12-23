from typing import Dict, Any, List, Tuple, Set
from datetime import datetime
from zoneinfo import ZoneInfo

from ..pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
    JsonContent,
)

from .gsuite_tools.gsuite_auth import get_calendar_service
from .gsuite_tools.gsuite_calendar_tools import get_calendar_events


# ==========================================================
# Tool SPEC (AUTHORITATIVE RANGE TOOL)
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="get_calendar_events",
        description=(
            "Retrieve ALL Google Calendar events within a REQUIRED time range. "
            "This tool MUST be used before answering any questions involving "
            "dates, availability, conflicts, or scheduling.\n\n"

            "CALL FREQUENCY CONSTRAINT:\n"
            "- This tool MAY be called AT MOST ONCE per conversational turn-set.\n"
            "- A turn-set is defined as the user request plus all internal reasoning "
            "and follow-up steps required to answer it.\n"
            "- After this tool returns, its result MUST be treated as FINAL and "
            "AUTHORITATIVE for the specified range.\n"
            "- The tool MUST NOT be called again unless the user explicitly requests "
            "a DIFFERENT time range.\n\n"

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
                                    "Start of range (inclusive), ISO 8601 with timezone."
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
# Normalization + robust deduping
# ==========================================================

def normalize_calendar_events(raw_events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Collapse repeating Google Calendar events.

    Rules:
    - If an event is recurring, keep ONLY the first occurrence in the range.
    - Non-recurring events are kept as-is.
    - Google Calendar recurrence expansion is treated as an artifact.
    """

    normalized: List[Dict[str, Any]] = []
    seen_recurring: Set[str] = set()
    seen_single: Set[str] = set()

    # Sort so "first" is deterministic (earliest start wins)
    def start_key(e: Dict[str, Any]) -> str:
        return e.get("start", {}).get("dateTime") or e.get("start", {}).get("date") or ""

    for event in sorted(raw_events, key=start_key):
        start = event["start"].get("dateTime") or event["start"].get("date")
        end = event["end"].get("dateTime") or event["end"].get("date")
        title = event.get("summary", "")

        recurring_id = event.get("recurringEventId")

        # ---- Recurring: keep first only ----
        if recurring_id:
            if recurring_id in seen_recurring:
                continue

            seen_recurring.add(recurring_id)

            normalized.append(
                {
                    "id": event.get("id"),
                    "seriesId": recurring_id,
                    "title": title,
                    "start": start,   # first occurrence only
                    "end": end,
                    "allDay": "date" in event["start"],
                    #TODO: Remove the calendar indicator
                    "calendar": event.get("calendarName"),
                    "isRecurring": True,
                }
            )
            continue

        # ---- Non-recurring ----
        event_id = event.get("id")
        if event_id in seen_single:
            continue

        seen_single.add(event_id)

        normalized.append(
            {
                "id": event_id,
                "seriesId": None,
                "title": title,
                "start": start,
                "end": end,
                "allDay": "date" in event["start"],
                "calendar": event.get("calendarName"),
                "isRecurring": False,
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
    user_id,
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

    # Defensive timezone enforcement
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=ZoneInfo("America/New_York"))
    if end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=ZoneInfo("America/New_York"))

    # ---- Fetch events ----
    service = get_calendar_service(user_id)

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
