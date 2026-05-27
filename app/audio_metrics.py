from __future__ import annotations

import audioop
import math
import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AudioMetrics:
    path: str
    exists: bool
    duration_ms: float | None = None
    sample_rate_hz: int | None = None
    channels: int | None = None
    sample_width_bytes: int | None = None
    file_size_bytes: int | None = None
    rms_dbfs: float | None = None
    peak_dbfs: float | None = None
    clipping_ratio: float | None = None
    silence_ratio: float | None = None
    error: str | None = None

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "exists": self.exists,
            "duration_ms": self.duration_ms,
            "sample_rate_hz": self.sample_rate_hz,
            "channels": self.channels,
            "sample_width_bytes": self.sample_width_bytes,
            "file_size_bytes": self.file_size_bytes,
            "rms_dbfs": self.rms_dbfs,
            "peak_dbfs": self.peak_dbfs,
            "clipping_ratio": self.clipping_ratio,
            "silence_ratio": self.silence_ratio,
            "error": self.error,
        }


def analyze_wav(path: str | Path, silence_threshold_dbfs: float = -45.0) -> AudioMetrics:
    wav_path = Path(path)
    if not wav_path.exists():
        return AudioMetrics(path=str(wav_path), exists=False, error="file_not_found")

    try:
        with wave.open(str(wav_path), "rb") as wav:
            channels = wav.getnchannels()
            sample_width = wav.getsampwidth()
            sample_rate = wav.getframerate()
            frame_count = wav.getnframes()
            frames = wav.readframes(frame_count)
    except wave.Error as exc:
        return AudioMetrics(path=str(wav_path), exists=True, file_size_bytes=wav_path.stat().st_size, error=str(exc))

    duration_ms = frame_count / sample_rate * 1000 if sample_rate else 0.0
    max_amplitude = float(2 ** (8 * sample_width - 1))
    rms = audioop.rms(frames, sample_width) if frames else 0
    peak = audioop.max(frames, sample_width) if frames else 0
    rms_dbfs = _dbfs(rms, max_amplitude)
    peak_dbfs = _dbfs(peak, max_amplitude)

    clipping_threshold = max_amplitude * 0.98
    sample_count = max(1, len(frames) // sample_width)
    clipped = _count_clipped_samples(frames, sample_width, clipping_threshold)
    silence_ratio = 1.0 if rms_dbfs <= silence_threshold_dbfs else 0.0

    return AudioMetrics(
        path=str(wav_path),
        exists=True,
        duration_ms=round(duration_ms, 3),
        sample_rate_hz=sample_rate,
        channels=channels,
        sample_width_bytes=sample_width,
        file_size_bytes=wav_path.stat().st_size,
        rms_dbfs=round(rms_dbfs, 3),
        peak_dbfs=round(peak_dbfs, 3),
        clipping_ratio=round(clipped / sample_count, 6),
        silence_ratio=silence_ratio,
    )


def _dbfs(value: int | float, max_amplitude: float) -> float:
    if value <= 0:
        return -120.0
    return 20 * math.log10(value / max_amplitude)


def _count_clipped_samples(frames: bytes, sample_width: int, clipping_threshold: float) -> int:
    count = 0
    signed = sample_width != 1
    for index in range(0, len(frames), sample_width):
        sample = int.from_bytes(frames[index : index + sample_width], "little", signed=signed)
        if abs(sample) >= clipping_threshold:
            count += 1
    return count

