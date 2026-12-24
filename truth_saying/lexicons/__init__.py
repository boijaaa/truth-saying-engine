from __future__ import annotations

from dataclasses import dataclass, field
from importlib import import_module


PACKS = ("claude_opus_5_5", "gemini_4_hydrogen", "gpt_6_3_relational")
DEFAULT_PACK = "claude_opus_5_5"

RHETORIC_LAYERS = (
    "escalation", "localization", "absolutization",
    "attribution", "positive_polarity", "negative_polarity",
)


@dataclass
class Lexicon:
    """辞書パック。パックにない部品は空のまま(その機能は働かない)。"""

    name: str
    protected_values: dict = field(default_factory=dict)
    violations: dict = field(default_factory=dict)
    targets: dict = field(default_factory=dict)
    negative_markers: tuple = ()
    rhetoric: dict = field(default_factory=dict)
    scale_levels: dict = field(default_factory=dict)
    scale_labels: dict = field(default_factory=dict)
    target_stopwords: set = field(default_factory=set)
    value_ja: dict = field(default_factory=dict)
    violation_ja: dict = field(default_factory=dict)
    target_ja: dict = field(default_factory=dict)
    defense_patterns: dict = field(default_factory=dict)
    value_conflicts: tuple = ()
    relational_rules: dict = field(default_factory=dict)


def load_lexicon(name: str = DEFAULT_PACK) -> Lexicon:
    """名前を指定して辞書パックを読み込む。"""
    if name not in PACKS:
        raise ValueError(f"未知の辞書パック: {name}(選べるのは {', '.join(PACKS)})")

    m = import_module(f"{__name__}.{name}")

    # 規模の階層: SCALE_LEVELS(dict) または SCOPE_LEVEL_HINTS((level, terms) の並び)
    scale = getattr(m, "SCALE_LEVELS", None)
    if scale is None:
        scale = {level: terms for level, terms in getattr(m, "SCOPE_LEVEL_HINTS", ())}

    rhetoric = getattr(m, "RHETORIC", {})
    rhetoric = {layer: tuple(rhetoric.get(layer, ())) for layer in RHETORIC_LAYERS}

    return Lexicon(
        name=name,
        protected_values=getattr(m, "PROTECTED_VALUES", {}),
        violations=getattr(m, "VIOLATIONS", {}),
        targets=getattr(m, "TARGETS", {}),
        negative_markers=tuple(getattr(m, "NEGATIVE_MARKERS", ())),
        rhetoric=rhetoric,
        scale_levels=dict(sorted(scale.items())),
        scale_labels=dict(getattr(m, "SCALE_LABELS", {})),
        target_stopwords=set(getattr(m, "TARGET_STOPWORDS", ())),
        value_ja=getattr(m, "VALUE_JA", {}),
        violation_ja=getattr(m, "VIOLATION_JA", {}),
        target_ja=getattr(m, "TARGET_JA", {}),
        defense_patterns=getattr(m, "DEFENSE_PATTERNS", {}),
        value_conflicts=getattr(m, "VALUE_CONFLICTS", ()),
        relational_rules=getattr(m, "RELATIONAL_RULES", {}),
    )
