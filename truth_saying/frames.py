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
    # 「Xでは」「Xには」(「Xではない」「Xではなく」「Xではありません」は否定なので拾わない)
    (re.compile(_SLOT + r"(?:では(?!な[いくさ]|なかった|なかろ|ありませ)|には)"), "target"),
    # 文頭の主題「Xは」
    # (「では」「には」「とは」の「は」は拾わない)
    (re.compile(r"^(?:(?:一方で?|しかし|また|そして)、?)?" + _SLOT + r"(?<![でにと])は"), "target"),
    # 「Xに起因」「Xと関係している」など、原因を置く位置
    (re.compile(_SLOT + r"(?:に起因|に根ざ|に由来|と関係し|と関係す|のせい|が原因|に帰着)"), "cause"),
)

# slot の先頭に付いた接続語と、末尾の「の問題」は取り除く
_LEADING = re.compile(r"^(?:さらには|ひいては|一方で?|しかし|また|そして)")
_TRAILING = re.compile(r"の(?:この)?問題$")

# slot の前に別の主題が残っているとき(「欧米は日本では」の「欧米は」)に取り除く。
# 「いろは」のような語の一部を切らないよう、「は」の直前の文字で絞る
_TOPIC_PREFIX = re.compile(r"^.*(?:ではなく|(?:(?<=[^ぁ-ん])|(?<=[れでに]))は(?!な[いく]))")

# 「この問題は」の「こ」など、指示語の切れ端。対象名にはならない
_FRAGMENTS = {"こ", "そ", "あ", "ど"}

# 「さらには」「ひいては」を「さら＋には」のように誤って切らないよう、
# フレーム照合の前に読点へ置き換える
_CONNECTIVES = re.compile(r"さらには|ひいては|あるいは|もしくは|または|^実は")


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
        # 文頭の接続語は読点も残さず消す(残すと文頭の主題「Xは」に当たらなくなる)
        body = _CONNECTIVES.sub("、", sentence).lstrip("、")
        found = []
        seen = set()
        for rank, (pattern, role) in enumerate(FRAMES):
            m = pattern.search(body)
            if not m:
                continue
            slot = _LEADING.sub("", _TOPIC_PREFIX.sub("", m.group("slot")))
            slot = _TRAILING.sub("", slot)
            if not slot or slot in _FRAGMENTS or slot in lex.target_stopwords or (role, slot) in seen:
                continue
            seen.add((role, slot))
            found.append(((rank > 0, m.end("slot")), FrameHit(i, sentence, role, slot, layers)))
        # 「Xの問題は」を最優先にする(「日本では、欧米の問題は」なら欧米が先)。
        # 残りは文中に現れた順に返す(「欧米は日本では」なら欧米が先)
        hits.extend(hit for _, hit in sorted(found, key=lambda x: x[0]))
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
# 「今回は」「結果は」のように、「は」「が」が付いても人を指さない語。完全一致だけで使う。
# 会社、世間、家族など、人の集まりとして動く語は入れない。
_NOT_PERSON = frozenset((
    # 時
    "今 今回 今度 今後 今日 今夜 今朝 今年 昨日 昨夜 明日 去年 来年 前回 次回 次 最近 最初 最後 途中 "
    "当時 当初 当日 以前 以後 以降 昔 過去 現在 将来 普段 毎日 毎回 時間 時期 場合 場面 "
    # 出来事と理由
    "結果 原因 理由 問題 事情 状況 状態 事実 現実 本当 本来 実際 内容 条件 可能性 必要 意味 影響 変化 "
    "出来事 事件 仕事 予定 約束 電話 連絡 返事 会話 話 言葉 関係 結婚 恋愛 生活 人生 環境 "
    # 気持ちと体
    "心 気 気分 気力 感情 不安 恐怖 不満 愛情 興味 記憶 頭 胸 体 身体 手 目 涙 声 息 呼吸 表情 態度"
).split())


def _within_phrase(clause, position, phrases):
    """position の文字が、辞書の決まり文句の途中にあるか。"""
    return any(m.start() < position < m.end()
               for p in phrases for m in re.finditer(re.escape(p), clause))


def contextual_frames(text, speaker=None, topics=(), phrases=()):
    """原文位置を保ち、引用と地の文を分ける。省略主語は推定しない。

    phrases は辞書の語。「仕方がなかった」のような決まり文句の中の
    「が」「は」「ない」を、主語や否定と読まないために使う。
    """
    records = []
    negative_phrases = [p for p in phrases if _NEGATED.search(p)]

    def add(fragment, offset, quoted):
        for match in re.finditer(r"[^。！？!?、，\n]+", fragment):
            clause = match.group().strip()
            if not clause:
                continue
            start = offset + match.start() + len(match.group()) - len(match.group().lstrip())
            subject, head = _SUBJECT.match(clause), 0
            while (subject and subject["actor"] in _NOT_PERSON and subject["actor"] != speaker
                   and not _within_phrase(clause, head + subject.end() - 1, phrases)):
                # 「今回は彼が悪い」は「今回は」を飛ばして、次の主語を見る。
                head += subject.end()
                subject = _SUBJECT.match(clause[head:])
            if subject and (subject["actor"] in topics
                            or _within_phrase(clause, head + subject.end() - 1, phrases)):
                subject = None
            actor = subject["actor"] if subject else None
            if actor and actor != speaker:
                # 「今回私は」のように、時の語と主語が続けて書かれた形。
                for name in _SELF | {speaker or ""}:
                    if name and actor.endswith(name) and actor[:-len(name)] in _NOT_PERSON:
                        actor = name
            rest = clause[head + subject.end():] if subject else clause[head:]
            person = _PERSON.match(rest)
            affected = person["person"] if person else None
            plain = _LEXICAL_NEGATIVE.sub("", rest if subject else clause)
            for phrase in negative_phrases:
                plain = plain.replace(phrase, "")
            negative = bool(_NEGATED.search(plain))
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
