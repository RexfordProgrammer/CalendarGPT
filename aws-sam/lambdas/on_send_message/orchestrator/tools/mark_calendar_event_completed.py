from typing import Dict, Any
from datetime import datetime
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
from .gsuite_tools.gsuite_calendar_tools import (
    get_calendar_event,
    update_calendar_event,
)

COMMON_LANGUAGE_ACTION = "Marking event completed..."

# ==========================================================
# Tool SPEC
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="mark_calendar_event_completed",
        description=(
            "Mark a Google Calendar event as completed using "
            "extendedProperties.private. Operation is idempotent "
            "and does not modify visible fields."
        ),
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "Google Calendar event ID",
                    },
                    "apply_to_series": {
                        "type": "boolean",
                        "default": False,
                        "description": (
                            "If true and the event is part of a recurring series, "
                            "mark the entire series as completed."
                        ),
                    },
                },
                "required": ["event_id"],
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
    try:
        event_id = tool_input["event_id"]
        apply_to_series = tool_input.get("apply_to_series", False)

        service = get_calendar_service(user_id)

        # ---- Fetch authoritative event ----
        event = get_calendar_event(service, event_id)

        private_props = (
            event
            .setdefault("extendedProperties", {})
            .setdefault("private", {})
        )

        # ---- Idempotency check ----
        if private_props.get("callstorm_status") == "completed":
            return ToolResultContentBlock(
                toolResult=ToolResult(
                    toolUseId=tool_use_id,
                    content=[
                        TextContentBlock(
                            text="Event already marked as completed."
                        )
                    ],
                )
            )

        now = datetime.now(ZoneInfo("America/New_York")).isoformat(timespec="seconds")

        private_props["callstorm_status"] = "completed"
        private_props["callstorm_completed_at"] = now

        # ---- Persist update ----
        update_calendar_event(
            service=service,
            event_id=event_id,
            event_body=event,
            apply_to_series=apply_to_series,
        )

        scope = "series" if apply_to_series else "event"

        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[
                    TextContentBlock(
                        text=f"Marked calendar {scope} as completed."
                    )
                ],
            )
        )

    except Exception as e:
        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[
                    TextContentBlock(
                        text=f"Failed to mark event completed: {e}"
                    )
                ],
            )
        )
