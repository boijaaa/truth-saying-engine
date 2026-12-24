from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import re

from .lexicons import Lexicon, load_lexicon
from .models import Evidence, TrajectoryPoint


@dataclass
class StructuralSignals:
    """通常 Truth Saying 用の中間シグナル。"""

    protected_scores: Counter
    violation_scores: Counter
    target_scores: Counter
    affect_score: float
    trajectory: list[TrajectoryPoint]
    evidence: list[Evidence]


# 小文字にすると普通の英単語になる略語(IT と代名詞 it)は、大文字小文字を区別する
_CASE_SENSITIVE_TERMS = {"IT"}


def _hits(sentence: str, terms) -> list[str]:
    """文中に含まれる語を返す。

    英数字だけで構成される語は単語境界で照合する。これにより、たとえば
    ``training`` 内の ``AI`` や ``interpretability`` 内の ``IT`` を
    独立した語として誤検出しない。
    """
    hits = []
    for term in terms:
        if re.search(r"[A-Za-z0-9]", term):
            pattern = rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])"
            flags = 0 if term in _CASE_SENSITIVE_TERMS else re.IGNORECASE
            if re.search(pattern, sentence, flags=flags):
                hits.append(term)
        elif term in sentence:
            hits.append(term)
    return hits


def extract_signals(sentences: list[str], lex: Lexicon | None = None) -> StructuralSignals:
    """通常の Truth Saying 用シグナルを抽出する。"""
    lex = lex or load_lexicon()
    protected = Counter()
    violations = Counter()
    targets = Counter()
    evidence = []
    trajectory = []
    negative_total = 0.0

    for i, sentence in enumerate(sentences):
        local_neg = 0.0

        for label, terms in lex.protected_values.items():
            hits = _hits(sentence, terms)
            if hits:
                score = min(1.0, 0.30 + 0.18 * len(hits))
                protected[label] += score
                evidence.append(Evidence(i, sentence, "protected_value", label, score))

        for label, terms in lex.violations.items():
            hits = _hits(sentence, terms)
            if hits:
                score = min(1.0, 0.35 + 0.18 * len(hits))
                violations[label] += score
                local_neg += 0.25 * score
                evidence.append(Evidence(i, sentence, "violation", label, score))

        neg_hits = _hits(sentence, lex.negative_markers)
        if neg_hits:
            score = min(1.0, 0.20 + 0.12 * len(neg_hits))
            local_neg += score
            evidence.append(Evidence(i, sentence, "negative_affect", "negative_load", score))

        local_targets = []
        for label, (scope, terms) in lex.targets.items():
            hits = _hits(sentence, terms)
            if hits:
                score = min(1.0, 0.30 + 0.15 * len(hits) + 0.20 * local_neg)
                targets[label] += score
                local_targets.append((label, scope, score))
                evidence.append(Evidence(i, sentence, "target", label, score))

        if local_targets:
            label, scope, score = max(local_targets, key=lambda x: x[2])
            trajectory.append(TrajectoryPoint(i, label, scope, score, sentence))

        negative_total += local_neg

    affect_score = min(1.0, negative_total / max(3.0, len(sentences) * 0.35))

    return StructuralSignals(
        protected_scores=protected,
        violation_scores=violations,
        target_scores=targets,
        affect_score=affect_score,
        trajectory=trajectory,
        evidence=evidence,
    )


def defense_candidates(sentences: list[str], lex: Lexicon) -> list[dict]:
    """採点と独立に候補を記録。index は通常解析と共通、sentence は該当箇所。"""
    candidates = []
    for index, block in enumerate(sentences):
        for sentence in re.split(r"(?<=[。！？!?])(?![」』])|(?<=[。！？!?][」』])", block):
            for key, (label, terms) in lex.defense_patterns.items():
                hits = _hits(sentence, terms)
                if hits:
                    candidates.append(dict(pattern=key, label=label, hits=hits,
                                           sentence_index=index, sentence=sentence.strip()))
    return candidates


def contextual_signals(records, lex):
    """Collect raw hits even when a statement is excluded from speaker scores."""
    selected = []
    for record in records:
        for key, mapping in (("values", lex.protected_values), ("violations", lex.violations)):
            record[key] = {label: found for label, terms in mapping.items()
                           if (found := _hits(record["text"], terms))}
        if record["selected"]:
            selected.append(record["text"])
    return selected
