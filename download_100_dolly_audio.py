from pathlib import Path
import argparse
import json
import sys

from datasets import load_dataset
from huggingface_hub import HfApi, hf_hub_download

DATASET_ID = "dolly-vn/dolly-audio-1000h-vietnamese"
DATASET_REPO_TYPE = "dataset"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download real Dolly Vietnamese audio samples.")
    parser.add_argument("--limit", type=int, default=100, help="Number of samples to save.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("audio/input/dataset/dolly_audio_100_samples"),
        help="Output directory.",
    )
    parser.add_argument(
        "--shard",
        default="data/train-00000-of-00332.parquet",
        help="Parquet shard to download from the dataset repo.",
    )
    return parser.parse_args()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = parse_args()
    wav_dir = args.out_dir / "wav"
    wav_dir.mkdir(parents=True, exist_ok=True)

    print(f"Dataset: {DATASET_ID}", flush=True)
    print(f"Shard: {args.shard}", flush=True)
    print(f"Saving {args.limit} real samples to: {args.out_dir}", flush=True)

    shard_size = get_remote_file_size(args.shard)
    if shard_size is not None:
        print(f"Remote shard size: {shard_size / 1024 / 1024:.1f} MB", flush=True)

    print("Downloading shard with Hugging Face cache/progress...", flush=True)
    shard_path = hf_hub_download(
        repo_id=DATASET_ID,
        repo_type=DATASET_REPO_TYPE,
        filename=args.shard,
    )
    print(f"Local shard: {shard_path}", flush=True)

    print("Loading local parquet shard...", flush=True)
    ds = load_dataset(
        "parquet",
        data_files=str(shard_path),
        split=f"train[:{args.limit}]",
    )

    metadata = []

    for i, item in enumerate(ds):
        print(f"[{i + 1}/{args.limit}] decoding sample", flush=True)

        audio = item["audio"]
        text = item.get("text", "")
        voice_id = item.get("voice_id", "")

        wav_path = wav_dir / f"sample_{i:04d}.wav"

        if "bytes" not in audio:
            raise KeyError(f"Expected audio bytes, got keys: {list(audio.keys())}")

        wav_path.write_bytes(audio["bytes"])

        metadata.append(
            {
                "id": i,
                "wav": str(wav_path),
                "text": text,
                "voice_id": voice_id,
                "source_audio_path": audio.get("path", ""),
            }
        )

        print(f"[{i + 1}/{args.limit}] saved {wav_path}", flush=True)

    metadata_path = args.out_dir / "metadata.json"
    with metadata_path.open("w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    print(f"Done. Saved {len(metadata)} samples to: {args.out_dir}", flush=True)
    print(f"Metadata: {metadata_path}", flush=True)


def get_remote_file_size(filename: str) -> int | None:
    api = HfApi()
    info = api.repo_info(
        DATASET_ID,
        repo_type=DATASET_REPO_TYPE,
        files_metadata=True,
    )
    for sibling in info.siblings:
        if sibling.rfilename == filename:
            return sibling.size
    return None


if __name__ == "__main__":
    main()
