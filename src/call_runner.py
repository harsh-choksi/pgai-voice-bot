from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path
from urllib.parse import urlencode

from src.config import ASSESSMENT_NUMBER, get_settings
from src.scenarios import SCENARIOS, SCENARIO_BY_ID
from src.transcript_store import TranscriptStore, utc_now_iso

CALLS_DIR = Path("artifacts/calls")


def select_scenarios(ids: list[str], limit: int | None) -> list[dict]:
    if ids:
        unknown = [scenario_id for scenario_id in ids if scenario_id not in SCENARIO_BY_ID]
        if unknown:
            raise SystemExit(f"Unknown scenario id(s): {', '.join(unknown)}")
        selected = [SCENARIO_BY_ID[scenario_id] for scenario_id in ids]
    else:
        selected = list(SCENARIOS)

    if limit is not None:
        selected = selected[:limit]

    return selected


def build_twiml_url(public_base_url: str, scenario_id: str) -> str:
    return f"{public_base_url}/twiml?{urlencode({'scenario_id': scenario_id})}"


def archive_existing_call_dir(scenario_id: str) -> None:
    call_dir = CALLS_DIR / scenario_id
    if not call_dir.exists() or not any(call_dir.iterdir()):
        return

    timestamp = utc_now_iso().replace(":", "").replace("-", "").split(".")[0]
    archive_root = CALLS_DIR / "_archive"
    archive_root.mkdir(parents=True, exist_ok=True)

    archive_dir = archive_root / f"{scenario_id}-{timestamp}"
    suffix = 1
    while archive_dir.exists():
        suffix += 1
        archive_dir = archive_root / f"{scenario_id}-{timestamp}-{suffix}"

    shutil.move(str(call_dir), str(archive_dir))
    print(f"Archived existing {scenario_id} artifacts to {archive_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Pretty Good AI challenge calls.")
    parser.add_argument("--scenario", action="append", default=[], help="Scenario id to run. Repeatable.")
    parser.add_argument("--limit", type=int, default=None, help="Run only the first N selected scenarios.")
    parser.add_argument("--pause-seconds", type=int, default=None, help="Seconds to wait between calls.")
    parser.add_argument("--dry-run", action="store_true", help="Print calls without placing them.")
    args = parser.parse_args()

    settings = get_settings()
    if settings.test_number != ASSESSMENT_NUMBER:
        raise SystemExit(f"Refusing to call anything except {ASSESSMENT_NUMBER}")

    scenarios = select_scenarios(args.scenario, args.limit)
    pause_seconds = args.pause_seconds if args.pause_seconds is not None else settings.call_pause_seconds

    if args.dry_run:
        for scenario in scenarios:
            print(f"DRY RUN {scenario['id']} | {scenario['title']} | {build_twiml_url(settings.public_base_url, scenario['id'])}")
        return

    from twilio.rest import Client

    client = Client(settings.twilio_account_sid, settings.twilio_auth_token)

    for index, scenario in enumerate(scenarios):
        twiml_url = build_twiml_url(settings.public_base_url, scenario["id"])
        archive_existing_call_dir(scenario["id"])

        call = client.calls.create(
            to=settings.test_number,
            from_=settings.twilio_from_number,
            url=twiml_url,
            record=True,
            recording_channels="dual",
            recording_status_callback=f"{settings.public_base_url}/recording-status",
            recording_status_callback_event=["completed"],
            status_callback=f"{settings.public_base_url}/call-status",
            status_callback_event=["initiated", "ringing", "answered", "completed"],
        )

        store = TranscriptStore(scenario["id"], scenario)
        store.update_metadata(
            call_sid=call.sid,
            twiml_url=twiml_url,
            twilio_from_number=settings.twilio_from_number,
            test_number=settings.test_number,
            call_started_at=utc_now_iso(),
        )
        print(f"Started {scenario['id']} | {scenario['title']} | SID: {call.sid}")

        if index < len(scenarios) - 1:
            time.sleep(pause_seconds)


if __name__ == "__main__":
    main()
