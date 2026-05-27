from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from app.asr import FasterWhisperASR, canonical_model_name
from app.audio_metrics import analyze_wav
from app.text_metrics import char_error_rate, word_error_rate


FIELDNAMES = [
    "id",
    "input_audio",
    "reference_text",
    "transcript_text",
    "translation_text",
    "output_audio",
    "expected_slots_json",
]


def run_asr_on_manifest(
    manifest_path: str | Path,
    limit: int | None,
    model_size: str,
    device: str,
    compute_type: str,
    beam_size: int,
    vad_filter: bool,
    condition_on_previous_text: bool,
    output_metrics_path: str | Path,
) -> None:
    manifest = Path(manifest_path)
    rows = _read_rows(manifest)
    selected_indexes = [
        index for index, row in enumerate(rows) if row.get("input_audio", "").strip()
    ]
    if limit is not None:
        selected_indexes = selected_indexes[:limit]

    asr = FasterWhisperASR(
        model_size=model_size,
        device=device,
        compute_type=compute_type,
        beam_size=beam_size,
        vad_filter=vad_filter,
        condition_on_previous_text=condition_on_previous_text,
    )
    metrics = []

    for position, row_index in enumerate(selected_indexes, start=1):
        row = rows[row_index]
        case_id = row["id"]
        audio_path = row["input_audio"]
        reference = row.get("reference_text", "")
        input_audio = analyze_wav(audio_path)
        print(f"[{position}/{len(selected_indexes)}] ASR {case_id}: {audio_path}", flush=True)
        result = asr.transcribe(audio_path, language="vi")
        row["transcript_text"] = result.text
        wer = word_error_rate(reference, result.text) if reference and result.text else None
        cer = char_error_rate(reference, result.text) if reference and result.text else None
        metrics.append(
            {
                "id": case_id,
                "input_audio": audio_path,
                "reference_text": reference,
                "asr_duration_ms": result.duration_ms,
                "audio_duration_ms": input_audio.duration_ms,
                "realtime_factor": _realtime_factor(result.duration_ms, input_audio.duration_ms),
                "wer": wer,
                "cer": cer,
                "language": result.language,
                "language_probability": result.language_probability,
                "transcript_text": result.text,
            }
        )
        print(f"[{position}/{len(selected_indexes)}] transcript: {result.text}", flush=True)

    _write_rows(manifest, rows)
    metrics_path = Path(output_metrics_path)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": canonical_model_name(model_size),
        "model_arg": model_size,
        "device": device,
        "compute_type": compute_type,
        "beam_size": beam_size,
        "vad_filter": vad_filter,
        "condition_on_previous_text": condition_on_previous_text,
        "case_count": len(metrics),
        "summary": {
            "avg_wer": _average(metrics, "wer"),
            "avg_cer": _average(metrics, "cer"),
            "avg_asr_duration_ms": _average(metrics, "asr_duration_ms"),
            "avg_realtime_factor": _average(metrics, "realtime_factor"),
        },
        "results": metrics,
    }
    metrics_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated manifest: {manifest}", flush=True)
    print(f"ASR metrics: {metrics_path}", flush=True)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2), flush=True)


def _read_rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def _average(rows: list[dict], key: str) -> float | None:
    values = [row[key] for row in rows if isinstance(row.get(key), (int, float))]
    if not values:
        return None
    return round(sum(values) / len(values), 4)


def _realtime_factor(asr_duration_ms: float, audio_duration_ms: float | None) -> float | None:
    if not audio_duration_ms:
        return None
    return round(asr_duration_ms / audio_duration_ms, 4)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Run real ASR and update benchmark manifest.")
    parser.add_argument("--manifest", default="benchmark/phase1_manifest.csv")
    parser.add_argument("--limit", type=int, default=1)
    parser.add_argument("--model-size", default="phowhisper-small-ct2")
    parser.add_argument("--model", dest="model_size", default=argparse.SUPPRESS, help="Alias of --model-size.")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--compute-type", default="int8")
    parser.add_argument("--beam-size", type=int, default=5)
    parser.add_argument("--vad-filter", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--condition-on-previous-text", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--metrics", default="benchmark/outputs/asr_results.json")
    args = parser.parse_args()
    run_asr_on_manifest(
        manifest_path=args.manifest,
        limit=args.limit,
        model_size=args.model_size,
        device=args.device,
        compute_type=args.compute_type,
        beam_size=args.beam_size,
        vad_filter=args.vad_filter,
        condition_on_previous_text=args.condition_on_previous_text,
        output_metrics_path=args.metrics,
    )


if __name__ == "__main__":
    main()
