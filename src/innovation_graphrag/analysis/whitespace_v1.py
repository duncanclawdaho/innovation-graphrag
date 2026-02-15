from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class WhitespaceV1Input:
    """Normalized (0..1) signals used for whitespace scoring."""

    science_momentum: float
    patent_crowding: float
    translation_gap: float
    feasibility: float
    risk: float


@dataclass(frozen=True)
class WhitespaceV1Result:
    """Deterministic score output for a whitespace opportunity."""

    raw_score: float
    normalized_score: float
    priority: str


WEIGHTS = {
    "science_momentum": 0.30,
    "patent_crowding": -0.25,
    "translation_gap": 0.20,
    "feasibility": 0.20,
    "risk": -0.15,
}

RAW_MIN = WEIGHTS["patent_crowding"] + WEIGHTS["risk"]  # -0.40
RAW_MAX = WEIGHTS["science_momentum"] + WEIGHTS["translation_gap"] + WEIGHTS["feasibility"]  # 0.70


def score_whitespace_v1(inputs: WhitespaceV1Input) -> WhitespaceV1Result:
    for name, value in inputs.__dict__.items():
        _validate_normalized(name, value)

    raw_score = (
        WEIGHTS["science_momentum"] * inputs.science_momentum
        + WEIGHTS["patent_crowding"] * inputs.patent_crowding
        + WEIGHTS["translation_gap"] * inputs.translation_gap
        + WEIGHTS["feasibility"] * inputs.feasibility
        + WEIGHTS["risk"] * inputs.risk
    )

    normalized_score = (raw_score - RAW_MIN) / (RAW_MAX - RAW_MIN)

    if normalized_score >= 0.67:
        priority = "high"
    elif normalized_score >= 0.34:
        priority = "medium"
    else:
        priority = "low"

    return WhitespaceV1Result(
        raw_score=raw_score,
        normalized_score=normalized_score,
        priority=priority,
    )


def _validate_normalized(name: str, value: float) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if value < 0.0 or value > 1.0:
        raise ValueError(f"{name} must be in [0.0, 1.0]")
