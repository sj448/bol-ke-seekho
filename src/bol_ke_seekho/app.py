"""HTTP routes. Run from the project folder:

    uv run uvicorn bol_ke_seekho.app:app --reload
"""

from pathlib import Path

from sarvamai import SarvamAI
from sarvamai.errors import BadRequestError
from fastapi import FastAPI, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from .prompts import scenario_messages, help_messages, parse_json, character_messages, report_messages
from .schemas import Scenario, Line, Reply, Report
from .session import Session, Turn, first_turn
from .config import Settings
from .sarvam import chat, speak, transcribe


app = FastAPI(title="Bol Ke Seekho")
settings = Settings()
client = SarvamAI(api_subscription_key=settings.sarvam_api_key)

MAX_AUDIO_BYTES = 2_000_000  # a 28 second recording is well under this


class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)


class HelpIn(TextIn):
    scenario: Scenario


@app.post("/api/sessions")
def start_session(body: TextIn):
    message = scenario_messages(body.text)
    response = chat(client, message)
    scenario = parse_json(response, Scenario)
    return {"scenario": scenario, "history": [first_turn(scenario)]}


@app.post("/api/turns")
def take_turn(audio: UploadFile, state: str = Form(max_length=40_000)):
    # A file upload can't carry JSON as well, so the session arrives as a text field
    try:
        session = Session.model_validate_json(state)
    except ValidationError:
        raise HTTPException(status_code=422, detail="This conversation can't continue. Start a new scene")
    data = audio.file.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="That recording is too long")
    try:
        text = transcribe(client, data, (audio.content_type or "audio/webm").split(";")[0])
    except BadRequestError:
        raise HTTPException(status_code=400, detail="The recording couldn't be read")

    history = session.messages() + [{"role": "user", "content": text}]
    response = chat(client, character_messages(session.scenario, history))
    reply = parse_json(response, Reply)
    history.append({"role": "assistant", "content": reply.model_dump_json()})
    return {"heard": text, "reply": reply, "history": history}


@app.post("/api/help")
def get_help(body: HelpIn):
    response = chat(client, help_messages(body.scenario, body.text))
    return parse_json(response, Line)


@app.get("/api/audio")
def get_audio(text: str = Query(min_length=1, max_length=1000)):
    return StreamingResponse(speak(client, text), media_type="audio/mpeg")


@app.post("/api/report")
def end_session(session: Session):
    message = report_messages(session.scenario, session.messages())
    response = chat(client, message, "sarvam-105b", Report)
    report = parse_json(response, Report)
    report.goal_met = session.goal_met()  # match what the chat screen showed
    return report

# Keep last, so it doesn't swallow the /api routes
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True), name="web")
