from typing import Dict, Any, List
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
from .gsuite_tools.gsuite_calendar_tools import upsert_calendar_event
COMMON_LANGUAGE_ACTION = "Editing calendar information..."

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="update_calendar_event",
        description="Update an existing calendar event. You MUST provide the event_id of the event to be modified.",
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "username": {"type": "string"},
                    "event_id": {
                        "type": "string", 
                        "description": "The unique ID of the existing event to modify."
                    },
                    "title": {"type": "string", "description": "New title for the event"},
                    "summary": {"type": "string", "description": "New description/summary for the event"},
                    "startyear": {"type": "integer"},
                    "startmonth": {"type": "integer"},
                    "startday": {"type": "integer"},
                    "starthour": {"type": "integer"},
                    "startminute": {"type": "integer", "default": 0},
                    "duration_minutes": {"type": "integer", "default": 30},
                    "recurrence_rrule": {"type": "string", "description": "Update recurrence logic (e.g. 'RRULE:FREQ=WEEKLY')"},
                    "mode": {"type": "string", "enum": ["update", "draft"], "default": "update"}
                },
                "required": [
                    "username", 
                    "event_id", 
                    "title", 
                    "summary", 
                    "startyear", 
                    "startmonth", 
                    "startday", 
                    "starthour"
                ],
                "additionalProperties": False,
            }
        ),
    )
)
def handle(connection_id: str, tool_input: Dict[str, Any], tool_use_id: str, user_id: str) -> ToolResultContentBlock:
    try:
        # 1. Setup Timezone and Datetime
        tz = ZoneInfo("America/New_York")
        
        # We wrap in int() to ensure no string-type errors from the LLM payload
        start_dt = datetime(
            int(tool_input["startyear"]),
            int(tool_input["startmonth"]),
            int(tool_input["startday"]),
            int(tool_input["starthour"]),
            int(tool_input.get("startminute", 0)),
            tzinfo=tz
        )
        
        duration = int(tool_input.get("duration_minutes", 30))
        end_dt = start_dt + timedelta(minutes=duration)

        # 2. Extract Logic Fields
        # event_id is now guaranteed by the SPEC 'required' field
        event_id = tool_input["event_id"]
        mode = tool_input.get("mode", "update")
        rrule = tool_input.get("recurrence_rrule")

        # 3. Handle Draft Mode
        if mode == "draft":
            return ToolResultContentBlock(
                toolResult=ToolResult(
                    toolUseId=tool_use_id,
                    content=[TextContentBlock(text=f"Update Draft: Changing '{tool_input['title']}' for {start_dt.strftime('%Y-%m-%d')}")]
                )
            )

        # 4. API Execution
        service = get_calendar_service(user_id)
        
        # By calling upsert with an event_id, our helper performs a service.events().patch()
        result = upsert_calendar_event(
            service=service,
            event_id=event_id,
            summary=tool_input["title"],
            description=tool_input["summary"],
            start_iso=start_dt.isoformat(),
            end_iso=end_dt.isoformat(),
            recurrence=[rrule] if rrule else None
        )

        result_text = f"Successfully updated event: {result.get('summary')} (ID: {event_id})"
        
        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[TextContentBlock(text=result_text)]
            )
        )

    except Exception as e:
        # Detailed error reporting helps the LLM understand if the event_id was invalid
        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[TextContentBlock(text=f"Update failed: {str(e)}")]
            )
        )