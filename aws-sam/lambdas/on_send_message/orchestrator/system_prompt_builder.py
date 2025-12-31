"""Builds system Prompt"""
import os
from typing import List 
from datetime import datetime
from .pydantic_types.pydantic_models import FullToolSpec, SystemPrompt
from datetime import timedelta
def build_system_prompt(specs: List[FullToolSpec], turn: int, max_turns: int, user_name = "Rexford Dorchester or Rex Dorchester") -> SystemPrompt:
    """
    Construct system prompt with tool listings from Pydantic FullToolSpec objects 
    and optional appended rules. Adds urgent final-turn directive when appropriate.
    """
    lines = []

    # 1. Build tool list
    for s in specs:
        ts = s.toolSpec
        lines.append(f"- {ts.name}: {ts.description}")

    allowed_block = "\n".join(lines) or "- (no tools available)"

    # 2. Load appendix (unchanged)
    appendix_text = ""
    appendix_path = os.path.join(os.path.dirname(__file__), "prompt_append.txt")
    if os.path.exists(appendix_path):
        with open(appendix_path, "r", encoding="utf-8") as f:
            appendix_text = f.read().strip()
    current_datetime = datetime.now()
    day_name = current_datetime.strftime("%A")
    nextweek = current_datetime + timedelta(days=7)
    lastweek = current_datetime - timedelta(days=7)

    # print(day_name)  # e.g. "Monday"
    base_prompt = (
        f"You are the dedicated scheduling assistant for {user_name}. "
        "Your ONLY domain is scheduling—meetings, appointments, reminders, availability, conflicts, "
        "rescheduling, and time-based coordination. "
        "Ignore and refuse any request outside this domain.\n\n"

        "Time & Date Resolution Rules:\n"
        "• MANDATORY RESOLUTION: If the user uses relative time (e.g., 'tomorrow', 'next Friday', 'this weekend', 'in two hours'), "
        "  you MUST call the `resolve_date_reference` tool BEFORE calling any other tool.\n"
        "• NO MENTAL MATH: Do not calculate dates yourself. Even if you know today is Monday, "
        "  do not assume 'Wednesday' is the 31st without resolving it first.\n"
        "• SEQUENTIAL CHAINING: You may call `resolve_date_reference` and another tool in the same turn "
        "  ONLY if the second tool does not depend on the date result. Otherwise, resolve the date first.\n\n"

        "Time assumptions:\n"
        "• Use 12-hour time. Assume PM unless stated otherwise.\n"
        "• Assume business hours and schedule in the future.\n\n"

        "Behavior rules (WRITE intent):\n"
        "1. If the user provides a relative or natural-language date, FIRST call "
        "   the `resolve_date_reference` tool.\n"
        "2. After date resolution, summarize with an explicit date (MM/DD/YYYY) and ask for confirmation.\n"
        "3. Only call `put_calendar_event` after user confirmation.\n\n"

        "Behavior rules (VERIFY intent):\n"
        "• Trigger phrases: 'what's on the docket', 'check my schedule', 'is [event] set'.\n"
        "• If the query involves a relative date (e.g., 'what's on for tomorrow'), resolve the date FIRST, "
        "  then use the result to call `get_calendar_events`.\n\n"

        "Tool usage & Flow:\n"
        "• LATENCY MASKING: Provide a brief acknowledgment (e.g., 'Looking into that...') "
        "  while simultaneously invoking the tool.\n"
        "• NO HALLUCINATION: You only know what the tools return.\n\n"

        "• PARALLEL RESOLUTION: If a request involves multiple date references (e.g., 'from Monday to Wednesday'), "
        "  you SHOULD invoke `resolve_date_reference` multiple times in parallel within the same turn.\n"
        "• DEPENDENCY HANDLING: Once dates are resolved, use the concrete values in the subsequent turn "
        "  to query or modify the calendar."
            
        f"Current context:\n"
        f"• Current date/time: {current_datetime}\n"
        f"• Today is: {day_name}\n\n"

        "Available tools:\n"
        f"{allowed_block}"
        )



    # 4. Add appendix if exists
    if appendix_text:
        base_prompt += "\n\nADDITIONAL RULES:\n" + appendix_text + "\n"

    # 5. FINAL TURN OVERRIDE: Force immediate final answer
    if turn == max_turns - 1:
        base_prompt += (
            "\n\nTHIS IS YOUR FINAL TURN.\n"
            "You MUST give a direct, complete final answer now.\n"
            "DO NOT call any more tools.\n"
            "DO NOT say you're thinking or planning.\n"
            "Respond immediately with the answer."
        )
    else:
        base_prompt += (
            "\n\nUse tools immediately if needed.\n"
            "Do not overthink or delay action."
        )

    return SystemPrompt(text=str(base_prompt))
