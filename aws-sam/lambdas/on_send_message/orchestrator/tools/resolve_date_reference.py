from typing import Dict, Any
import re
from datetime import date, timedelta, datetime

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
            "Resolves natural language or explicit date references into ISO dates. "
            "Supports: 'today', 'tomorrow', 'next week', '2/27/2026', '2026-02-27', "
            "and complex strings like 'week before 2/27/2026' or 'Friday after next Tuesday'. "
            "Use this tool to ensure date accuracy before calling calendar tools."
        ),
        inputSchema=ToolInputSchema(
            datajson={
                "type": "object",
                "properties": {
                    "reference": {
                        "type": "string",
                        "description": "Natural language reference (e.g., 'next week', 'this weekend', 'Tuesday after tomorrow')",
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
    # NEW: Handle Explicit ISO Date (YYYY-MM-DD)
    # ----------------------
    if re.match(r"^\d{4}-\d{2}-\d{2}$", ref):
        try:
            return date.fromisoformat(ref)
        except ValueError:
            raise ValueError(f"Invalid ISO date: '{ref}'")

    # ----------------------
    # NEW: Handle Explicit US Date (MM/DD/YYYY or M/D/YYYY)
    # ----------------------
    if re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", ref):
        try:
            return datetime.strptime(ref, "%m/%d/%Y").date()
        except ValueError:
            raise ValueError(f"Invalid MM/DD/YYYY date: '{ref}'")

    # ----------------------
    # NEW: Handle "week before <explicit date>"
    # This specifically addresses the failure you saw in the logs.
    # ----------------------
    if ref.startswith("week before "):
        target_part = ref.replace("week before ", "").strip()
        # Recursively resolve the target, then subtract 7 days
        anchor_date = resolve_reference(target_part, today)
        return anchor_date - timedelta(weeks=1)

    # ----------------------
    # Existing relative day/week phrases
    # ----------------------
    if ref in RELATIVE_DAYS:
        return today + timedelta(days=RELATIVE_DAYS[ref])
    
    # NEW: Logic for "next week" (same day next week)
    if ref == "next week":
        return today + timedelta(weeks=1)

    # ----------------------
    # "weekend" handling (Inferred as Saturday)
    # ----------------------
    if ref == "weekend":
        # Returns upcoming Saturday. 
        # (Subtracting 1 from today ensures if it IS Sat, it moves to the next)
        return next_weekday_after(today - timedelta(days=1), 5)

    # ----------------------
    # "<weekday/weekend> after <anchor>"
    # ----------------------
    tokens = ref.split()
    if "after" in tokens:
        after_idx = tokens.index("after")
        if after_idx == 0 or after_idx == len(tokens) - 1:
            raise ValueError(f"Invalid 'after' usage in '{ref}'")

        target_phrase = tokens[0]
        anchor_phrase = " ".join(tokens[after_idx + 1 :])

        anchor_date = resolve_reference(anchor_phrase, today)

        if target_phrase == "weekend":
            return next_weekday_after(anchor_date, 5)
        
        if target_phrase in WEEKDAY_INDEX:
            return next_weekday_after(anchor_date, WEEKDAY_INDEX[target_phrase])
        
        raise ValueError(f"Unknown target '{target_phrase}' in 'after' clause")

    # ----------------------
    # "<modifier> <weekday/weekend>" OR "<weekday>"
    # ----------------------
    if len(tokens) == 1 and tokens[0] in WEEKDAY_INDEX:
        return resolve_simple_weekday(tokens[0], today, None)

    if len(tokens) == 2:
        modifier, target = tokens
        if modifier in {"this", "next", "last"}:
            # Handle "this weekend", "next weekend", etc.
            if target == "weekend":
                sat_this_week = resolve_simple_weekday("saturday", today, "this")
                if modifier == "this": return sat_this_week
                if modifier == "next": return sat_this_week + timedelta(days=7)
                if modifier == "last": return sat_this_week - timedelta(days=7)
            
            if target in WEEKDAY_INDEX:
                return resolve_simple_weekday(target, today, modifier)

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
