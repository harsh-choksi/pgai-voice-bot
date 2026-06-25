# Pretty Good AI Voice Bot Challenge

This repository contains a Python voice bot for the Pretty Good AI engineering challenge. It places outbound calls to the assessment line, acts as a realistic patient, streams audio through Twilio Media Streams and OpenAI Realtime, and stores transcripts, recordings, metadata, and evaluation output.

The hard safety guard is intentional: the app refuses to call any number except `+18054398008`.

## What It Does

- Places outbound calls with Twilio Programmable Voice.
- Uses Twilio `<Connect><Stream>` for bidirectional WebSocket audio.
- Bridges Twilio `audio/x-mulaw` 8 kHz audio directly to OpenAI Realtime as `audio/pcmu`.
- Streams OpenAI patient audio back into the live phone call.
- Logs transcripts, raw event JSONL, call metadata, Twilio callbacks, and recordings.
- Runs 12 patient scenarios covering scheduling, refills, insurance, office info, symptoms, barge-in, corrections, unclear speech, and proxy scheduling.
- Evaluates transcripts and generates a bug-report draft.

## Setup

Use Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

If your `python` command points to MSYS or Git Bash Python and creates `.venv\bin` instead of `.venv\Scripts`, recreate the venv with regular Windows CPython. In this Codex workspace, this bundled Python works:

```powershell
deactivate
Remove-Item -Recurse -Force .venv
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Fill in `.env`:

```env
OPENAI_API_KEY=
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_FROM_NUMBER=+1YOURTWILIONUMBER
PUBLIC_BASE_URL=https://your-ngrok-url.ngrok-free.app
PUBLIC_WS_URL=wss://your-ngrok-url.ngrok-free.app
TEST_NUMBER=+18054398008
```

Do not commit `.env`.

## Run

Start the FastAPI server:

```bash
uvicorn src.server:app --host 0.0.0.0 --port 8000
```

Expose it publicly:

```bash
ngrok http 8000
```

Update `PUBLIC_BASE_URL` and `PUBLIC_WS_URL` in `.env` with the ngrok host, then run a dry run first:

```bash
python -m src.call_runner --dry-run
```

Run one scenario:

```bash
python -m src.call_runner --scenario call-01
```

Run all scenarios sequentially:

```bash
python -m src.call_runner
```

Download completed Twilio recordings after callbacks arrive:

```bash
python -m src.recordings
```

Evaluate transcripts and draft bug findings:

```bash
python -m src.evaluator
```

## Deliverables

The challenge asks for a public GitHub repository with:

- Python source code.
- README and architecture explanation.
- At least 10 complete call transcripts.
- At least 10 matching call recordings in `mp3` or `ogg`.
- A bug report.
- A Loom walkthrough.
- A 5-minute screen recording showing AI-assisted debugging.
- The one Twilio phone number used for all test calls, in E.164 format.

Generated call artifacts are written under `artifacts/calls/call-XX/`.

## Safety

The code validates `TEST_NUMBER` at runtime and refuses any destination other than:

```text
+18054398008
```

The Twilio caller ID should also be a single verified Twilio number used consistently across all calls.
