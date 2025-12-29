from typing import Dict, Any
from datetime import date, timedelta

from ..pydantic_types.pydantic_models import (
    ToolResultContentBlock,
    ToolResult,
    FullToolSpec,
    ToolSpec,
    ToolInputSchema,
    JsonContent,
)

# ==========================================================
# Constants
# ==========================================================

COMMON_LANGUAGE_ACTION = "Refining specific date..."


WEEKDAY_INDEX = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

RELATIVE_DAYS = {
    "today": 0,
    "tomorrow": 1,
    "day after tomorrow": 2,
    "yesterday": -1,
}

# ==========================================================
# Tool SPEC
# ==========================================================

SPEC = FullToolSpec(
    toolSpec=ToolSpec(
        name="resolve_date_reference",
        description=(
            "Resolve natural language date references (e.g., "
            "'Wednesday', 'next Wednesday', 'last week', "
            "'saturday after this saturday') into a concrete calendar date. "
            "Resolution is deterministic and based on the provided current date."
        ),
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "reference": {
                        "type": "string",
                        "description": "Natural language date reference",
                    },
                    "currentDate": {
                        "type": "string",
                        "description": "Current date in ISO format (YYYY-MM-DD)",
                    },
                },
                "required": ["reference", "currentDate"],
                "additionalProperties": False,
            }
        ),
    )
)

# ==========================================================
# Helper functions
# ==========================================================

def next_weekday_after(anchor: date, target_idx: int) -> date:
    """Return the next target weekday strictly AFTER anchor."""
    delta = (target_idx - anchor.weekday()) % 7
    if delta == 0:
        delta = 7
    return anchor + timedelta(days=delta)


def resolve_simple_weekday(
    weekday: str,
    today: date,
    modifier: str | None,
) -> date:
    target_idx = WEEKDAY_INDEX[weekday]
    today_idx = today.weekday()

    delta = (target_idx - today_idx) % 7
    if delta == 0:
        delta = 7

    if modifier == "this":
        delta = target_idx - today_idx
        if delta < 0:
            delta += 7
    elif modifier == "next":
        delta += 7
    elif modifier == "last":
        delta -= 7

    return today + timedelta(days=delta)

# ==========================================================
# Core resolver
# ==========================================================

def resolve_reference(ref: str, today: date) -> date:
    ref = ref.strip().lower()

    # ----------------------
    # Relative day phrases
    # ----------------------
    if ref in RELATIVE_DAYS:
        return today + timedelta(days=RELATIVE_DAYS[ref])

    # ----------------------
    # "<weekday> after <anchor>"
    # ----------------------
    tokens = ref.split()
    if "after" in tokens:
        after_idx = tokens.index("after")

        if after_idx == 0 or after_idx == len(tokens) - 1:
            raise ValueError(f"Invalid 'after' usage in '{ref}'")

        target_weekday = tokens[0]
        anchor_phrase = " ".join(tokens[after_idx + 1 :])

        if target_weekday not in WEEKDAY_INDEX:
            raise ValueError(f"Unknown weekday '{target_weekday}'")

        anchor_date = resolve_reference(anchor_phrase, today)
        return next_weekday_after(anchor_date, WEEKDAY_INDEX[target_weekday])

    # ----------------------
    # "<modifier> <weekday>" OR "<weekday>"
    # ----------------------
    if len(tokens) == 1 and tokens[0] in WEEKDAY_INDEX:
        return resolve_simple_weekday(tokens[0], today, None)

    if len(tokens) == 2:
        modifier, weekday = tokens
        if modifier in {"this", "next", "last"} and weekday in WEEKDAY_INDEX:
            return resolve_simple_weekday(weekday, today, modifier)

    # ----------------------
    # Unsupported reference
    # ----------------------
    raise ValueError(f"Unrecognized date reference: '{ref}'")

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
        reference = tool_input["reference"]
        current_date_str = tool_input["currentDate"]

        today = date.fromisoformat(current_date_str)
        resolved = resolve_reference(reference, today)

        return ToolResultContentBlock(
            toolResult=ToolResult(
                toolUseId=tool_use_id,
                content=[
                    JsonContent(
                        datajson={
                            "reference": reference,
                            "resolvedDate": resolved.isoformat(),
                            "weekday": resolved.strftime("%A"),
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
                        datajson={"error": str(e)}
                    )
                ],
            )
        )
