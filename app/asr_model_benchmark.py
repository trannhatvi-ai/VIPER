from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from time import perf_counter

from faster_whisper import WhisperModel
from huggingface_hub import hf_hub_download

from app.audio_metrics import analyze_wav
from app.text_metrics import char_error_rate, word_error_rate


DEFAULT_MODELS = [
    "tiny",
    "base",
    "small",
    "quocphu/PhoWhisper-ct2-FasterWhisper/PhoWhisper-small-ct2-fasterWhisper",
    "quocphu/PhoWhisper-ct2-FasterWhisper/PhoWhisper-medium-ct2-fasterWhisper",
]


def run_benchmark(
    manifest_path: str | Path,
    output_dir: str | Path,
    models: list[str],
    limit: int | None,
    device: str,
    compute_type: str,
    beam_size: int,
    vad_filter: bool,
) -> None:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    rows = _read_manifest(Path(manifest_path), limit)
    summary_rows = []

    for model_name in models:
        print(f"\n=== Benchmark model: {model_name} ===", flush=True)
        model_payload = _benchmark_model(
            model_name=model_name,
            rows=rows,
            output_dir=output,
            device=device,
            compute_type=compute_type,
            beam_size=beam_size,
            vad_filter=vad_filter,
        )
        summary_rows.append(model_payload["summary"])

    _write_summary_files(output, summary_rows)


def _benchmark_model(
    model_name: str,
    rows: list[dict],
    output_dir: Path,
    device: str,
    compute_type: str,
    beam_size: int,
    vad_filter: bool,
) -> dict:
    slug = _slugify_model_name(model_name)
    started = perf_counter()
    resolved_model = _resolve_model_path(model_name)
    model = WhisperModel(resolved_model, device=device, compute_type=compute_type)
    load_duration_ms = round((perf_counter() - started) * 1000, 3)

    case_results = []
    for index, row in enumerate(rows, start=1):
        case_id = row["id"]
        audio_path = row["input_audio"]
        reference = row.get("reference_text", "")
        audio = analyze_wav(audio_path)
        print(f"[{index}/{len(rows)}] {slug} {case_id}", flush=True)

        transcribe_started = perf_counter()
        segments, info = model.transcribe(
            audio_path,
            language="vi",
            beam_size=beam_size,
            vad_filter=vad_filter,
            condition_on_previous_text=False,
        )
        text = " ".join(segment.text.strip() for segment in segments if segment.text.strip())
        duration_ms = round((perf_counter() - transcribe_started) * 1000, 3)
        wer = word_error_rate(reference, text) if reference and text else None
        cer = char_error_rate(reference, text) if reference and text else None
        realtime_factor = _realtime_factor(duration_ms, audio.duration_ms)

        case_results.append(
            {
                "id": case_id,
                "input_audio": audio_path,
                "reference_text": reference,
                "transcript_text": text,
                "wer": wer,
                "cer": cer,
                "asr_duration_ms": duration_ms,
                "audio_duration_ms": audio.duration_ms,
                "realtime_factor": realtime_factor,
                "language": getattr(info, "language", None),
                "language_probability": getattr(info, "language_probability", None),
            }
        )

    summary = _summarize_model(
        model_name=model_name,
        slug=slug,
        load_duration_ms=load_duration_ms,
        case_results=case_results,
        device=device,
        compute_type=compute_type,
        beam_size=beam_size,
        vad_filter=vad_filter,
    )
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "results": case_results,
    }
    (output_dir / f"{slug}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _write_case_csv(output_dir / f"{slug}.csv", case_results)
    print(
        f"{slug}: avg WER={summary['avg_wer']} avg CER={summary['avg_cer']} "
        f"avg latency={summary['avg_asr_duration_ms']} ms",
        flush=True,
    )
    return payload


def _read_manifest(path: Path, limit: int | None) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = [
            row
            for row in csv.DictReader(handle)
            if row.get("input_audio", "").strip() and row.get("reference_text", "").strip()
        ]
    return rows[:limit] if limit is not None else rows


def _summarize_model(
    model_name: str,
    slug: str,
    load_duration_ms: float,
    case_results: list[dict],
    device: str,
    compute_type: str,
    beam_size: int,
    vad_filter: bool,
) -> dict:
    return {
        "model": model_name,
        "slug": slug,
        "case_count": len(case_results),
        "device": device,
        "compute_type": compute_type,
        "beam_size": beam_size,
        "vad_filter": vad_filter,
        "load_duration_ms": load_duration_ms,
        "avg_wer": _average(case_results, "wer"),
        "median_wer": _median(case_results, "wer"),
        "avg_cer": _average(case_results, "cer"),
        "median_cer": _median(case_results, "cer"),
        "avg_asr_duration_ms": _average(case_results, "asr_duration_ms"),
        "median_asr_duration_ms": _median(case_results, "asr_duration_ms"),
        "p95_asr_duration_ms": _percentile(case_results, "asr_duration_ms", 0.95),
        "avg_audio_duration_ms": _average(case_results, "audio_duration_ms"),
        "avg_realtime_factor": _average(case_results, "realtime_factor"),
        "median_realtime_factor": _median(case_results, "realtime_factor"),
    }


def _average(rows: list[dict], key: str) -> float | None:
    values = _number_values(rows, key)
    return round(sum(values) / len(values), 4) if values else None


def _median(rows: list[dict], key: str) -> float | None:
    values = _number_values(rows, key)
    return round(median(values), 4) if values else None


def _percentile(rows: list[dict], key: str, percentile: float) -> float | None:
    values = sorted(_number_values(rows, key))
    if not values:
        return None
    index = min(len(values) - 1, int(round((len(values) - 1) * percentile)))
    return round(values[index], 4)


def _number_values(rows: list[dict], key: str) -> list[float]:
    return [row[key] for row in rows if isinstance(row.get(key), (int, float))]


def _realtime_factor(asr_duration_ms: float, audio_duration_ms: float | None) -> float | None:
    if not audio_duration_ms:
        return None
    return round(asr_duration_ms / audio_duration_ms, 4)


def _write_case_csv(path: Path, rows: list[dict]) -> None:
    fieldnames = [
        "id",
        "input_audio",
        "wer",
        "cer",
        "asr_duration_ms",
        "audio_duration_ms",
        "realtime_factor",
        "language",
        "language_probability",
        "reference_text",
        "transcript_text",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_summary_files(output_dir: Path, summary_rows: list[dict]) -> None:
    summary_rows = sorted(
        summary_rows,
        key=lambda row: (
            row["avg_wer"] if row["avg_wer"] is not None else 999,
            row["avg_asr_duration_ms"] if row["avg_asr_duration_ms"] is not None else 999999,
        ),
    )
    summary_json = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "models": summary_rows,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary_json, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    fieldnames = list(summary_rows[0].keys()) if summary_rows else []
    with (output_dir / "summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)

    lines = [
        "# ASR Model Benchmark Summary",
        "",
        f"Generated at: {summary_json['generated_at']}",
        "",
        "| Rank | Model | Cases | Avg WER | Avg CER | Median latency ms | P95 latency ms | Avg realtime factor |",
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for rank, row in enumerate(summary_rows, start=1):
        lines.append(
            "| {rank} | {model} | {case_count} | {avg_wer} | {avg_cer} | "
            "{median_asr_duration_ms} | {p95_asr_duration_ms} | {avg_realtime_factor} |".format(
                rank=rank,
                **row,
            )
        )
    lines.append("")
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def _resolve_model_path(model_name: str) -> str:
    if Path(model_name).exists():
        return model_name

    parts = model_name.split("/")
    if len(parts) <= 2:
        return model_name

    repo_id = "/".join(parts[:2])
    subfolder = "/".join(parts[2:])
    local_root = Path("models/asr_cache") / _slugify_model_name(repo_id)
    for filename in [
        "config.json",
        "model.bin",
        "preprocessor_config.json",
        "tokenizer.json",
        "vocabulary.json",
    ]:
        hf_hub_download(
            repo_id=repo_id,
            filename=f"{subfolder}/{filename}",
            local_dir=local_root,
        )
    return str(local_root / subfolder)


def _slugify_model_name(model_name: str) -> str:
    return (
        model_name.lower()
        .replace("/", "__")
        .replace("\\", "__")
        .replace(":", "_")
        .replace(" ", "_")
    )


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Benchmark real ASR models on a manifest.")
    parser.add_argument("--manifest", default="benchmark/phase1_manifest.csv")
    parser.add_argument("--output-dir", default="benchmark/outputs/asr_model_benchmarks")
    parser.add_argument("--model", action="append", dest="models")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--compute-type", default="int8")
    parser.add_argument("--beam-size", type=int, default=5)
    parser.add_argument("--vad-filter", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()

    run_benchmark(
        manifest_path=args.manifest,
        output_dir=args.output_dir,
        models=args.models or DEFAULT_MODELS,
        limit=args.limit,
        device=args.device,
        compute_type=args.compute_type,
        beam_size=args.beam_size,
        vad_filter=args.vad_filter,
    )


if __name__ == "__main__":
    main()
