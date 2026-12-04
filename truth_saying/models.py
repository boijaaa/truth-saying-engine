from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Evidence:
    """通常解析で使った根拠断片。"""

    sentence_index: int
    sentence: str
    kind: str
    label: str
    score: float


@dataclass
class TrajectoryPoint:
    """文章中で観測されたターゲット移動の一点。"""

    sentence_index: int
    target: str
    scope: int
    score: float
    sentence: str


@dataclass
class FrameHit:
    """フレーム(文の骨組み)から取り出した語。意味は判定しない。"""

    sentence_index: int
    sentence: str
    role: str  # "target" または "cause"
    slot: str
    layers: list[str] = field(default_factory=list)


@dataclass
class TruthResult:
    """Truth Saying と、その下に保存する推論構造。"""

    statement: str
    confidence: float
    affect: str
    target: str | None
    protected_values: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    latent_world_model: str = ""
    trajectory: list[TrajectoryPoint] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)


@dataclass
class SelfApplicationBlindSpot:
    """同じ評価基準が対象ごとに非対称に使われている候補。"""

    criterion: str
    external_target: str
    internal_target: str
    external_evidence: list[str]
    internal_evidence: list[str]
    asymmetry_type: str
    score: float
    explanation: str
    universalization_scope: int = 0


@dataclass
class ReflexiveAnalysis:
    """自己適用解析の結果。"""

    blind_spots: list[SelfApplicationBlindSpot] = field(default_factory=list)
    self_application_score: float = 0.0
    recursive_truth_saying: str = ""
    external_frames: list[FrameHit] = field(default_factory=list)
    internal_frames: list[FrameHit] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)
