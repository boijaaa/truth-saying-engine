import pytest

from truth_saying import TruthSayingEngine
from truth_saying.frames import extract_frames


def test_unknown_names_are_extracted_by_position():
    # 辞書にない架空の名前でも、文の骨組みから対象として取り出せる
    frames = extract_frames("ザルツ共和国の問題は、歴史や思想、さらには文明そのものの問題である。")
    targets = [f.slot for f in frames if f.role == "target"]

    assert targets == ["ザルツ共和国"]
    assert "escalation" in frames[0].layers


def test_unknown_names_get_universalization_asymmetry():
    external = "ザルツ共和国の問題は、歴史や思想、さらには文明そのものの問題である。"
    internal = "モルン連邦では一部の組織に局所的な問題がある。"

    r = TruthSayingEngine().analyze_reflexive(external, internal)

    criteria = {x.criterion for x in r.blind_spots}
    assert "universalization_asymmetry" in criteria
    # ラベルを渡さなければ、取り出した名前がそのまま使われる
    assert "ザルツ共和国" in r.recursive_truth_saying
    assert "モルン連邦" in r.recursive_truth_saying


def test_target_name_alone_does_not_raise_scope():
    # 対象の名前に「社会」が含まれていても、それだけでは普遍化と見なさない
    internal = "モルン社会では一部の組織に局所的な問題がある。"

    r = TruthSayingEngine().analyze_reflexive("", internal)

    assert r.diagnostics["internal_scope"] <= 1


def test_same_rhetoric_both_sides_is_symmetric():
    # 両側に同じ書き方をすれば、普遍化の非対称は出ない
    a = "ザルツ共和国の問題は、文明そのものの問題である。"
    b = "モルン連邦の問題は、文明そのものの問題である。"

    r = TruthSayingEngine().analyze_reflexive(a, b)

    assert "universalization_asymmetry" not in {x.criterion for x in r.blind_spots}


def test_connective_is_not_a_target():
    frames = extract_frames("歴史や思想、さらには文明そのものと関係している。")

    assert all(f.slot != "さら" for f in frames)


@pytest.mark.parametrize("text, expected", [
    # 指示語の切れ端「こ」「そ」を対象にしない
    ("この問題は深刻だ。", []),
    ("しかしその問題は大きい。", []),
    # 接続語の後に読点があっても主題を拾う
    ("しかし、ザルツは傲慢だ。", ["ザルツ"]),
    ("実はザルツは強い。", ["ザルツ"]),
    # 否定の「ではない」を場所の「では」と間違えない
    ("ザルツは民主主義ではない。", ["ザルツ"]),
    ("ザルツではなくモルンは強い。", ["モルン"]),
    # 主題と場所を一つの名前にくっつけず、文中の順に返す
    ("ザルツは日本では評価されない。", ["ザルツ", "日本"]),
    # 「Xの問題は」が、場所の「では」より優先される
    ("日本では、欧米の問題は深刻だ。", ["欧米", "日本"]),
    # 代名詞は対象名にしない
    ("私たちは違う。", []),
    ("これは嘘だ。", []),
    ("ザルツとは違う。", []),
    # 正しい名前は壊さない
    ("霞が関では忖度がある。", ["霞が関"]),
    ("日本ではなかなか進まない。", ["日本"]),
])
def test_target_extraction(text, expected):
    assert [f.slot for f in extract_frames(text) if f.role == "target"] == expected


def test_cause_does_not_include_the_topic():
    frames = extract_frames("この混乱は宗教に起因する。")

    assert [f.slot for f in frames if f.role == "cause"] == ["宗教"]
