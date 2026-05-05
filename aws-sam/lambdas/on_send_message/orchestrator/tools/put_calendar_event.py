from typing import Dict, Any
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    TextContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
)

from .gsuite_tools.gsuite_auth import get_calendar_service
from .gsuite_tools.gsuite_calendar_tools import create_calendar_event

COMMON_LANGUAGE_ACTION = "Creating event..."

# ==========================================================
# Tool SPEC (MUST remain a Pydantic model)
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="put_calendar_event",
        description="Create or draft a Google Calendar event",
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "username": {"type": "string"},
                    "title": {"type": "string"},
                    "summary": {"type": "string"},

                    "startyear": {"type": "integer"},
                    "startmonth": {"type": "integer"},
                    "startday": {"type": "integer"},
                    "starthour": {"type": "integer"},
                    "startminute": {"type": "integer"},

                    "endyear": {"type": "integer"},
                    "endmonth": {"type": "integer"},
                    "endday": {"type": "integer"},
                    "endhour": {"type": "integer"},
                    "endminute": {"type": "integer"},

                    "duration_minutes": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 1440,
                        "description": "Used if end time is not provided (default: 30)"
                    },
                    "mode": {
                        "type": "string",
                        "enum": ["create", "draft"],
                        "default": "create",
                        "description": "draft = do not create event, just return normalized details"
                    },
                },
                "required": [
                    "username",
                    "title",
                    "summary",
                    "startyear",
                    "startmonth",
                    "startday",
                    "starthour",
                ],
                "additionalProperties": False,
            }
        ),
    )
)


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
    Create or draft a Google Calendar event.
    Always returns ToolResultContentBlock.
    """
    try:
        # --------------------------
        # Required fields
        # --------------------------
        title = tool_input["title"]
        summary = tool_input["summary"]

        startyear = int(tool_input["startyear"])
        startmonth = int(tool_input["startmonth"])
        startday = int(tool_input["startday"])
        starthour = int(tool_input["starthour"])
        startminute = int(tool_input.get("startminute", 0))

        mode = tool_input.get("mode", "create")
        duration_minutes = int(tool_input.get("duration_minutes", 30))

        tz = ZoneInfo("America/New_York")

        start_dt = datetime(
            startyear,
            startmonth,
            startday,
            starthour,
            startminute,
            tzinfo=tz,
        )

        # --------------------------
        # End time resolution
        # --------------------------
        if "endyear" in tool_input:
            end_dt = datetime(
                int(tool_input.get("endyear", startyear)),
                int(tool_input.get("endmonth", startmonth)),
                int(tool_input.get("endday", startday)),
                int(tool_input.get("endhour", starthour)),
                int(tool_input.get("endminute", startminute)),
                tzinfo=tz,
            )
        else:
            end_dt = start_dt + timedelta(minutes=duration_minutes)

        if end_dt <= start_dt:
            raise ValueError("End time must be after start time")

        # --------------------------
        # Draft mode (no mutation)
        # --------------------------
        if mode == "draft":
            result_text = (
                "Calendar event draft (not created):\n"
                f"Title: {title}\n"
                f"Start: {start_dt.isoformat()}\n"
                f"End: {end_dt.isoformat()}\n"
                "Reply with confirmation if you'd like this added."
            )

            return ToolResultContentBlock(
                toolResult=ToolResult(
                    toolUseId=tool_use_id,
                    content=[TextContentBlock(text=result_text)],
                )
            )

        # --------------------------
        # Create event
        # --------------------------
        service = get_calendar_service(user_id)

        create_calendar_event(
            service,
            summary=title,
            description=summary,
            location="",
            startdate=start_dt.isoformat(timespec="seconds"),
            enddate=end_dt.isoformat(timespec="seconds"),
        )

        result_text = (
            "Calendar event created:\n"
            f"Title: {title}\n"
            f"Start: {start_dt.isoformat()}\n"
            f"End: {end_dt.isoformat()}"
        )

        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[TextContentBlock(text=result_text)],
            )
        )

    except Exception as e:
        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[
                    TextContentBlock(
                        text=f"Calendar event failed: {e}"
                    )
                ],
            )
        )
