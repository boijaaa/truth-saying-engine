from __future__ import annotations

import re


_SENTENCE_BOUNDARY = re.compile(r"(?<=[。！？!?])\s+|\n+")


def normalize_text(text: str) -> str:
    """空白を軽く正規化する。"""
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def join_wrapped_lines(text: str) -> str:
    """読点で終わる行は文の途中の折り返しとみなし、次の行とつなぐ。"""
    return re.sub(r"([、，])[ \t]*\n[ \t]*", r"\1", text)


def split_sentences(text: str) -> list[str]:
    """日本語・英語の長文を粗く文単位へ分割する。"""
    text = normalize_text(join_wrapped_lines(text))
    parts = [p.strip(" -・\t") for p in _SENTENCE_BOUNDARY.split(text)]
    return [p for p in parts if p]
