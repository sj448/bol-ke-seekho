"""Keeps each practice session in memory. No database needed for the demo."""

from dataclasses import dataclass, field
import uuid

from .schemas import Scenario, Reply


@dataclass
class Session:
    scenario: Scenario
    history: list[dict] = field(default_factory=list)  # {"role": ..., "content": ...}
    last_line: str = ""  # Kannada text the /audio route speaks next
    goal_met: bool = False  # set once a reply says so; the report uses it too


SESSIONS: dict[str, Session] = {}


def create(scenario: Scenario) -> str:
    """Store a new session and return its id."""
    session_id = uuid.uuid4().hex
    history = [{
        "role": "assistant", "content": Reply(**scenario.opening.model_dump()).model_dump_json()
    }]
    session = Session(
        scenario = scenario,
        history = history,
        last_line = scenario.opening.kannada
    )
    SESSIONS[session_id] = session
    return session_id


def get(session_id: str) -> Session | None:
    return SESSIONS.get(session_id)

