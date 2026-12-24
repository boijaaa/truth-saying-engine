from __future__ import annotations

import re

from .relational import relational_spots
from .frames import extract_frames, rhetoric_profile
from .lexicons import Lexicon, load_lexicon
from .models import ReflexiveAnalysis, SelfApplicationBlindSpot


DEFAULT_EXTERNAL = "他者側"
DEFAULT_INTERNAL = "自己側"


# 他者に向けた評価原理と、自己側・好意的対象への記述を比較する。
CRITERIA = {
    "resolution_symmetry": {
        "external": (
            "低解像度", "単純化", "一面的", "一般化", "神格化",
            "色眼鏡", "実態と乖離", "ステレオタイプ",
        ),
        "internal_positive": (
            "実直", "揺るぎない", "素直に", "中心", "核心",
            "絶対的", "ロマン", "かけがえのない",
        ),
        "label": "解像度の非対称",
    },
    "accountability_symmetry": {
        "external": (
            "立証責任", "説明責任", "根拠", "記録", "対話", "検証",
        ),
        "internal_positive": (
            "信頼", "実直", "秩序", "堅持", "健全",
        ),
        "label": "説明責任基準の非対称",
    },
    "anti_conformity_symmetry": {
        "external": (
            "忖度", "面子", "恐怖", "同調", "権威", "異端", "弾圧",
        ),
        "internal_positive": (
            "実直", "揺るぎない", "素直に", "秩序", "堅持",
        ),
        "label": "同調・権威批判の自己側適用不足",
    },
}


def _criteria(lex: Lexicon) -> dict:
    """辞書パックの中身から因果スコープの基準を組み立てて、固定の基準に足す。"""
    return {
        **CRITERIA,
        "causal_scope_asymmetry": {
            # 固有名ではなく「引き上げ・原因の帰属」の操作と、上位の規模の語で見る
            "external": (
                lex.rhetoric["escalation"]
                + lex.rhetoric["attribution"]
                + tuple(lex.scale_levels.get(3, ()))
                + tuple(lex.scale_levels.get(4, ()))
            ),
            # 固有名ではなく「押し下げ」の操作で見る
            "internal_positive": lex.rhetoric["localization"],
            "label": "因果スコープの非対称",
        },
    }


def _hits(text: str, terms) -> list[str]:
    """含まれている語を返す。"""
    return [t for t in terms if t in text]


def _without_names(text: str, names) -> str:
    """対象の名前を文章から外す。前後の語がつながらないよう読点に置き換える。"""
    for name in sorted({n for n in names if n}, key=len, reverse=True):
        text = text.replace(name, "、")
    return text


def _max_universalization_scope(
    text: str, lex: Lexicon, exclude: list[str] | None = None
) -> tuple[int, list[str]]:
    """
    テキストがどこまで上位概念へ一般化しているかを簡易推定する。

    0: 個人
    1: 組織
    2: 社会・国家
    3: 文化・宗教・歴史
    4: 文明・人類・普遍

    - exclude に渡した語(フレームで取り出した対象名と、渡されたラベル)は、規模の判定から外す。
      「日本では一部の…」の「日本」のように、対象の名前を書いただけで
      スコープが上がらないようにするため。
    - 引き上げの操作(そのもの・さらには等)があれば +1、
      押し下げの操作(一部・局所等)があれば -1 する。
    """
    text = _without_names(text, exclude or [])

    level = 0
    evidence: list[str] = []

    for current_level, terms in lex.scale_levels.items():
        hits = _hits(text, terms)
        if hits and current_level >= level:
            level = current_level
            evidence.extend(hits)

    if _hits(text, lex.rhetoric["escalation"]):
        level += 1
        evidence.extend(f"引き上げ:{t}" for t in _hits(text, lex.rhetoric["escalation"]))
    if _hits(text, lex.rhetoric["localization"]):
        level -= 1
        evidence.extend(f"押し下げ:{t}" for t in _hits(text, lex.rhetoric["localization"]))

    return max(0, min(4, level)), sorted(set(evidence))


def _first_target(frames, fallback: str, default: str) -> str:
    """ラベルが既定値のままなら、フレームから取り出した最初の対象名を使う。"""
    if fallback != default:
        return fallback
    for f in frames:
        if f.role == "target":
            return f.slot
    return fallback


def analyze_self_application(
    external_text: str,
    internal_text: str,
    external_target: str = DEFAULT_EXTERNAL,
    internal_target: str = DEFAULT_INTERNAL,
    lex: Lexicon | None = None,
) -> ReflexiveAnalysis:
    """
    他者への批判基準を自己側へ再適用したときの非対称性を検出する。

    次の基準を評価する。
    - resolution_symmetry
    - accountability_symmetry
    - anti_conformity_symmetry
    - causal_scope_asymmetry
    - universalization_asymmetry

    対象名はフレームから取り出す。ラベルを渡さなかった場合は、
    取り出した対象名をそのまま説明文に使う。
    """
    lex = lex or load_lexicon()
    ext_frames = extract_frames(external_text, lex)
    int_frames = extract_frames(internal_text, lex)
    external_target = _first_target(ext_frames, external_target, DEFAULT_EXTERNAL)
    internal_target = _first_target(int_frames, internal_target, DEFAULT_INTERNAL)

    ext_names = [f.slot for f in ext_frames if f.role == "target"] + [external_target]
    int_names = [f.slot for f in int_frames if f.role == "target"] + [internal_target]

    blind_spots = []

    # 既存の基準ベース検出
    for criterion, rule in _criteria(lex).items():
        source = external_text
        if criterion == "causal_scope_asymmetry":
            # 規模の語で見る基準なので、対象の名前に含まれる「文化」「歴史」などは数えない
            source = _without_names(external_text, ext_names)
        ext_hits = _hits(source, rule["external"])
        int_hits = _hits(internal_text, rule["internal_positive"])

        if not ext_hits or not int_hits:
            continue

        ext_score = min(1.0, 0.25 + 0.12 * len(ext_hits))
        int_score = min(1.0, 0.25 + 0.12 * len(int_hits))
        score = round((ext_score + int_score) / 2, 3)

        blind_spots.append(
            SelfApplicationBlindSpot(
                criterion=criterion,
                external_target=external_target,
                internal_target=internal_target,
                external_evidence=ext_hits,
                internal_evidence=int_hits,
                asymmetry_type=rule["label"],
                score=score,
                explanation=(
                    f"{external_target}には「{rule['label']}」に関わる記述が現れる一方、"
                    f"{internal_target}では同型の問題がより局所的・肯定的に処理されている可能性がある。"
                ),
            )
        )

    # 普遍化スコープを比較する。
    ext_scope, ext_scope_evidence = _max_universalization_scope(external_text, lex, ext_names)
    int_scope, int_scope_evidence = _max_universalization_scope(internal_text, lex, int_names)
    scope_gap = ext_scope - int_scope

    # 片方の文章が空なら比べる相手がないので、非対称とは言わない
    comparable = bool(external_text.strip() and internal_text.strip())
    # 実際に到達した階層の呼び名を使う(社会レベルを「文明・人類」とは言わない)
    scope_label = lex.scale_labels.get(ext_scope, "より上位の")

    if comparable and scope_gap >= 2:
        score = round(min(1.0, 0.45 + 0.15 * scope_gap), 3)

        blind_spots.append(
            SelfApplicationBlindSpot(
                criterion="universalization_asymmetry",
                external_target=external_target,
                internal_target=internal_target,
                external_evidence=ext_scope_evidence,
                internal_evidence=int_scope_evidence,
                asymmetry_type="普遍化スコープの非対称",
                score=score,
                explanation=(
                    f"{external_target}の局所事例は{scope_label}レベルへ一般化される一方、"
                    f"{internal_target}の問題は相対的に低い階層へ留められている。"
                    f"外部スコープ={ext_scope}, 内部スコープ={int_scope}。"
                ),
                universalization_scope=scope_gap,
            )
        )

    relational = []
    if lex.relational_rules:
        from .frames import contextual_frames

        def unquoted(text):
            return "\n".join(row["text"] for row in contextual_frames(text) if not row["quoted"])

        relational = list(relational_spots(unquoted(external_text), unquoted(internal_text),
                                           external_target, internal_target, lex))
    standards = list(compare_standards(external_text, internal_text)) if lex.relational_rules else []
    for pair in standards:
        a, b = pair["evidence"]
        relational.append(SelfApplicationBlindSpot(
            criterion="same_action_standard", external_target=external_target,
            internal_target=internal_target, external_evidence=[a], internal_evidence=[b],
            asymmetry_type="同一行為への基準の違い", score=0.37,
            explanation=f"「{pair['action']}」の扱いが「{a}」と「{b}」で異なる可能性がある。"))
    blind_spots.extend(relational)

    diagnostics = {
        "external_scope": ext_scope,
        "internal_scope": int_scope,
        "lexicon": lex.name,
        "external_rhetoric": rhetoric_profile(external_text, lex),
        "internal_rhetoric": rhetoric_profile(internal_text, lex),
    }

    if lex.relational_rules:
        diagnostics["standards"] = standards

    if not blind_spots:
        return ReflexiveAnalysis(
            blind_spots=[],
            self_application_score=0.0,
            recursive_truth_saying="明確な自己適用上の非対称性は検出されなかった。",
            external_frames=ext_frames,
            internal_frames=int_frames,
            diagnostics=diagnostics,
        )

    avg = round(sum(x.score for x in blind_spots) / len(blind_spots), 3)

    universal = [x for x in blind_spots if x.criterion == "universalization_asymmetry"]

    if relational:
        recursive_truth = " ".join(spot.explanation for spot in relational)
    elif universal:
        recursive_truth = (
            f"あなたは、{external_target}の局所的な問題を{scope_label}レベルまで一般化する一方、"
            f"{internal_target}の同型問題はそこまで普遍化していない可能性がある。"
        )
    else:
        recursive_truth = (
            f"あなたは、{external_target}に向けた批判基準を、"
            f"{internal_target}には同じ解像度で適用していない可能性がある。"
        )

    return ReflexiveAnalysis(
        blind_spots=blind_spots,
        self_application_score=avg,
        recursive_truth_saying=recursive_truth,
        external_frames=ext_frames,
        internal_frames=int_frames,
        diagnostics=diagnostics,
    )


# 同じ行為への義務・免除、禁止・許可を動詞句の一致で照合する。
_MODAL = re.compile(
    r"(?P<action>[一-龥ァ-ヶー]{1,16})(?P<form>しなければならない|すべきだ?|が義務|"
    r"する必要はない|しなくて(?:も)?いい|は禁止|してはいけない|しても(?:よい|いい)|が許される)"
)
_FORMS = {
    "required": ("しなければならない", "すべき", "すべきだ", "が義務"),
    "exempt": ("する必要はない", "しなくていい", "しなくてもいい"),
    "forbidden": ("は禁止", "してはいけない"),
    "allowed": ("してもよい", "してもいい", "が許される"),
}


def _standards(text):
    from .frames import contextual_frames

    for row in contextual_frames(text):
        if row["quoted"]:
            continue
        for hit in _MODAL.finditer(row["text"]):
            if re.match(r"ではない|とは限らない|とは思わない|わけではない", row["text"][hit.end():]):
                continue
            mode = next(k for k, forms in _FORMS.items() if hit["form"] in forms)
            yield hit["action"], mode, row["text"]


def compare_standards(external, internal):
    outside, inside = list(_standards(external)), list(_standards(internal))
    for action in sorted({a for a, _, _ in outside} & {a for a, _, _ in inside}):
        left = {m: t for a, m, t in outside if a == action}
        right = {m: t for a, m, t in inside if a == action}
        if len(left) != 1 or len(right) != 1:
            continue
        if set(left) | set(right) in ({"required", "exempt"}, {"forbidden", "allowed"}):
            yield dict(action=action, external=next(iter(left)), internal=next(iter(right)),
                       evidence=[*left.values(), *right.values()])
