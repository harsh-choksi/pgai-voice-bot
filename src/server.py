from __future__ import annotations

import asyncio
import html
import json
from pathlib import Path
from typing import Any

import websockets
from fastapi import FastAPI, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response
from websockets.exceptions import ConnectionClosed

from src.config import ASSESSMENT_NUMBER, ConfigError, get_settings
from src.prompts import build_patient_prompt
from src.scenarios import SCENARIO_BY_ID
from src.transcript_store import TranscriptStore, utc_now_iso

app = FastAPI(title="Pretty Good AI Voice Bot")


def xml_response(body: str) -> Response:
    return Response(content=body, media_type="application/xml")


def build_session_update(scenario: dict[str, Any], settings) -> dict[str, Any]:
    return {
        "type": "session.update",
        "session": {
            "type": "realtime",
            "model": settings.openai_realtime_model,
            "output_modalities": ["audio"],
            "instructions": build_patient_prompt(scenario),
            "audio": {
                "input": {
                    "format": {"type": "audio/pcmu"},
                    "turn_detection": {
                        "type": "semantic_vad",
                        "eagerness": "medium",
                        "create_response": True,
                        "interrupt_response": True,
                    },
                    "transcription": {
                        "model": settings.transcription_model,
                        "language": "en",
                    },
                },
                "output": {
                    "format": {"type": "audio/pcmu"},
                    "voice": settings.openai_voice,
                },
            },
        },
    }


async def send_json(ws, payload: dict[str, Any]) -> None:
    await ws.send(json.dumps(payload))


def describe_connection_closed(exc: ConnectionClosed) -> str:
    return f"code={exc.code} reason={exc.reason or 'none'}"


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"ok": True, "assessment_number": ASSESSMENT_NUMBER}


@app.api_route("/twiml", methods=["GET", "POST"])
async def twiml(
    scenario_id: str = Query(default="call-01"),
) -> Response:
    if scenario_id not in SCENARIO_BY_ID:
        return xml_response("<Response><Say>Invalid scenario.</Say><Hangup /></Response>")

    try:
        settings = get_settings()
    except ConfigError as exc:
        message = html.escape(str(exc))
        return xml_response(f"<Response><Say>{message}</Say><Hangup /></Response>")

    stream_url = html.escape(f"{settings.public_ws_url}/media-stream/{scenario_id}", quote=True)
    escaped_scenario = html.escape(scenario_id, quote=True)
    status_callback = html.escape(f"{settings.public_base_url}/stream-status", quote=True)

    body = f"""
<Response>
  <Connect>
    <Stream url="{stream_url}" statusCallback="{status_callback}" statusCallbackMethod="POST">
      <Parameter name="scenario_id" value="{escaped_scenario}" />
    </Stream>
  </Connect>
</Response>
""".strip()

    return xml_response(body)


@app.post("/recording-status")
async def recording_status(request: Request) -> dict[str, bool]:
    form = await request.form()
    data = dict(form)
    out = Path("artifacts/recording_callbacks")
    out.mkdir(parents=True, exist_ok=True)

    call_sid = data.get("CallSid", "unknown-call")
    recording_sid = data.get("RecordingSid", "unknown-recording")
    path = out / f"{call_sid}-{recording_sid}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True}


@app.post("/call-status")
async def call_status(request: Request) -> dict[str, bool]:
    form = await request.form()
    data = dict(form)
    out = Path("artifacts/call_status_callbacks")
    out.mkdir(parents=True, exist_ok=True)
    call_sid = data.get("CallSid", "unknown-call")
    timestamp = data.get("Timestamp", utc_now_iso()).replace(":", "-")
    path = out / f"{call_sid}-{timestamp}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True}


@app.post("/stream-status")
async def stream_status(request: Request) -> dict[str, bool]:
    form = await request.form()
    data = dict(form)
    out = Path("artifacts/stream_status_callbacks")
    out.mkdir(parents=True, exist_ok=True)
    stream_sid = data.get("StreamSid", "unknown-stream")
    event = data.get("StreamEvent", "unknown-event")
    path = out / f"{stream_sid}-{event}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True}


@app.websocket("/media-stream/{scenario_id}")
async def media_stream(twilio_ws: WebSocket, scenario_id: str) -> None:
    if scenario_id not in SCENARIO_BY_ID:
        await twilio_ws.close(code=1008)
        return

    await twilio_ws.accept()

    scenario = SCENARIO_BY_ID[scenario_id]
    store = TranscriptStore(scenario_id, scenario)
    store.update_metadata(started_at=utc_now_iso(), scenario=scenario)

    try:
        settings = get_settings()
    except ConfigError as exc:
        store.append_transcript("SYSTEM ERROR", str(exc))
        await twilio_ws.close(code=1011)
        return

    openai_url = f"wss://api.openai.com/v1/realtime?model={settings.openai_realtime_model}"
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "OpenAI-Safety-Identifier": "pgai-challenge-local-test",
    }

    stream_sid: str | None = None
    call_sid: str | None = None
    patient_text_buffer: list[str] = []
    agent_text_buffer: list[str] = []
    mark_counter = 0

    async with websockets.connect(openai_url, extra_headers=headers) as openai_ws:
        await send_json(openai_ws, build_session_update(scenario, settings))

        async def from_twilio_to_openai() -> None:
            nonlocal stream_sid, call_sid

            while True:
                try:
                    raw = await twilio_ws.receive_text()
                except WebSocketDisconnect:
                    if not openai_ws.closed:
                        await openai_ws.close()
                    return

                msg = json.loads(raw)
                store.append_event("twilio", msg)
                event_type = msg.get("event")

                if event_type == "start":
                    stream_sid = msg["start"]["streamSid"]
                    call_sid = msg["start"].get("callSid")
                    store.update_metadata(
                        stream_sid=stream_sid,
                        call_sid=call_sid,
                        twilio_start=msg["start"],
                    )

                elif event_type == "media":
                    payload = msg.get("media", {}).get("payload")
                    if payload:
                        try:
                            await send_json(
                                openai_ws,
                                {"type": "input_audio_buffer.append", "audio": payload},
                            )
                        except ConnectionClosed as exc:
                            detail = describe_connection_closed(exc)
                            store.append_transcript(
                                "SYSTEM ERROR",
                                f"OpenAI Realtime closed while receiving Twilio audio: {detail}",
                            )
                            store.update_metadata(
                                openai_closed_at=utc_now_iso(),
                                openai_close_detail=detail,
                            )
                            return

                elif event_type == "dtmf":
                    digit = msg.get("dtmf", {}).get("digit")
                    if digit:
                        store.append_transcript("DTMF", digit)

                elif event_type == "stop":
                    store.update_metadata(stopped_at=utc_now_iso(), twilio_stop=msg.get("stop", {}))
                    if not openai_ws.closed:
                        await openai_ws.close()
                    return

        async def send_twilio_mark() -> None:
            nonlocal mark_counter
            if not stream_sid:
                return
            mark_counter += 1
            try:
                await twilio_ws.send_text(
                    json.dumps(
                        {
                            "event": "mark",
                            "streamSid": stream_sid,
                            "mark": {"name": f"patient-audio-{mark_counter}"},
                        }
                    )
                )
            except RuntimeError:
                return

        async def clear_twilio_audio() -> None:
            if not stream_sid:
                return
            try:
                await twilio_ws.send_text(json.dumps({"event": "clear", "streamSid": stream_sid}))
            except RuntimeError:
                return

        async def from_openai_to_twilio() -> None:
            try:
                async for raw in openai_ws:
                    event = json.loads(raw)
                    store.append_event("openai", event)
                    event_type = event.get("type")

                    if event_type in {"response.output_audio.delta", "response.audio.delta"}:
                        if stream_sid and event.get("delta"):
                            try:
                                await twilio_ws.send_text(
                                    json.dumps(
                                        {
                                            "event": "media",
                                            "streamSid": stream_sid,
                                            "media": {"payload": event["delta"]},
                                        }
                                    )
                                )
                            except RuntimeError:
                                return
                            await send_twilio_mark()

                    elif event_type == "input_audio_buffer.speech_started":
                        await clear_twilio_audio()

                    elif event_type in {
                        "response.output_audio_transcript.delta",
                        "response.audio_transcript.delta",
                    }:
                        patient_text_buffer.append(event.get("delta", ""))

                    elif event_type in {
                        "response.output_audio_transcript.done",
                        "response.audio_transcript.done",
                    }:
                        text = event.get("transcript") or "".join(patient_text_buffer)
                        patient_text_buffer.clear()
                        store.append_transcript("PATIENT BOT", text)

                    elif event_type == "conversation.item.input_audio_transcription.delta":
                        agent_text_buffer.append(event.get("delta", ""))

                    elif event_type == "conversation.item.input_audio_transcription.completed":
                        text = event.get("transcript") or "".join(agent_text_buffer)
                        agent_text_buffer.clear()
                        timestamp_ms = event.get("audio_end_ms")
                        store.append_transcript(
                            "PG AI AGENT",
                            text,
                            str(timestamp_ms) if timestamp_ms else None,
                        )

                    elif event_type == "error":
                        store.append_transcript("SYSTEM ERROR", json.dumps(event, ensure_ascii=False))
            except ConnectionClosed as exc:
                detail = describe_connection_closed(exc)
                store.append_transcript("SYSTEM ERROR", f"OpenAI Realtime websocket closed: {detail}")
                store.update_metadata(
                    openai_closed_at=utc_now_iso(),
                    openai_close_detail=detail,
                )
                return

        tasks = [
            asyncio.create_task(from_twilio_to_openai()),
            asyncio.create_task(from_openai_to_twilio()),
        ]
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        for task in done:
            task.result()

    store.update_metadata(ended_at=utc_now_iso(), stream_sid=stream_sid, call_sid=call_sid)


@app.exception_handler(ConfigError)
async def config_error_handler(_: Request, exc: ConfigError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"ok": False, "error": str(exc)})
