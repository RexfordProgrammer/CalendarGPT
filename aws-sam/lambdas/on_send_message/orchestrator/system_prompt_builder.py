"""Builds system Prompt"""
import os
from typing import List 
from datetime import datetime
from .pydantic_types.pydantic_models import FullToolSpec, SystemPrompt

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

    # allowed_block = "\n".join(lines) or "- (no tools available)"

    # 2. Load appendix (unchanged)
    appendix_text = ""
    appendix_path = os.path.join(os.path.dirname(__file__), "prompt_append.txt")
    if os.path.exists(appendix_path):
        with open(appendix_path, "r", encoding="utf-8") as f:
            appendix_text = f.read().strip()
    current_datetime = datetime.now()
    day_name = current_datetime.strftime("%A")

    base_prompt = ( #TODO implement an account specific user name
        f"Current context:\n"
        f"• Current date/time: {current_datetime}\n"
        f"• Today is: {day_name}\n\n"
        f"• You are the dedicated scheduling assistant for {user_name}. "
         "• Time assumptions:\n"
         "• Use 12-hour time. Assume PM unless stated otherwise.\n"
         "• Assume business hours and schedule in the future.\n\n"
        # "Available tools:\n"
        # "-All tools"
        # f"{allowed_block}"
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
    # print (base_prompt)
    return SystemPrompt(text=str(base_prompt))

