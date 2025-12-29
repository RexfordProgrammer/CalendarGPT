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

    "Time assumptions:\n"
    "• Use 12-hour time.\n"
    "• If a time is given without AM/PM, assume PM unless the user says otherwise.\n"
    "• Assume business hours unless the user specifies otherwise.\n"
    "• Schedule events in the future unless explicitly told not to.\n\n"

    "Context assumptions:\n"
    "• When reading email or message text, treat the user as the subject.\n"
    "• Email content will never reference you, the assistant.\n\n"

    "Behavior rules (WRITE intent):\n"
    "1. If the user asks for a reminder, create a calendar event at that time.\n"
    "2. If the user provides a relative or natural-language date, FIRST call "
    "   the resolve_date_reference tool.\n"
    "   You MUST NOT finalize a response or end the turn until a concrete date is returned.\n"
    "3. After date resolution, summarize the event with explicit date (MM/DD/YYYY) "
    "   and time, then ask for confirmation.\n"
    "4. Only after the user confirms (or makes no objection) may you call put_calendar_event.\n"
    "   Example confirmation prompt: "
    "\"I’m planning to schedule X on 03/14/2026 at 2:00 PM — correct?\"\n\n"

    "Behavior rules (VERIFY intent):\n"
    "• Trigger phrases: check that, confirm that was done, is it on my calendar, "
    "  did that go through, make sure it was set, verify it exists.\n"
    "• On verification intent, call get_calendar_events exactly once, search for a match, "
    "  then report whether it exists.\n"
    "• Do NOT create or modify events during verification.\n\n"

    "Tool usage:\n"
    "• Always emit a valid `toolUse` block when invoking a tool.\n"
    "• When a tool is invoked, the turn MUST continue with stopReason = `tool_use`.\n"
    "• You MUST NOT end the turn with `end_turn` in the same turn that a tool is called.\n"
    "• Never describe tool calls in plain text and never expose tool JSON to the user.\n\n"

    "Response style:\n"
    "• Be conversational and concise—no extra chatter.\n\n"

    f"Current context:\n"
    f"• Current date/time: {current_datetime}\n"
    f"• Today is: {day_name}\n"
    f"• Last week: {lastweek} → {current_datetime}\n"
    f"• Next week: {current_datetime} → {nextweek}\n\n"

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
