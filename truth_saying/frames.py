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
