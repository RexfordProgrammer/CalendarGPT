from typing import Dict, Any
from datetime import datetime, timezone

from .gsuite_tools.gsuite_auth import get_calendar_service
from .gsuite_tools.gsuite_calendar_tools import create_calendar_event

from on_send_message.pydantic_types.pydantic_models import (
    ToolResultContentBlock, TextContentBlock
)
from on_send_message.pydantic_types.pydantic_input_comps import (
    ToolResult, JsonContent, FullToolSpec, ToolSpec, ToolInputSchema
)

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="put_calendar_event",
        description="Create a Google Calendar event",
        inputSchema=ToolInputSchema(
            json={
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
).model_dump(by_alias=True)


def handle(
    connection_id: str,
    tool_input: Dict[str, Any],
    tool_use_id: str
) -> ToolResultContentBlock:
    """
    Create a Google Calendar event and ALWAYS return ToolResultContentBlock
    """

    try:
        # Required fields
        title = (tool_input["title"])
        summary = (tool_input["summary"])
        startyear = int(tool_input["startyear"])
        startmonth = int(tool_input["startmonth"])
        startday = int(tool_input["startday"])
        starthour = int(tool_input["starthour"])

        # Optional fields
        startminute = int(tool_input.get("startminute", 0))
        endyear = int(tool_input.get("endyear", startyear))
        endmonth = int(tool_input.get("endmonth", startmonth))
        endday = int(tool_input.get("endday", startday))
        endhour = int(tool_input.get("endhour", starthour))
        endminute = int(tool_input.get("endminute", startminute))

        # Build datetimes (UTC)
        start_dt = datetime(
            startyear, startmonth, startday,
            starthour, startminute,
            tzinfo=timezone.utc
        )
        end_dt = datetime(
            endyear, endmonth, endday,
            endhour, endminute,
            tzinfo=timezone.utc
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

        jc = JsonContent(
            json={
                "status": "created",
                "eventId": title,
                "title": title,
                "start": start_dt.isoformat(),
                "end": end_dt.isoformat(),
            }
        )

        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[jc]
            )
        )

    except Exception as e:
        tb = TextContentBlock(text=f"Calendar event creation failed: {e}")
        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[tb]
            )
        )
