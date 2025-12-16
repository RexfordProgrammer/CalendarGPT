from typing import Dict, Any
from datetime import datetime
from zoneinfo import ZoneInfo

from .gsuite_tools.gsuite_auth import get_calendar_service
from .gsuite_tools.gsuite_calendar_tools import get_calendar_events

from on_send_message.pydantic_types.pydantic_models import (
    ToolResultContentBlock, TextContentBlock
)
from on_send_message.pydantic_types.pydantic_input_comps import (
    ToolResult, JsonContent, FullToolSpec, ToolSpec, ToolInputSchema
)

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="get_calendar_events",
        description="Get Google Calendar events in range",
        inputSchema=ToolInputSchema(
            json={
                "type": "object",
                "properties": {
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

    # try:
    startyear = int(tool_input["startyear"])
    startmonth = int(tool_input["startmonth"])
    startday = int(tool_input["startday"])
    starthour = int(tool_input["starthour"])

    # Optional fields
    startminute = int(tool_input.get("startminute", 0))
    endyear = int(tool_input.get("endyear", startyear))
    endmonth = int(tool_input.get("endmonth", startmonth))
    endday = int(tool_input.get("endday", startday+1))
    endhour = int(tool_input.get("endhour", starthour))
    endminute = int(tool_input.get("endminute", startminute))

    # Build datetimes (UTC)
    start_dt = datetime(
        startyear, startmonth, startday,
        starthour, startminute,
        tzinfo=ZoneInfo("America/New_York")
    )
    end_dt = datetime(
        endyear, endmonth, endday,
        endhour, endminute,
        tzinfo=ZoneInfo("America/New_York")
    )

    service = get_calendar_service("rex")

    result = get_calendar_events(
        service,
        start_dt=start_dt,
        end_dt=end_dt,
    )
    print ("API result", result)

    jc = JsonContent(
        json={
            "result": result
        }
    )

    return ToolResultContentBlock(
        toolResult=ToolResult(
            toolUseId=tool_use_id,
            content=[jc]
        )
    )

    # except Exception as e:
    #     print (e)
    #     tb = TextContentBlock(text=f"Calendar event creation failed: {e}")
    #     return ToolResultContentBlock(
    #         toolResult=ToolResult(
    #             toolUseId=tool_use_id,
    #             content=[tb]
    #         )
    #     )
