from typing import Dict, Any
import json

from ..pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
    TextContentBlock,
)

from .user_info_tools.user_info_handler import append_to_life_domain

COMMON_LANGUAGE_ACTION = "Updating memory..."

# ==========================================================
# Tool SPEC (VALID JSON SCHEMA)
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="save_user_info",
        description="Save user information to database",
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "lifeDomain": {
                        "type": "string",
                        "enum": ["dailyTasks"],
                    },
                    "information": {
                        "type": "string"
                    },
                },
                "required": ["lifeDomain", "information"],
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
        lifedomain = tool_input["lifeDomain"]
        information = tool_input["information"]

        append_to_life_domain(user_id, lifedomain, information)

        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[
                    TextContentBlock(
                        text="Information successfully appended."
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
                        text=json.dumps({"error": str(e)})
                    )
                ],
            )
        )
