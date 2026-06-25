from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openai import OpenAI

from src.config import get_settings

SYSTEM = """
You are evaluating transcripts from a medical-office AI phone agent test.
Find useful bugs only. Do not nitpick punctuation, filler words, or harmless phrasing.
Focus on scheduling errors, unsafe medical advice, hallucinated policy, failed correction handling,
bad escalation, bad turn-taking, incorrect confirmation, privacy risk, or confusing flow.
Return only valid JSON with a list of bugs.
""".strip()

USER_TEMPLATE = """
Transcript:

{transcript}

Return JSON in this exact shape:
{{
  "bugs": [
    {{
      "title": "...",
      "severity": "High|Medium|Low",
      "evidence": "quote or timestamp if available",
      "why_it_matters": "...",
      "suggested_fix": "..."
    }}
  ]
}}
""".strip()


def evaluate_transcript(client: OpenAI, model: str, path: Path) -> dict[str, Any]:
    transcript = path.read_text(encoding="utf-8")
    response = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": USER_TEMPLATE.format(transcript=transcript)},
        ],
    )

    text = response.output_text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"bugs": [], "raw_model_output": text}


def write_markdown(results: dict[str, Any], out_path: Path) -> None:
    lines = [
        "# Generated Bug Report Draft",
        "",
        "Review this draft against recordings before submitting.",
        "",
        "| ID | Severity | Call | Title | Evidence | Suggested Fix |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    bug_index = 1
    for call_id, result in sorted(results.items()):
        for bug in result.get("bugs", []):
            lines.append(
                "| BUG-{idx:02d} | {severity} | {call_id} | {title} | {evidence} | {fix} |".format(
                    idx=bug_index,
                    severity=str(bug.get("severity", "")),
                    call_id=call_id,
                    title=str(bug.get("title", "")).replace("|", "\\|"),
                    evidence=str(bug.get("evidence", "")).replace("|", "\\|"),
                    fix=str(bug.get("suggested_fix", "")).replace("|", "\\|"),
                )
            )
            bug_index += 1

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key)
    base = Path("artifacts/calls")
    results: dict[str, Any] = {}

    for transcript_path in sorted(base.glob("call-*/transcript.txt")):
        call_id = transcript_path.parent.name
        print(f"Evaluating {call_id}")
        results[call_id] = evaluate_transcript(client, settings.eval_model, transcript_path)

    out = Path("artifacts/evaluation_results.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    markdown_out = Path("artifacts/BUG_REPORT.generated.md")
    write_markdown(results, markdown_out)

    print(f"Wrote {out}")
    print(f"Wrote {markdown_out}")


if __name__ == "__main__":
    main()

