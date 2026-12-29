"""The only file that talks to Sarvam. Build and test this first (PLAN.md, step 1).

Signatures below match sarvamai 0.1.52.
"""
from collections.abc import Iterator

from sarvamai import SarvamAI

# Chrome records webm, Safari records mp4. The file name has to match.
EXTENSIONS = {"audio/webm": "webm", "audio/mp4": "mp4", "audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/wav": "wav"}


def transcribe(client: SarvamAI, audio: bytes, content_type: str = "audio/webm") -> str:
    """Speech -> Kannada text."""

    response = client.speech_to_text.transcribe(
        file = (f"audio.{EXTENSIONS.get(content_type, 'webm')}", audio, content_type),
        model = "saaras:v4",
        mode = "transcribe",
        language_code = "kn-IN"
    )
    return response.transcript


def chat(client: SarvamAI, messages: list[dict], model: str = "sarvam-105b-conversations", shape=None) -> str:
    """Return the assistant's text. shape is an optional Pydantic class to match."""
    if shape is None:
        response_format = {"type": "json_object"}
    else:
        response_format = {
            "type": "json_schema",
            "json_schema": {"name": shape.__name__, "schema": shape.model_json_schema()},
        }
    res = client.chat.completions(
        messages=messages,
        model=model,
        response_format=response_format,
    )
    return res.choices[0].message.content


def speak(client: SarvamAI, text: str, speaker: str = "shubh") -> Iterator[bytes]:
    """Kannada text -> mp3 audio, yielded in chunks as it is generated."""
    return client.text_to_speech.convert_stream(
        text=text,
        language_code="kn-IN",
        model="bulbul:v3",
        speaker=speaker,
        output_audio_codec="mp3",
    )
