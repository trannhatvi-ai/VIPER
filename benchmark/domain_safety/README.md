# Domain Safety ASR Benchmark Set

This folder defines a small target set for future domain-specific ASR benchmarking.

Current status: **NOT BENCHMARK-READY**.

Reason: the target utterances have not been recorded as real WAV files yet. Do not report WER/CER from this set until real audio exists and `input_audio` is filled with paths to those recordings.

## Files

- `target_utterances.csv`: target sentences to record.
- `manifest.csv`: benchmark manifest skeleton. `input_audio` is intentionally empty until real recordings are collected.

## Recording Requirements

- Record real Vietnamese speech, not TTS and not silent WAV.
- Use WAV format.
- Prefer 16 kHz or 48 kHz mono PCM.
- Record at least 2 speakers if possible.
- Keep the exact `reference_text` for each row.
- Fill `input_audio` only after a real WAV exists.

## Valid Benchmark Rule

This set becomes valid only when each benchmark row has:

- a real `input_audio` WAV file,
- the matching `reference_text`,
- a transcript produced by a real ASR model.

