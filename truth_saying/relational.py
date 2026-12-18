"""Evidence-based comparisons for passages supplied in one speaker's perspective."""
import re

from .models import SelfApplicationBlindSpot
from .scoring import _hits
from .text import split_sentences

_CONTRAST = re.compile(r"しかし|けれども|けれど|けど|それでも|一方で|なのに|だが|ただし|ただ、|反面|とはいえ|(?<=[いたるす])が、")


def units(text):
    for block in split_sentences(text):
        for part in re.split(r"(?<=[。！？!?])(?![」』])|(?<=[。！？!?][」』])", block):
            if part.strip():
                yield part.strip()


def value_evidence(sentences, lex):
    return [{key: hits for key, terms in lex.protected_values.items()
             if (hits := _hits(sentence, terms))} for sentence in sentences]


def conflicts(sentences, lex):
    for i, sentence in enumerate(sentences):
        start = 0
        for marker in _CONTRAST.finditer(sentence):
            left = sentence[start:marker.start()].strip("「、 ")
            j = i
            if not left and i and start == 0:
                left = _CONTRAST.split(sentences[i - 1])[-1]
                j -= 1
            start = marker.end()
            right = _CONTRAST.split(sentence[start:], maxsplit=1)[0]
            a, b = value_evidence((left, right), lex)
            for x, y in lex.value_conflicts:
                if y in a and x in b:
                    x, y = y, x
                if x in a and y in b:
                    yield {"values": [x, y], "marker": marker.group(),
                           "hits": [a[x], b[y]], "indices": [j, i],
                           "evidence": sentences[j:i + 1]}


def relational_spots(external, internal, other, own, lex):
    for key, (label, outside, inside) in lex.relational_rules.items():
        a, b = _hits(external, outside), _hits(internal, inside)
        if a and b:
            yield SelfApplicationBlindSpot(
                criterion="relational_" + key, external_target=other, internal_target=own,
                external_evidence=a, internal_evidence=b, asymmetry_type=label + "の非対称",
                score=round(min(1.0, 0.25 + 0.06 * (len(a) + len(b))), 3),
                explanation=f"{label}について、{other}への「{a[0]}」と{own}の「{b[0]}」で基準が異なる可能性がある。")


def priorities(sentences, hits):
    """Only explicit preference language, e.g. 自由より安心を優先する."""
    found = []
    for index, (sentence, terms) in enumerate(zip(sentences, hits)):
        for key, words in terms.items():
            for word in words:
                if re.search(re.escape(word) + r"(?:を最?優先(?:する|したい|した|して|します)|が最優先|を重視(?:する|したい|した|して|します)|が一番大事)(?!くない|とは限らない|わけではない)", sentence):
                    found.append(dict(value=key, hit=word, index=index, sentence=sentence))
                    break
    return found


def timeline(periods, lex):
    """Each period is (label, text). Preserve caller order and missing observations."""
    rows, changes, seen = [], [], set()
    for label, text in periods:
        if not isinstance(label, str) or not label.strip() or label in seen:
            raise ValueError("時期名には重複のない空でない文字列を指定してください")
        seen.add(label)
        sentences = list(units(text))
        hits = value_evidence(sentences, lex)
        counts = {k: sum(k in item for item in hits) for k in lex.protected_values}
        shares = {k: n / len(sentences) for k, n in counts.items()} if sentences else None
        row = dict(period=label, sentence_count=len(sentences), counts=counts, shares=shares,
                   evidence=[dict(index=i, sentence=sentences[i], hits=h)
                             for i, h in enumerate(hits) if h],
                   priorities=priorities(sentences, hits),
                   conflicts=list(conflicts(sentences, lex)))
        if rows:
            previous = rows[-1]
            before = previous["shares"]
            delta = None
            if before is not None and shares is not None:
                delta = {k: round(v - before[k], 6) for k, v in shares.items() if v != before[k]}
            a = sorted({e["value"] for e in previous["priorities"]})
            b = sorted({e["value"] for e in row["priorities"]})
            change = {"before": a, "after": b} if a and b and a != b else None
            changes.append({"from": previous["period"], "to": label, "delta": delta,
                            "priority_change": change})
        rows.append(row)
    return {"periods": rows, "changes": changes}


# 行為と表明の組み合わせ。単なる価値語の出現は表明と数えない。
_ACTIONS = {
    "autonomy": ("勝手に決め", "相談せず決定", "許可なく決定", "自由を奪", "行動を制限", "同行を強制"),
    "dignity": ("見下した", "馬鹿にした", "侮辱した", "恥をかかせ"),
    "reciprocity": ("負担を押し付け", "一方的に要求", "自分だけ免除"),
    "security": ("約束を破", "裏切った", "嘘をついた"),
}
_ENDORSE = re.compile(r"尊重|大切|守りたい|守る|重視|望む|優先|してほしい|生きてほしい|認める|求める")
_HYPOTHETICAL = re.compile(r"たら|ならば|としたら|べきでは|するな|てはいけない|された|奪われ|すべきでない|のは禁止")


def action_conflicts(records):
    """Look for nearby declarations and conflicting conduct by the same speaker."""
    recent = {}
    for i, row in enumerate(records):
        if row["quoted"] or row["negated"] or not row["selected"]:
            recent.clear()
            continue
        text = row["text"]
        if _HYPOTHETICAL.search(text):
            continue
        for value, actions in _ACTIONS.items():
            action = next((a for a in actions if a in text), None)
            if action and value in recent:
                j, earlier = recent[value]
                x, y = earlier["affected"], row["affected"]
                if i - j <= 3 and not (x and y and x != y and y != "本人"):
                    yield dict(value=value, action=action, evidence=[earlier["text"], text],
                               indices=[j, i], actor=earlier["actor"] or row["actor"])
            if value in row["values"] and _ENDORSE.search(text) and not action:
                recent[value] = i, row
