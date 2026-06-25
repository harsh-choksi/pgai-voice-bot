# Architecture

The bot is a server-side voice bridge between Twilio Programmable Voice and OpenAI Realtime. Twilio places an outbound call to the Pretty Good AI assessment number, fetches TwiML from `/twiml`, and opens a bidirectional WebSocket to `/media-stream/{scenario_id}` using `<Connect><Stream>`. The FastAPI server accepts Twilio's media events, forwards the phone audio into OpenAI Realtime, receives patient speech back from OpenAI, and streams that audio into the same phone call.

OpenAI Realtime acts as the patient, not the medical-office assistant. Each scenario contains a fake patient name, DOB, goal, speaking style, and edge case. The prompt tells the patient bot to keep answers short, let the office agent lead, push toward the scenario goal, and end politely once the task is complete. This keeps the calls closer to normal patient conversations instead of scripted QA interrogations.

The audio path is intentionally direct. Twilio Media Streams send and receive G.711 mu-law audio at 8 kHz. OpenAI Realtime supports `audio/pcmu`, so the bridge passes Twilio media payloads through as base64 PCMU instead of converting to PCM and resampling. That reduces latency, avoids Python `audioop` compatibility issues, and keeps the code easier to reason about.

The server logs both structured events and human-readable transcripts. Raw Twilio and OpenAI events are appended to `events.jsonl`, which is useful for debugging stream IDs, timing, turn-taking, and API errors. Clean transcript lines are written to `transcript.txt` as `PG AI AGENT` and `PATIENT BOT`, based on OpenAI input transcription and output transcript events.

Call metadata is stored per scenario under `artifacts/calls/call-XX/metadata.json`. The runner writes the Twilio call SID and TwiML URL after creating each call; the server later adds stream SID, callback information, start and stop times, and scenario metadata. This makes it possible to map Twilio recording callbacks back to the right scenario folder.

The call runner is deliberately sequential. It waits between calls so conversations do not overlap and so the assessment line is not flooded. The default scenario set has 12 calls, but the CLI can run a single scenario, a limited count, or a dry run. Dry runs print the Twilio URLs and scenario order without placing calls.

The evaluator reads saved transcripts and asks an OpenAI text model to identify useful bugs. The prompt focuses on meaningful failures: unsafe medical handling, incorrect scheduling, failed correction handling, hallucinated office policy, poor turn-taking, and confusing flow. The script writes structured JSON and a Markdown draft so the final bug report can be reviewed and tightened by hand.

This design optimizes for the challenge's top priority: lucid voice conversations. A single realtime bridge avoids the slow loop of speech-to-text, text generation, and text-to-speech. Keeping scenarios data-driven makes it easy to iterate on patient behavior without changing the streaming code.

