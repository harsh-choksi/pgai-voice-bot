# Loom Walkthrough Script

## 0:00 to 0:30, Intro

Hi, I am Harsh. For this challenge, I built a Python voice bot that calls the Pretty Good AI test line and behaves like a realistic patient. The goal was not just to run prompts, but to create natural phone conversations that expose issues in scheduling, refills, insurance, office information, and edge cases.

## 0:30 to 1:30, Architecture

The system has three main pieces. Twilio places the outbound call to the assessment number. Twilio then opens a bidirectional Media Stream to my FastAPI server. My server bridges the phone audio to OpenAI Realtime, which acts as the patient.

The Pretty Good AI agent speaks through the phone call. My server forwards that audio into OpenAI. OpenAI responds as the patient, and the generated audio is streamed back through Twilio into the call. This gives the bot a live conversation instead of a slow turn-based transcript loop.

## 1:30 to 2:20, Scenario Design

I created scenarios for basic scheduling, weekend scheduling, rescheduling, cancellation, medication refill, insurance, office hours, dizziness, interruption handling, correction handling, unclear speech, and scheduling for someone else. Each scenario has a goal, fake patient details, a speaking style, and a specific edge case.

I kept the scenarios realistic because the evaluation prioritizes coherent voice conversation. The patient bot answers naturally, gives short responses, lets the office agent lead, and still steers the call toward the test outcome.

## 2:20 to 3:10, Code Walkthrough

The main server is in `src/server.py`. The `/twiml` endpoint returns TwiML that connects the call to the WebSocket stream. The `/media-stream/{scenario_id}` endpoint handles the realtime audio bridge.

`src/scenarios.py` loads the test cases. `src/prompts.py` turns each scenario into patient instructions. `src/call_runner.py` starts outbound calls and refuses to call any number except the required assessment line.

## 3:10 to 4:10, Results and Bugs

After running the calls, I saved transcripts, recordings, event logs, and metadata under `artifacts/calls`. I reviewed transcripts and recordings for useful bugs rather than minor wording issues.

The main categories I looked for were unsafe medical handling, invalid appointment confirmations, failed corrections, hallucinated policies or insurance answers, and poor barge-in behavior.

## 4:10 to 5:00, Iteration

The biggest thing I iterated on was voice quality. Early versions were too scripted or spoke too long. I changed the patient prompt to keep responses short, answer only what was asked, and move the call toward a clean outcome. I also made scenarios data-driven so each call tests something different.

Overall, this project shows a working realtime caller, structured scenario testing, transcripts and recordings, and a bug report focused on real patient experience.

