from __future__ import annotations

import re


# 文末記号に続く記号や閉じ括弧の手前では切らない(「！？」「。」」など)
_NOT_CLOSING = r"(?![。！？!?」』）)”\"'])"

_SENTENCE_BOUNDARY = re.compile(
    r"\n+"
    # 空白をはさむ文末
    r"|(?<=[。！？!?])\s+"
    # 日本語の文末は、空白や改行がなくても文の境目になる
    r"|(?<=[。！？])" + _NOT_CLOSING +
    # 英語のピリオド。次が大文字などで始まるときだけ切り、敬称・頭文字・U.S. などは除く
    r"|(?<=\.)(?<!\bDr\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bMrs\.)(?<!\bProf\.)(?<!\bvs\.)"
    r"(?<!\b[A-Z]\.)(?<!\b[a-z]\.[a-z]\.)\s+(?=[A-Z\"'“‘(ぁ-んァ-ヶ一-龠])"
)


def normalize_text(text: str) -> str:
    """改行コードと空白を軽く正規化する。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\ufeff", "")
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def join_wrapped_lines(text: str) -> str:
    """読点で終わる行は文の途中の折り返しとみなし、次の行とつなぐ。"""
    return re.sub(r"([、，])[ \t]*\n[ \t]*", r"\1", text)


def split_sentences(text: str) -> list[str]:
    """日本語・英語の長文を粗く文単位へ分割する。"""
    text = join_wrapped_lines(normalize_text(text))
    parts = [p.strip(" -・\t") for p in _SENTENCE_BOUNDARY.split(text)]
    return [p for p in parts if p]
