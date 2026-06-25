from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
SCENARIO_PATH = ROOT_DIR / "data" / "scenarios.json"


def load_scenarios() -> list[dict[str, Any]]:
    with SCENARIO_PATH.open("r", encoding="utf-8") as f:
        scenarios = json.load(f)

    seen: set[str] = set()
    for scenario in scenarios:
        scenario_id = scenario["id"]
        if scenario_id in seen:
            raise ValueError(f"Duplicate scenario id: {scenario_id}")
        seen.add(scenario_id)

    return scenarios


SCENARIOS = load_scenarios()
SCENARIO_BY_ID = {scenario["id"]: scenario for scenario in SCENARIOS}


def get_scenario(scenario_id: str) -> dict[str, Any]:
    try:
        return SCENARIO_BY_ID[scenario_id]
    except KeyError as exc:
        raise ValueError(f"Unknown scenario id: {scenario_id}") from exc

