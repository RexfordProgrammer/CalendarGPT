
HISTORY_WINDOW_SOFT_CLIP = 10 # The number of recent messages to always keep

from typing import List
from .pydantic_types.pydantic_models import Message


def prune_history(history: List[Message]) -> List[Message]:
    """
    Prunes the conversation history to manage token count and focus on recent turns.
    """
    if not history:
        return []
    while True:
        first_message = history[0]
        if (first_message.role=="assistant"):
            history.pop(0)
        else:
            break
    return history