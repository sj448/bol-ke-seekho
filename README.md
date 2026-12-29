# Bol Ke Seekho

Practise spoken Kannada by role-playing everyday situations. You talk, the other
person talks back.

Built for the Sarvam Year-End Hackathon (December 2026), track "Learn a New Skill".

## Why

English speakers who want to use Kannada often need it in short, real moments:
bargaining with an auto driver, ordering at a cafe, explaining work to the house
help. Bol Ke Seekho lets you rehearse those moments aloud before you are in them.

Speaking practice, not flashcards: you hear a character, answer aloud, and watch
how they react.

## What you can do

1. **Describe a situation** in English, or pick one of the examples.
2. **Get a scene:** a character to talk to, and a goal to reach.
3. **Hold to talk** in Kannada. The character answers aloud, with the Kannada
   script, romanised text and English meaning on screen. An animated face speaks
   the reply and shows when it is listening or thinking. **Hear again** replays
   the last line, and you can hide the English.
4. **Ask for help:** type what you want to say in English, hear it in Kannada,
   then say it yourself.
5. **End the scene** to see whether you reached the goal, with the most useful
   mistakes to fix and better phrases.

## Sarvam products used

Speech to text, chat completions and text to speech, through the `sarvamai`
Python SDK.

| Job | API | Model |
|---|---|---|
| Your speech to text | Speech to text | `saaras:v4` |
| Scene, character and help phrases | Chat completions | `sarvam-105b-conversations` |
| End report | Chat completions, with a JSON schema | `sarvam-105b` |
| The character's voice | Text to speech, streamed | `bulbul:v3` |

```
browser  ->  FastAPI (app.py)  ->  sarvam.py  ->  Sarvam APIs
                  |-- prompts.py   what the models are told
                  |-- session.py   the shape of a session, held by the browser
                  |-- schemas.py   data shapes
```

## Run it

You need Python 3.13, [uv](https://docs.astral.sh/uv/), a
[Sarvam API key](https://dashboard.sarvam.ai), Chrome and a microphone.

Run these from the project folder.

1. Install the dependencies:

   ```bash
   uv sync
   ```

2. Create a file named `.env` containing your key:

   ```
   SARVAM_API_KEY=your-key-here
   ```

3. Start the server:

   ```bash
   uv run uvicorn bol_ke_seekho.app:app --reload
   ```

4. Open http://localhost:8000 in Chrome and allow microphone access.

## Deploy on Vercel

Import the repository at [vercel.com/new](https://vercel.com/new) and add the
environment variable `SARVAM_API_KEY` before deploying. The entry point is set
in `pyproject.toml`.

## Limitations

- Kannada only.
- The Kannada has not yet been reviewed by a Kannada speaker.
- No pronunciation scoring: the report is based on the text of what you said.
- The browser holds the session, so reloading the page ends the scene.
- No login or rate limit: anyone with the link uses the owner's API credit.
- A recording stops by itself after 28 seconds.
- A model reply that cannot be read shows an error. Try again.
