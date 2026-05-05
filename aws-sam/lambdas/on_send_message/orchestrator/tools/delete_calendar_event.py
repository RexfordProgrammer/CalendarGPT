from typing import Dict, Any

from ..pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    TextContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
)

from .gsuite_tools.gsuite_auth import get_calendar_service
from .gsuite_tools.gsuite_calendar_tools import delete_calendar_event

COMMON_LANGUAGE_ACTION = "Deleting event..."

# ==========================================================
# Tool SPEC
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="delete_calendar_event",
        description="Delete an existing Google Calendar event by event ID",
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "username": {
                        "type": "string",
                        "description": "Calendar owner username / email",
                    },
                    "event_id": {
                        "type": "string",
                        "description": "Google Calendar event ID to delete",
                    },
                    "mode": {
                        "type": "string",
                        "enum": ["delete", "draft"],
                        "default": "delete",
                        "description": "draft = do not delete, just confirm what would happen",
                    },
                },
                "required": ["username", "event_id"],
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
    Delete a Google Calendar event.
    Always returns ToolResultContentBlock.
    """
    try:
        event_id = tool_input["event_id"]
        mode = tool_input.get("mode", "delete")

        # --------------------------
        # Draft mode (no mutation)
        # --------------------------
        if mode == "draft":
            result_text = (
                "Calendar event deletion draft (not deleted):\n"
                f"Event ID: {event_id}\n"
                "Reply with confirmation if you'd like this event removed."
            )

            return ToolResultContentBlock(
                toolResult=ToolResult(
                    toolUseId=tool_use_id,
                    content=[TextContentBlock(text=result_text)],
                )
            )

        # --------------------------
        # Delete event
        # --------------------------
        service = get_calendar_service(user_id)

        delete_calendar_event(
            service=service,
            event_id=event_id,
        )

        result_text = (
            "Calendar event deleted successfully:\n"
            f"Event ID: {event_id}"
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
                        text=f"Calendar event deletion failed: {e}"
                    )
                ],
            )
        )
