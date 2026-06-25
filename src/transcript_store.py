from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ARTIFACTS_DIR = Path("artifacts/calls")


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class TranscriptStore:
    def __init__(self, scenario_id: str, scenario: dict[str, Any]):
        self.scenario_id = scenario_id
        self.scenario = scenario
        self.call_dir = ARTIFACTS_DIR / scenario_id
        self.call_dir.mkdir(parents=True, exist_ok=True)
        self.transcript_path = self.call_dir / "transcript.txt"
        self.events_path = self.call_dir / "events.jsonl"
        self.metadata_path = self.call_dir / "metadata.json"

    def append_event(self, source: str, event: dict[str, Any]) -> None:
        payload = {"at": utc_now_iso(), "source": source, "event": event}
        with self.events_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def append_transcript(self, role: str, text: str, timestamp_ms: str | None = None) -> None:
        cleaned = " ".join(text.split())
        if not cleaned:
            return
        prefix = role
        if timestamp_ms:
            prefix = f"{role} [{timestamp_ms}ms]"
        with self.transcript_path.open("a", encoding="utf-8") as f:
            f.write(f"{prefix}: {cleaned}\n")

    def update_metadata(self, **updates: Any) -> None:
        metadata: dict[str, Any] = {}
        if self.metadata_path.exists():
            metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        metadata.update(updates)
        metadata.setdefault("scenario", self.scenario)
        metadata.setdefault("scenario_id", self.scenario_id)
        self.metadata_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

