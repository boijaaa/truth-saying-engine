import pytest

from truth_saying import TruthSayingEngine
from truth_saying.text import split_sentences


@pytest.mark.parametrize("text, expected", [
    ("怒りがある。恐怖もある。", ["怒りがある。", "恐怖もある。"]),
    ("本当か！？そうだ。", ["本当か！？", "そうだ。"]),
    ("彼は「違う。」と言った。次へ。", ["彼は「違う。」と言った。", "次へ。"]),
    ("AI is new. It is a risk.", ["AI is new.", "It is a risk."]),
    ("Dr. Smith of the U.S. Senate agrees.", ["Dr. Smith of the U.S. Senate agrees."]),
    ("Version 3.5 costs 1.2 dollars.", ["Version 3.5 costs 1.2 dollars."]),
    ("歴史や、\r\n思想だ。\r\n次の文。", ["歴史や、思想だ。", "次の文。"]),
    ("歴史や、\n\u3000思想だ。", ["歴史や、思想だ。"]),
    ("", []),
])
def test_split_sentences(text, expected):
    assert split_sentences(text) == expected


def test_result_does_not_depend_on_line_breaks():
    lines = [
        "権力への忖度と恐怖がある。",
        "事実を軽視し議論を拒否した。",
        "記録を曖昧なまま放置した。",
        "悪質な弾圧である。",
    ]
    engine = TruthSayingEngine()

    a = engine.analyze("\n".join(lines))
    b = engine.analyze("".join(lines))

    assert (a.statement, a.confidence) == (b.statement, b.confidence)
