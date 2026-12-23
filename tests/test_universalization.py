from truth_saying import TruthSayingEngine


def test_universalization_asymmetry():
    external = '''
    欧米社会のこの問題は、キリスト教や宗教、歴史的な思想、
    さらには文明や人類社会の構造そのものと関係している。
    '''

    internal = '''
    日本では一部の大学や雑誌、行政組織に局所的な問題がある。
    '''

    result = TruthSayingEngine().analyze_reflexive(
        external,
        internal,
        external_target="欧米",
        internal_target="日本",
    )

    criteria = {x.criterion for x in result.blind_spots}

    assert "universalization_asymmetry" in criteria
    assert "文明・人類レベル" in result.recursive_truth_saying


CIVILIZATION = "ザルツの問題は、文明そのものの問題である。"


def _criteria(r):
    return {x.criterion for x in r.blind_spots}


def test_empty_side_is_not_compared():
    r = TruthSayingEngine().analyze_reflexive(CIVILIZATION, "  \n")

    assert r.blind_spots == []


def test_statement_names_the_scope_actually_reached():
    # 社会レベルまでしか一般化していないのに「文明・人類」と言わない
    r = TruthSayingEngine().analyze_reflexive(
        "ザルツの問題は、社会や国家の問題である。",
        "モルンでは一人の教授に問題がある。",
    )

    assert r.diagnostics["external_scope"] == 2
    assert "社会・国家レベル" in r.recursive_truth_saying
    assert "文明" not in r.recursive_truth_saying + r.blind_spots[0].explanation


def test_explicit_label_does_not_raise_scope():
    r = TruthSayingEngine().analyze_reflexive(
        CIVILIZATION,
        "一部の人がモルン人類社会を批判した。",
        internal_target="モルン人類社会",
    )

    assert r.diagnostics["internal_scope"] == 0
    assert "universalization_asymmetry" in _criteria(r)


def test_target_name_is_not_causal_scope_evidence():
    r = TruthSayingEngine().analyze_reflexive(
        "ザルツ文化庁の問題は、書類の遅れである。",
        "モルンでは一部に遅れがある。",
    )

    assert "causal_scope_asymmetry" not in _criteria(r)
