from __future__ import annotations

import re
import unicodedata


def normalize_text(text: str) -> str:
    text = text.replace("Đ", "D").replace("đ", "d")
    text = unicodedata.normalize("NFKD", text.lower())
    text = text.encode("ascii", "ignore").decode("ascii")
    return " ".join(re.findall(r"[a-z0-9]+", text))


def word_error_rate(reference: str, hypothesis: str) -> float:
    ref_words = normalize_text(reference).split()
    hyp_words = normalize_text(hypothesis).split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0
    return round(_edit_distance(ref_words, hyp_words) / len(ref_words), 4)


def char_error_rate(reference: str, hypothesis: str) -> float:
    ref_chars = list(normalize_text(reference).replace(" ", ""))
    hyp_chars = list(normalize_text(hypothesis).replace(" ", ""))
    if not ref_chars:
        return 0.0 if not hyp_chars else 1.0
    return round(_edit_distance(ref_chars, hyp_chars) / len(ref_chars), 4)


def safety_slot_score(prediction: str, expected_slots: dict[str, list[str]]) -> dict:
    normalized = normalize_text(prediction)
    matched = []
    missing = []
    for slot, values in expected_slots.items():
        if any(normalize_text(value) in normalized for value in values):
            matched.append(slot)
        else:
            missing.append(slot)
    total = round(len(matched) / len(expected_slots), 4) if expected_slots else None
    return {"total": total, "matched": matched, "missing": missing}


def _edit_distance(left: list[str], right: list[str]) -> int:
    previous = list(range(len(right) + 1))
    for i, left_item in enumerate(left, start=1):
        current = [i]
        for j, right_item in enumerate(right, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (left_item != right_item),
                )
            )
        previous = current
    return previous[-1]

