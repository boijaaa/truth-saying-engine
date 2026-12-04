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
