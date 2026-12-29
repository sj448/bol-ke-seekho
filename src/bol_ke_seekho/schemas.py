"""Data shapes shared by the backend and the browser. Change them as you learn."""

from pydantic import BaseModel


class Line(BaseModel):
    kannada: str
    romanized: str
    english: str


class Scenario(BaseModel):
    title: str          # "Bargaining with an auto driver"
    character: str      # who the agent plays, and their mood
    goal: str           # what the learner has to achieve
    opening: Line       # the character speaks first


class Reply(Line):
    goal_met: bool = False
    ended: bool = False  # the character walked away or the scene is over


class Mistake(BaseModel):
    said: str
    better: Line
    why: str


class Report(BaseModel):
    goal_met: bool
    mistakes: list[Mistake]
