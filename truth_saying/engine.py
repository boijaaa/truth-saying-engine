from __future__ import annotations

from .relational import conflicts, timeline, units
from .text import split_sentences
from .scoring import extract_signals, defense_candidates
from .models import TruthResult
from .self_application import analyze_self_application
from .frames import extract_frames
from .lexicons import DEFAULT_PACK, load_lexicon


class TruthSayingEngine:
    """通常解析と自己適用解析をまとめる入口。"""

    def __init__(self, min_confidence: float = 0.35, lexicon: str = DEFAULT_PACK):
        """lexicon には辞書パック名(lexicons.PACKS を参照)を渡す。"""
        self.min_confidence = min_confidence
        self.lex = load_lexicon(lexicon)

    def analyze(self, text: str) -> TruthResult:
        """単一文章から通常の Truth Saying を生成する。"""
        sentences = split_sentences(text)
        s = extract_signals(sentences, self.lex)

        protected = [x for x, _ in s.protected_scores.most_common(3)]
        violations = [x for x, _ in s.violation_scores.most_common(3)]
        target = s.target_scores.most_common(1)[0][0] if s.target_scores else None

        # 辞書(ドメインパック)で対象が見つからなければ、文の骨組みから取り出す
        frames = extract_frames(text, self.lex)
        if target is None:
            target = next((f.slot for f in frames if f.role == "target"), None)

        # 長文では同じラベルの単純加算が容易に 1.0 を超えるため、集計値を
        # anger 判定に直接使わない。感情語の文書長正規化スコアだけで判定する。
        affect = "anger" if s.affect_score >= 0.42 else "concern"

        components = [s.affect_score]
        # フレームから取り出した対象には辞書スコアがない。0 点として平均に入れると
        # 対象が見つかったせいで確信度が下がるので、スコアがあるときだけ数える。
        # ただし否定的な語が一つもない文章では、0 点として数え、言い切りにくくしておく。
        if target in s.target_scores:
            components.append(min(1.0, s.target_scores[target] / 2))
        elif target and s.affect_score <= 0:
            components.append(0.0)
        if protected:
            components.append(min(1.0, s.protected_scores[protected[0]] / 2))
        if violations:
            components.append(min(1.0, s.violation_scores[violations[0]] / 2))

        confidence = round(sum(components) / len(components), 3)

        if confidence < self.min_confidence:
            statement = "十分な構造的証拠がなく、Truth Saying を安定して生成できない。"
        elif affect == "anger" and protected and violations:
            statement = (
                f"あなたは、{self.lex.value_ja.get(protected[0], protected[0])}を壊す、"
                f"{self.lex.violation_ja.get(violations[0], violations[0])}に怒っている。"
            )
        elif target:
            statement = f"あなたは、{self.lex.target_ja.get(target, target)}を強い懸念の対象として見ている。"
        else:
            statement = "あなたは、本文で扱う問題を強い懸念の対象として見ている。"

        world_model = ""
        if protected and violations:
            world_model = (
                f"{self.lex.value_ja.get(protected[0], protected[0])}が、"
                f"{self.lex.violation_ja.get(violations[0], violations[0])}によって損なわれていると捉えている。"
            )

        extra = {}
        if self.lex.defense_patterns:
            extra["defense_candidates"] = defense_candidates(sentences, self.lex)

        if self.lex.value_conflicts:
            extra["value_conflicts"] = list(conflicts(list(units(text)), self.lex))

        return TruthResult(
            statement=statement,
            confidence=confidence,
            affect=affect,
            target=target,
            protected_values=protected,
            violations=violations,
            latent_world_model=world_model,
            trajectory=s.trajectory,
            evidence=s.evidence,
            diagnostics={
                **extra,
                "affect_score": round(s.affect_score, 3),
                "protected_scores": dict(s.protected_scores),
                "violation_scores": dict(s.violation_scores),
                "target_scores": dict(s.target_scores),
                "lexicon": self.lex.name,
                "frames": [(f.role, f.slot, f.layers) for f in frames],
            },
        )

    def analyze_reflexive(
        self,
        external_text: str,
        internal_text: str,
        external_target: str = "他者側",
        internal_target: str = "自己側",
    ):
        """
        他者に使った批判原理を自己側へ再適用する。

        通常解析:
            何に怒っているか

        自己適用解析:
            その評価基準を自分側にも同じ解像度で使っているか
        """
        return analyze_self_application(
            external_text,
            internal_text,
            external_target,
            internal_target,
            self.lex,
        )

    def analyze_timeline(self, periods):
        """同じ主体について、入力順に (時期名, 本文) を比較する。"""
        return timeline(periods, self.lex)

    def analyze_context(self, text: str, speaker: str | None = None):
        """明示された主体で絞り込む。主語省略は候補として残す。"""
        from .frames import contextual_frames
        from .scoring import contextual_signals
        from .relational import action_conflicts

        topics = {word for terms in self.lex.protected_values.values() for word in terms}
        phrases = {word for groups in (self.lex.protected_values, self.lex.violations)
                   for terms in groups.values() for word in terms}
        phrases |= {word for _, terms in self.lex.defense_patterns.values() for word in terms}
        records = contextual_frames(text, speaker, topics, phrases)
        selected = contextual_signals(records, self.lex)
        result = self.analyze("\n".join(selected))
        result.diagnostics["clauses"] = records
        if self.lex.value_conflicts:
            result.diagnostics["action_conflicts"] = list(action_conflicts(records))
            # 除外箇所をまたいで別の文に逆接が接続されるのを防ぐ。
            masked = list(text)
            for row in records:
                if not row["selected"]:
                    masked[row["start"]:row["end"]] = "。" * (row["end"] - row["start"])
            result.diagnostics["value_conflicts"] = list(conflicts(list(units("".join(masked))), self.lex))
        return result

    def compare_packs(self, text: str, speaker: str | None = None):
        """同じ文を全辞書で解析し、ラベル体系に依存しない一致語も返す。"""
        from .lexicons import PACKS

        results, index = {}, {}
        for name in PACKS:
            engine = TruthSayingEngine(min_confidence=self.min_confidence, lexicon=name)
            result = engine.analyze_context(text, speaker)
            results[name] = result
            for row in result.diagnostics["clauses"]:
                if row["selected"]:
                    for kind in ("values", "violations"):
                        for label, hits in row[kind].items():
                            for word in hits:
                                labels = index.setdefault(word, {}).setdefault(name, set())
                                labels.add((kind, label))
        matches = {word: {name: sorted(labels) for name, labels in groups.items()}
                   for word, groups in index.items()}
        return {"results": results,
                "shared": {w: g for w, g in matches.items() if len(g) > 1},
                "unique": {w: g for w, g in matches.items() if len(g) == 1}}
