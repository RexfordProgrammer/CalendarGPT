from typing import Dict, Any
import json  # Add this import for JSON serialization
from on_send_message.pydantic_types.pydantic_models import (
    ToolResultContentBlock, ToolResult, FullToolSpec, 
    ToolSpec, ToolInputSchema, TextContentBlock
)
from on_send_message.tools.user_info_tools.user_info_handler import get_life_domain

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="get_user_info",
        description="Pull user information from database",
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "lifeDomain": {
                        "type": "string",
                        "enum": ["dailyTasks"],
                    },
                },
                "required": ["lifeDomain"],
                "additionalProperties": False,
            }
        ),
    )
)

def handle(connection_id: str, tool_input: Dict[str, Any], tool_use_id: str) -> ToolResultContentBlock:
    """Create a Google Calendar event and ALWAYS return ToolResultContentBlock"""
    try:
        if "lifeDomain" not in tool_input:
            raise ValueError("lifeDomain is required")

        lifedomain = tool_input["lifeDomain"]
        if lifedomain not in ["dailyTasks"]:
            raise ValueError("Invalid lifeDomain")

        lifeinfo = get_life_domain("rex", lifedomain)

        jc = TextContentBlock(
            text=json.dumps({  # Convert dict to JSON string
                "User Info": lifeinfo
            })
        )

        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[jc]
            )
        )
    except Exception as e:
        jc = TextContentBlock(
            text=json.dumps({  # Convert dict to JSON string
                "Error": str(e)
            })
        )
        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[jc]
            )
        )