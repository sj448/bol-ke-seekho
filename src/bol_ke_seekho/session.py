"""A practice session: the scene and what has been said so far.

The server keeps nothing between requests. The browser holds the session and
sends it back each time, so it works on hosts like Vercel, where two requests
may be answered by different machines.
"""

import json
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from .schemas import Scenario, Reply


class Turn(BaseModel):
    # Only these two roles, so a browser can't slip in its own "system" instructions
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class Session(BaseModel):
    scenario: Scenario
    history: list[Turn] = Field(max_length=60)

    @model_validator(mode="after")
    def not_too_big(self):
        """Every request is paid for, so refuse oversized ones."""
        if len(self.model_dump_json()) > 40_000:
            raise ValueError("This conversation is too long. Start a new scene.")
        return self

    def messages(self) -> list[dict]:
        """The history in the shape prompts.py expects."""
        return [turn.model_dump() for turn in self.history]

    def goal_met(self) -> bool:
        """True once any reply in the conversation said the goal was met."""
        for turn in self.history:
            if turn.role != "assistant":
                continue
            try:
                if json.loads(turn.content).get("goal_met") is True:
                    return True
            except (ValueError, AttributeError):
                continue
        return False


def first_turn(scenario: Scenario) -> Turn:
    """The character's opening line, as the start of the history."""
    opening = Reply(**scenario.opening.model_dump())
    return Turn(role="assistant", content=opening.model_dump_json())
