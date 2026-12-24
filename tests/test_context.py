import pytest

from truth_saying import TruthSayingEngine
from truth_saying.evaluation import evaluate
from truth_saying.lexicons import PACKS

PACK = "gpt_6_3_relational"
engine = TruthSayingEngine(lexicon=PACK)


@pytest.mark.parametrize("text,expected", [
    ("私は自由を求めている。", True), ("私は自由を求めていない。", False),
    ("彼は自由を求めている。", False), ("自由が大切だ。", True),
    ("彼は「私は自由を求める」と言った。", False),
    ("私には干渉されたくない。", True), ("私は自由を重視しない。", False),
    ("自由を求めていない。私は自由を望む。", True),
])
def test_speaker(text, expected):
    result = engine.analyze_context(text)
    assert ("autonomy" in result.protected_values) == expected
    for clause in result.diagnostics["clauses"]:
        assert text[clause["start"]:clause["end"]] == clause["text"]


@pytest.mark.parametrize("text", ["彼は私の自由を奪った。", "私は彼に自由を奪われた。"])
def test_actor(text):
    row, = engine.analyze_context(text).diagnostics["clauses"]
    assert (row["actor"], row["affected"]) == ("彼", "私")
    assert "deprivation" in row["violations"]
    assert not row["selected"]


def test_action():
    def find(text):
        return engine.analyze_context(text, "部長").diagnostics["action_conflicts"]
    first = "部長は社員の自由を尊重する。"
    assert find(first + "本人に相談せず決定した。")[0]["value"] == "autonomy"
    assert not find(first + "課長が勝手に決めた。")
    assert not find(first + "部長は勝手に決めなかった。")
    assert not find(first + "部長は顧客の行動を制限した。")
    assert not find(first + "「勝手に決めた」と発言した。")
    assert not find("自由。勝手に決めた。")


@pytest.mark.parametrize("a,b,expected", [
    ("申請すべきだ", "申請しなくていい", True),
    ("投稿してもいい", "投稿は禁止", True),
    ("申請すべきだ", "報告しなくていい", False),
    ("申請すべきだ", "申請すべきだ", False),
    ("「申請すべきだ」", "申請しなくていい", False),
    ("申請すべきではない", "申請しなくていい", False),
])
def test_standards(a, b, expected):
    r = engine.analyze_reflexive(a, b)
    assert bool(r.diagnostics["standards"]) == expected


def test_compare():
    r = engine.compare_packs("私は自由と事実を重視する。")
    assert set(r["results"]) == set(PACKS)
    assert "自由" in r["shared"] and "事実" in r["shared"]
    assert not engine.compare_packs("「自由」")["shared"]


def test_evaluation():
    report = evaluate([("自由", ["autonomy"]), ("自由", []), ("雨", ["autonomy"]),
                       ("雨", [])], PACK, ["autonomy"])
    assert report["tp"] == report["fp"] == report["tn"] == report["fn"] == 1
    assert report["f1"] == report["false_positive_rate"] == 0.5
    assert len(report["errors"]) == 2
    assert evaluate([], PACK, ["autonomy"])["precision"] is None
    with pytest.raises(ValueError):
        evaluate([], PACK, ["typo"])


def test_direct_quote_not_a_demand():
    assert not engine.analyze_reflexive("「全て報告」と聞いた", "秘密にしたい").blind_spots


def _words(lex):
    for groups in (lex.protected_values, lex.violations):
        for terms in groups.values():
            yield from terms
    for _, terms in lex.defense_patterns.values():
        yield from terms


@pytest.mark.parametrize("pack", PACKS)
def test_every_word_survives_context(pack):
    """辞書の語が、それだけの文で主語や否定と読まれて外れないこと。"""
    e = TruthSayingEngine(lexicon=pack)
    dropped = [w for w in _words(e.lex)
               if not e.analyze_context(w + "。").diagnostics["clauses"][0]["selected"]]
    assert not dropped


@pytest.mark.parametrize("text,selected", [
    ("仕方がなかった。", True), ("しかし仕方がなかった。", True), ("私は仕方がなかった。", True),
    ("拒否権がない。", True), ("面子が立たない。", True),
    ("彼は仕方がなかった。", False),                # 別の人の話
    ("「仕方がなかった」と言われた。", False),      # 引用
    ("仕方がなかったわけではない。", False),        # 決まり文句ごと否定
    ("自由がない。", False),                        # 決まり文句ではない否定
])
def test_set_phrase(text, selected):
    row = engine.analyze_context(text).diagnostics["clauses"][0]
    assert row["selected"] == selected


def test_set_phrase_reaches_defense_candidates():
    r = engine.analyze_context("会いたい。仕方がなかった。考えないようにした。")
    assert [c["pattern"] for c in r.diagnostics["defense_candidates"]] == ["rationalization", "suppression"]


@pytest.mark.parametrize("text,actor,selected", [
    ("今回は仕方がなかった。", None, True), ("結果は仕方がない。", None, True),
    ("今回は彼が自由を奪った。", "彼", False),      # 次の主語を見る
    ("今回は私が自由を選ぶ。", "私", True), ("今回私は自由を求める。", "私", True),
    ("今日彼は自由を求める。", "今日彼", False),
    ("今日子は自由を求める。", "今日子", False),    # 人の名前は時の語と混同しない
    ("不安が消えない。", None, True), ("今は自由は不要。", None, False),
    ("会社は自由を認めた。", "会社", False),        # 人の集まりは今までどおり
    ("今回は彼の自由だ。", None, True),
])
def test_not_person(text, actor, selected):
    row = engine.analyze_context(text).diagnostics["clauses"][0]
    assert (row["actor"], row["selected"]) == (actor, selected)


def test_not_person_can_be_named_as_speaker():
    row = engine.analyze_context("声は自由を求める。", "声").diagnostics["clauses"][0]
    assert row["actor"] == "声" and row["selected"]
