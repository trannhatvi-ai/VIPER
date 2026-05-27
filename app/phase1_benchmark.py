from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from app.audio_metrics import analyze_wav
from app.text_metrics import char_error_rate, safety_slot_score, word_error_rate


MANIFEST_COLUMNS = [
    "id",
    "input_audio",
    "reference_text",
    "transcript_text",
    "translation_text",
    "output_audio",
    "expected_slots_json",
]


def ensure_manifest(path: str | Path) -> Path:
    manifest_path = Path(path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    if not manifest_path.exists():
        with manifest_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS)
            writer.writeheader()
    return manifest_path


def run_phase1_benchmark(
    manifest_path: str | Path = "benchmark/phase1_manifest.csv",
    output_dir: str | Path = "benchmark/outputs",
) -> dict:
    manifest = ensure_manifest(manifest_path)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    cases = _read_manifest(manifest)
    results = [_evaluate_case(case) for case in cases]
    summary = _summarize(results)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": summary["status"],
        "manifest": str(manifest),
        "summary": summary,
        "results": results,
    }

    (output / "phase1_real_results.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output / "phase1_real_summary.md").write_text(_render_markdown(payload), encoding="utf-8")
    return payload


def _read_manifest(path: Path) -> list[dict]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return [row for row in csv.DictReader(handle) if any(value.strip() for value in row.values() if value)]


def _evaluate_case(case: dict) -> dict:
    input_audio = analyze_wav(case.get("input_audio", ""))
    output_audio_path = case.get("output_audio", "").strip()
    output_audio = analyze_wav(output_audio_path) if output_audio_path else None

    reference = case.get("reference_text", "").strip()
    transcript = case.get("transcript_text", "").strip()
    translation = case.get("translation_text", "").strip()
    expected_slots = _parse_slots(case.get("expected_slots_json", ""))

    metrics = {
        "input_audio": input_audio.to_dict(),
        "output_audio": output_audio.to_dict() if output_audio else None,
        "wer": word_error_rate(reference, transcript) if reference and transcript else None,
        "cer": char_error_rate(reference, transcript) if reference and transcript else None,
        "safety_score": safety_slot_score(translation, expected_slots) if translation and expected_slots else None,
    }

    blockers = []
    if not input_audio.exists or input_audio.error:
        blockers.append("missing_or_invalid_input_audio")
    if not transcript:
        blockers.append("missing_real_transcript")
    if not translation:
        blockers.append("missing_real_translation")
    if not output_audio:
        blockers.append("missing_real_tts_audio")
    elif not output_audio.exists or output_audio.error:
        blockers.append("missing_or_invalid_output_audio")
    elif output_audio.rms_dbfs is not None and output_audio.rms_dbfs <= -45:
        blockers.append("output_audio_too_silent")

    return {
        "id": case.get("id", ""),
        "status": "PASS" if not blockers else "BLOCKED",
        "blockers": blockers,
        "metrics": metrics,
    }


def _summarize(results: list[dict]) -> dict:
    if not results:
        return {
            "status": "BLOCKED",
            "case_count": 0,
            "passed_cases": 0,
            "blocked_cases": 0,
            "avg_input_duration_ms": None,
            "avg_wer": None,
            "avg_cer": None,
            "reason": "manifest_has_no_real_cases",
        }
    passed = [result for result in results if result["status"] == "PASS"]
    return {
        "status": "PASS" if len(passed) == len(results) else "BLOCKED",
        "case_count": len(results),
        "passed_cases": len(passed),
        "blocked_cases": len(results) - len(passed),
        "avg_input_duration_ms": _average_metric(results, ["metrics", "input_audio", "duration_ms"]),
        "avg_wer": _average_metric(results, ["metrics", "wer"]),
        "avg_cer": _average_metric(results, ["metrics", "cer"]),
    }


def _average_metric(results: list[dict], path: list[str]) -> float | None:
    values = []
    for result in results:
        value = result
        for key in path:
            value = value.get(key) if isinstance(value, dict) else None
        if isinstance(value, (int, float)):
            values.append(value)
    if not values:
        return None
    return round(sum(values) / len(values), 4)


def _parse_slots(value: str) -> dict[str, list[str]]:
    if not value.strip():
        return {}
    parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError("expected_slots_json must be a JSON object")
    return parsed


def _render_markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# Phase 1 Real Benchmark Summary",
        "",
        f"Generated at: {payload['generated_at']}",
        f"Status: **{payload['status']}**",
        f"Manifest: `{payload['manifest']}`",
        "",
        "## Summary",
        "",
        f"- Case count: {summary['case_count']}",
        f"- Passed cases: {summary['passed_cases']}",
        f"- Blocked cases: {summary['blocked_cases']}",
        f"- Average input duration: {summary['avg_input_duration_ms']} ms",
        f"- Average WER: {summary['avg_wer']}",
        f"- Average CER: {summary['avg_cer']}",
        "",
        "## Cases",
        "",
        "| ID | Status | Blockers | Input duration | WER | CER |",
        "|---|---|---|---:|---:|---:|",
    ]
    for result in payload["results"]:
        metrics = result["metrics"]
        blockers = ", ".join(result["blockers"])
        lines.append(
            "| {id} | {status} | {blockers} | {duration} | {wer} | {cer} |".format(
                id=result["id"],
                status=result["status"],
                blockers=blockers,
                duration=metrics["input_audio"]["duration_ms"],
                wer=metrics["wer"],
                cer=metrics["cer"],
            )
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run real Phase 1 benchmark")
    parser.add_argument("--manifest", default="benchmark/phase1_manifest.csv")
    parser.add_argument("--output-dir", default="benchmark/outputs")
    args = parser.parse_args()
    payload = run_phase1_benchmark(args.manifest, args.output_dir)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
