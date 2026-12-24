import pytest

from truth_saying import TruthSayingEngine
from truth_saying.lexicons import gpt_6_3_relational as pack

engine = TruthSayingEngine(lexicon="gpt_6_3_relational")


def test_layers():
    assert len(pack.TERM_LAYERS) == 28
    for key, layers in pack.TERM_LAYERS.items():
        assert all(layers.values())
        assert set(sum(layers.values(), ())) == set((pack.PROTECTED_VALUES | pack.VIOLATIONS)[key])
    for term in ("親族", "血縁", "親戚"):
        assert engine.analyze(term).target == "family"
    assert "一族" not in pack.TARGETS["family"][1]


@pytest.mark.parametrize("left,right", [
    ("自由", "会いたい"), ("対等", "許してほしい"), ("仕事を優先", "そばにいて"),
    ("自然体", "認められたい"), ("主導権", "支え合う"), ("安心", "自分で決めたい"),
])
def test_contrast(left, right):
    for a, b in [(left, right), (right, left)]:
        assert not engine.analyze(a + "と" + b).diagnostics["value_conflicts"]
        for sep in ("。しかし、", "けれど", "。\nそれでも"):
            item, = engine.analyze(a + sep + b).diagnostics["value_conflicts"]
            assert item["hits"][0][0] in a and item["hits"][1][0] in b


@pytest.mark.parametrize("axis,a,b", [
    ("freedom", "許可を取れ", "自分で決める"),
    ("loyalty", "裏切りは許さない", "裏切ってもいい"),
    ("acceptance", "失敗は許さない", "失敗を許して"),
    ("transparency", "情報公開を求める", "公開しなくていい"),
    ("dependence", "自力でやれ", "助けてほしい"),
    ("purpose", "予定を変更しろ", "仕事を優先"),
    ("dignity", "侮辱してもいい", "尊重されたい"),
])
def test_standards(axis, a, b):
    result = engine.analyze_reflexive(a, b, "他部署", "自部署")
    spot, = result.blind_spots
    assert spot.criterion == "relational_" + axis
    assert a in result.recursive_truth_saying and b in result.recursive_truth_saying
    assert not engine.analyze_reflexive(a, a).blind_spots
    assert not engine.analyze_reflexive(b, b).blind_spots


def test_timeline():
    r = engine.analyze_timeline([("初期", "自由。自由。"), ("後期", "自由と自律。安心。"),
                                 ("欠測", ""), ("復帰", "安心。")])
    assert r["changes"][0]["delta"] == {"autonomy": -0.5, "security": 0.5}
    assert r["periods"][1]["evidence"][0]["hits"]["autonomy"] == ["自由", "自律"]
    assert all(x["delta"] is None for x in r["changes"][1:])
    assert engine.analyze_timeline([]) == {"periods": [], "changes": []}
    with pytest.raises(ValueError):
        engine.analyze_timeline([("春", ""), ("春", "")])


def test_context_limits():
    assert not engine.analyze("自由。明日は休み。しかし会いたい。").diagnostics["value_conflicts"]
    assert not engine.analyze_reflexive("許可を取れ", "助けてほしい").blind_spots
    for name in ("claude_opus_5_5", "gemini_4_hydrogen"):
        old = TruthSayingEngine(lexicon=name)
        assert "value_conflicts" not in old.analyze("自由だが、会いたい").diagnostics
        assert not old.analyze_reflexive("許可を取れ", "自分で決める").blind_spots


def test_explicit_priority():
    result = engine.analyze_timeline([("春", "安心より自由を優先する。"),
                                      ("夏", "自由より安心を優先する。"),
                                      ("秋", "自由を優先しない。")])
    assert result["changes"][0]["delta"] == {}
    assert result["changes"][0]["priority_change"] == {"before": ["autonomy"], "after": ["security"]}
    assert result["changes"][1]["priority_change"] is None
