from typing import Dict, Any
from datetime import datetime
from zoneinfo import ZoneInfo

from on_send_message.pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    TextContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
)

from on_send_message.tools.gsuite_tools.gsuite_auth import get_calendar_service
from on_send_message.tools.gsuite_tools.gsuite_calendar_tools import create_calendar_event


# ==========================================================
# Tool SPEC (MUST remain a Pydantic model)
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="put_calendar_event",
        description="Create a Google Calendar event",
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
) -> ToolResultContentBlock:
    """
    Create a Google Calendar event and ALWAYS return ToolResultContentBlock
    """
    try:
        title = tool_input["title"]
        summary = tool_input["summary"]

        startyear = int(tool_input["startyear"])
        startmonth = int(tool_input["startmonth"])
        startday = int(tool_input["startday"])
        starthour = int(tool_input["starthour"])

        startminute = int(tool_input.get("startminute", 0))
        endyear = int(tool_input.get("endyear", startyear))
        endmonth = int(tool_input.get("endmonth", startmonth))
        endday = int(tool_input.get("endday", startday))
        endhour = int(tool_input.get("endhour", starthour))
        endminute = int(tool_input.get("endminute", startminute))

        start_dt = datetime(
            startyear, startmonth, startday,
            starthour, startminute,
            tzinfo=ZoneInfo("America/New_York"),
        )
        end_dt = datetime(
            endyear, endmonth, endday,
            endhour, endminute,
            tzinfo=ZoneInfo("America/New_York"),
        )

        service = get_calendar_service("rex")

        create_calendar_event(
            service,
            summary=title,
            description=summary,
            location="",
            startdate=start_dt.isoformat(timespec="seconds"),
            enddate=end_dt.isoformat(timespec="seconds"),
        )

        result_text = (
            f"Calendar event created:\n"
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
                        text=f"Calendar event creation failed: {e}"
                    )
                ],
            )
        )
