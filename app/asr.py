from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from faster_whisper import WhisperModel
from huggingface_hub import hf_hub_download


PHOWHISPER_SMALL_CT2 = "quocphu/PhoWhisper-ct2-FasterWhisper/PhoWhisper-small-ct2-fasterWhisper"
PHOWHISPER_MEDIUM_CT2 = "quocphu/PhoWhisper-ct2-FasterWhisper/PhoWhisper-medium-ct2-fasterWhisper"
PHOWHISPER_TINY_CT2 = "quocphu/PhoWhisper-ct2-FasterWhisper/PhoWhisper-tiny-ct2-fasterWhisper"
PHOWHISPER_BASE_CT2 = "quocphu/PhoWhisper-ct2-FasterWhisper/PhoWhisper-base-ct2-fasterWhisper"

MODEL_ALIASES = {
    "phowhisper-tiny-ct2": PHOWHISPER_TINY_CT2,
    "phowhisper-base-ct2": PHOWHISPER_BASE_CT2,
    "phowhisper-small-ct2": PHOWHISPER_SMALL_CT2,
    "phowhisper-medium-ct2": PHOWHISPER_MEDIUM_CT2,
}


@dataclass(frozen=True)
class ASRResult:
    text: str
    language: str | None
    language_probability: float | None
    duration_ms: float


class FasterWhisperASR:
    def __init__(
        self,
        model_size: str = "phowhisper-small-ct2",
        device: str = "cpu",
        compute_type: str = "int8",
        beam_size: int = 5,
        vad_filter: bool = True,
        condition_on_previous_text: bool = False,
    ) -> None:
        self.model_name = model_size
        self.beam_size = beam_size
        self.vad_filter = vad_filter
        self.condition_on_previous_text = condition_on_previous_text
        self.model = WhisperModel(resolve_model_path(model_size), device=device, compute_type=compute_type)

    def transcribe(self, audio_path: str | Path, language: str = "vi") -> ASRResult:
        started = perf_counter()
        segments, info = self.model.transcribe(
            str(audio_path),
            language=language,
            beam_size=self.beam_size,
            vad_filter=self.vad_filter,
            condition_on_previous_text=self.condition_on_previous_text,
        )
        text = " ".join(segment.text.strip() for segment in segments if segment.text.strip())
        duration_ms = round((perf_counter() - started) * 1000, 3)
        return ASRResult(
            text=text,
            language=getattr(info, "language", None),
            language_probability=getattr(info, "language_probability", None),
            duration_ms=duration_ms,
        )


def resolve_model_path(model_name: str) -> str:
    resolved = MODEL_ALIASES.get(model_name, model_name)
    if Path(resolved).exists():
        return resolved

    parts = resolved.split("/")
    if len(parts) <= 2:
        return resolved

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


def canonical_model_name(model_name: str) -> str:
    return MODEL_ALIASES.get(model_name, model_name)


def _slugify_model_name(model_name: str) -> str:
    return (
        model_name.lower()
        .replace("/", "__")
        .replace("\\", "__")
        .replace(":", "_")
        .replace(" ", "_")
    )
