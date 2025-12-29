from typing import Dict, Any
from ..pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
    JsonContent,
)
from .user_info_tools.user_info_handler import get_life_domain

COMMON_LANGUAGE_ACTION = "Updating memory..."


ALLOWED_LIFE_DOMAINS = [
    "dailyTasks",
    # "oneTimeTasks",
    # "previousJobsAndResponsibilities",
    # "birthdaysHolidaysAnniversaries",
    # "moodOnDay",
]

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="get_user_info",
        description=(
            "Retrieve a specific life domain for a user. "
            "Life domains are fixed, deterministic, and must "
            "come from the approved list."
        ),
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "lifeDomain": {
                        "type": "string",
                        "enum": ALLOWED_LIFE_DOMAINS,
                    },
                },
                "required": ["lifeDomain"],
                "additionalProperties": False,
            }
        ),
    )
)



def handle(
    connection_id: str,
    tool_input: Dict[str, Any],
    tool_use_id: str,
    user_id,
) -> ToolResultContentBlock:
    try:
        lifedomain = tool_input["lifeDomain"]

        values = get_life_domain(user_id, lifedomain)

        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[
                    JsonContent(
                        datajson={
                            "username": user_id,
                            "lifeDomain": lifedomain,
                            "items": values,
                        }
                    )
                ],
            )
        )

    except Exception as e:
        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[
                    JsonContent(
                        datajson={
                            "error": str(e),
                        }
                    )
                ],
            )
        )
