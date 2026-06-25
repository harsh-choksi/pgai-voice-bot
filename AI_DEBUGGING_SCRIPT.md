# AI Debugging Screen Recording Script

Use one real issue from development and show how AI helped debug it.

## Prompt 1

My Twilio Media Stream connects, but OpenAI does not respond. Here is my FastAPI WebSocket code and the OpenAI Realtime session update. Find the likely issue.

## Prompt 2

The OpenAI Realtime session expects a specific input audio format, and Twilio sends 8 kHz PCMU. Check whether I can pass Twilio media payloads directly as `audio/pcmu`, or whether I need to convert them.

## Prompt 3

Now the bot responds, but Twilio audio sounds distorted. Check whether the OpenAI output format matches what Twilio expects for bidirectional Media Streams.

## Prompt 4

Review this final WebSocket bridge for race conditions, missing `streamSid` handling, interrupted playback, and transcript logging issues.

Then show the code change, rerun the server, and explain what improved in the next call.

