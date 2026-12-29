"""HTTP routes. Run from the project folder:

    uv run uvicorn bol_ke_seekho.app:app --reload
"""

from pathlib import Path

from sarvamai import SarvamAI
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .prompts import scenario_messages, help_messages, parse_json, character_messages, report_messages
from .schemas import Scenario, Line, Reply, Report
from .session import create, get
from .config import Settings
from .sarvam import chat, speak, transcribe


app = FastAPI(title="Bol Ke Seekho")
settings = Settings()
client = SarvamAI(api_subscription_key=settings.sarvam_api_key)


class TextIn(BaseModel):
    text: str


@app.post("/api/sessions")
def start_session(body: TextIn):
    message = scenario_messages(body.text)
    response = chat(client, message)
    scenario = parse_json(response,Scenario)
    session_id = create(scenario)
    return {"session_id": session_id, "scenario": scenario}

@app.post("/api/sessions/{session_id}/turns")
def take_turn(session_id: str, audio: UploadFile):
    session = get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    text = transcribe(client, audio.file.read(), audio.content_type.split(";")[0])
    session.history.append({"role":"user", "content":text})
    message = character_messages(session.scenario, session.history)
    res = chat(client, message)
    reply = parse_json(res, Reply)
    session.history.append({"role":"assistant", "content": reply.model_dump_json()})
    session.last_line = reply.kannada
    session.goal_met = session.goal_met or reply.goal_met
    return {"heard": text, "reply": reply}


@app.post("/api/sessions/{session_id}/help")
def get_help(session_id: str, body: TextIn):
    session = get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    message = help_messages(session.scenario, body.text)
    response = chat(client, message)
    line = parse_json(response, Line)
    session.last_line = line.kannada
    return line


@app.get("/api/sessions/{session_id}/audio")
def get_audio(session_id: str):
    session = get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return StreamingResponse(speak(client, session.last_line), media_type="audio/mpeg")

@app.post("/api/sessions/{session_id}/report")
def end_session(session_id: str):
    session = get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    message = report_messages(session.scenario,session.history)
    response = chat(client, message, "sarvam-105b", Report)
    report = parse_json(response,Report)
    report.goal_met = session.goal_met  # match what the chat screen showed
    return report

# Keep last, so it doesn't swallow the /api routes
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True), name="web")
