from __future__ import annotations

import re

from .lexicons import Lexicon, load_lexicon
from .models import FrameHit
from .text import split_sentences


# 文の骨組み(フレーム)。slot に入る語の意味は判定しない。
# 語の役割は、その語がどの位置に置かれているかだけで決める。
_SLOT = r"(?P<slot>[^、。，\s「」『』]{1,20}?)"

FRAMES = (
    # 「Xの問題は」「Xのこの問題は」
    (re.compile(_SLOT + r"の(?:この)?問題(?:は|が)"), "target"),
    # 「Xでは」「Xには」
    (re.compile(_SLOT + r"(?:では|には)"), "target"),
    # 文頭の主題「Xは」
    # (「では」「には」の「は」は拾わない)
    (re.compile(r"^(?:一方で|しかし|また|そして)?" + _SLOT + r"(?<![でに])は"), "target"),
    # 「Xに起因」「Xと関係している」など、原因を置く位置
    (re.compile(_SLOT + r"(?:に起因|に根ざ|に由来|と関係し|と関係す|のせい|が原因|に帰着)"), "cause"),
)

# slot の先頭に付いた接続語と、末尾の「の問題」は取り除く
_LEADING = re.compile(r"^(?:さらには|ひいては|一方で|しかし|また|そして)")
_TRAILING = re.compile(r"の(?:この)?問題$")

# 「さらには」「ひいては」を「さら＋には」のように誤って切らないよう、
# フレーム照合の前に読点へ置き換える
_CONNECTIVES = re.compile(r"さらには|ひいては")


def _layers_in(sentence: str, lex: Lexicon) -> list[str]:
    return [layer for layer, terms in lex.rhetoric.items() if any(t in sentence for t in terms)]


def extract_frames(text: str, lex: Lexicon | None = None) -> list[FrameHit]:
    """文章からフレームに当てはまる語と、その文に現れた修辞の層を取り出す。

    辞書パックに TARGET_STOPWORDS があれば、その語は対象名にしない。
    """
    lex = lex or load_lexicon()
    hits: list[FrameHit] = []
    for i, sentence in enumerate(split_sentences(text)):
        layers = _layers_in(sentence, lex)
        seen = set()
        for pattern, role in FRAMES:
            m = pattern.search(_CONNECTIVES.sub("、", sentence))
            if not m:
                continue
            slot = _TRAILING.sub("", _LEADING.sub("", m.group("slot")))
            if not slot or slot in lex.target_stopwords or (role, slot) in seen:
                continue
            seen.add((role, slot))
            hits.append(FrameHit(i, sentence, role, slot, layers))
    return hits


def rhetoric_profile(text: str, lex: Lexicon | None = None) -> dict[str, list[str]]:
    """修辞の層ごとに、文章中に現れた語を返す。"""
    lex = lex or load_lexicon()
    return {
        layer: [t for t in terms if t in text]
        for layer, terms in lex.rhetoric.items()
    }


# 文脈解析専用。明示された短い主語・所有者・相手に限定する。
_NOUN = r"[一-龥々ァ-ヶーA-Za-z]{1,18}(?:たち|ら)?"
_SUBJECT = re.compile(rf"^(?:しかし|だが|一方で|ただ)?(?P<actor>{_NOUN})(?:は|が)(?!ない)")
_PERSON = re.compile(rf"(?P<person>{_NOUN})(?:の|には|に|から)")
_QUOTE = re.compile(r'「[^」]*」|『[^』]*』|“[^”]*”|"[^"]*"')
_NEGATED = re.compile(
    r"(?:求め|望ん|重視し|支持し|尊重し|優先し|認め|奪っ|制限し|強制し|許可し|"
    r"禁止し|要求し|必要とし|賛成し|反対し|裏切っ|無視し|決め)"
    r"(?:て|で)?(?:いない|いません|ない|ません|なかった|ませんでした)"
    r"|(?:求め|望ま|奪わ|認め|許さ|選ば|決め|思わ)(?:ない|なかった)"
    r"|(?:が|は|では|じゃ)(?:不要|必要ない|重要ではない|大切ではない|ない)"
    r"|(?:決めなかった|しなかった|しない|しません|わけではない|とは思わない|とは限らない|たくない|つもりはない)"
)
# 語そのものに否定が含まれる希望表現。
_LEXICAL_NEGATIVE = re.compile(r"干渉されたくない|馬鹿にされたくない|負けたくない|離れたくない|無理をしたくない|先を越されたくない")
_SELF = {"私", "僕", "俺", "私たち", "自分", "我々"}


def contextual_frames(text, speaker=None, topics=()):
    """原文位置を保ち、引用と地の文を分ける。省略主語は推定しない。"""
    records = []

    def add(fragment, offset, quoted):
        for match in re.finditer(r"[^。！？!?、，\n]+", fragment):
            clause = match.group().strip()
            if not clause:
                continue
            start = offset + match.start() + len(match.group()) - len(match.group().lstrip())
            subject = _SUBJECT.match(clause)
            if subject and subject["actor"] in topics:
                subject = None
            actor = subject["actor"] if subject else None
            rest = clause[subject.end():] if subject else clause
            person = _PERSON.match(rest)
            affected = person["person"] if person else None
            negative = bool(_NEGATED.search(_LEXICAL_NEGATIVE.sub("", rest)))
            if re.search(r"(?:を|が)奪われ", rest):
                # 「私は彼に自由を奪われた」
                actor, affected = affected, actor
            belongs = actor is None or actor == speaker or (speaker is None and actor in _SELF)
            records.append(dict(text=clause, start=start, end=start + len(clause),
                                actor=actor, affected=affected, quoted=quoted,
                                negated=negative, selected=belongs and not quoted and not negative))

    pos = 0
    for quote in _QUOTE.finditer(text):
        add(text[pos:quote.start()], pos, False)
        add(quote.group()[1:-1], quote.start() + 1, True)
        pos = quote.end()
    add(text[pos:], pos, False)
    return records
