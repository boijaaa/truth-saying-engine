import pytest

from truth_saying import TruthSayingEngine

PACK = "gpt_6_3_relational"


@pytest.mark.parametrize("pattern, phrase", [
    ("rationalization", "仕方がなかった"), ("denial", "どうでもいい"),
    ("devaluation", "所詮その程度"), ("projection", "相手だって同じはず"),
    ("intellectualization", "客観的に考えれば"), ("idealization", "彼だけは違う"),
    ("suppression", "考えないように"), ("compensation", "見返してやる"),
    ("repair", "埋め合わせ"),
])
def test_candidates(pattern, phrase):
    engine = TruthSayingEngine(lexicon=PACK)
    result = engine.analyze(f"帰宅した。{phrase}。眠った。")
    hits = result.diagnostics["defense_candidates"]
    assert len(hits) == 1
    assert hits[0]["pattern"] == pattern
    assert hits[0]["hits"] == [phrase]
    assert hits[0]["sentence"] == phrase + "。"
    assert result.diagnostics["affect_score"] == 0
    assert not result.violations


def test_relational():
    engine = TruthSayingEngine(lexicon=PACK)
    r = engine.analyze("恋人が勝手に決めた。私が決める。")
    assert r.target == "intimate_other"
    assert "autonomy" in r.protected_values
    assert "deprivation" in r.violations
    assert r.diagnostics["defense_candidates"] == []
    assert engine.analyze("").diagnostics["defense_candidates"] == []
    for name in ("claude_opus_5_5", "gemini_4_hydrogen"):
        old = TruthSayingEngine(lexicon=name).analyze("仕方がない。")
        assert "defense_candidates" not in old.diagnostics
