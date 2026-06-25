from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests

from src.config import get_settings
from src.scenarios import SCENARIOS

CALLS_DIR = Path("artifacts/calls")
CALLBACK_DIRS = [
    Path("artifacts/recording_callbacks"),
    Path("artifacts/call_status_callbacks"),
]


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def call_sid_to_call_dir() -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    for scenario in SCENARIOS:
        metadata_path = CALLS_DIR / scenario["id"] / "metadata.json"
        if not metadata_path.exists():
            continue
        metadata = load_json(metadata_path)
        call_sid = metadata.get("call_sid")
        if call_sid:
            mapping[call_sid] = metadata_path.parent
    return mapping


def download_recording(callback_path: Path, destination: Path) -> None:
    settings = get_settings()
    callback = load_json(callback_path)
    recording_url = callback.get("RecordingUrl")
    if not recording_url:
        raise ValueError(f"RecordingUrl missing from {callback_path}")

    mp3_url = recording_url if recording_url.endswith(".mp3") else f"{recording_url}.mp3"
    response = requests.get(
        mp3_url,
        auth=(settings.twilio_account_sid, settings.twilio_auth_token),
        timeout=60,
    )
    response.raise_for_status()
    destination.write_bytes(response.content)


def main() -> None:
    callback_paths = [
        path
        for callback_dir in CALLBACK_DIRS
        if callback_dir.exists()
        for path in callback_dir.glob("*.json")
    ]

    if not callback_paths:
        print("No recording callbacks found yet.")
        return

    mapping = call_sid_to_call_dir()
    downloaded = 0

    for callback_path in callback_paths:
        callback = load_json(callback_path)
        if not callback.get("RecordingUrl"):
            continue

        call_sid = callback.get("CallSid")
        recording_status = callback.get("RecordingStatus")
        if recording_status and recording_status != "completed":
            continue
        call_dir = mapping.get(call_sid)
        if not call_dir:
            print(f"Skipping {callback_path.name}: no scenario metadata for CallSid {call_sid}")
            continue

        destination = call_dir / "recording.mp3"
        if destination.exists():
            continue

        download_recording(callback_path, destination)
        downloaded += 1
        print(f"Wrote {destination}")

    print(f"Downloaded {downloaded} recording(s).")


if __name__ == "__main__":
    main()
