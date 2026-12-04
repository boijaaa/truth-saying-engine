import pytest

from truth_saying import TruthSayingEngine
from truth_saying.lexicons import PACKS, load_lexicon


TEXT = '''
私たちは事実と論理を重視し、誤りがあれば対話によって訂正すると公言している。
しかし実際には、権力への忖度と恐怖から議論を拒否し、記録を曖昧なまま放置している。
'''


@pytest.mark.parametrize("name", PACKS)
def test_each_pack_loads_and_analyzes(name):
    r = TruthSayingEngine(lexicon=name).analyze(TEXT)

    assert r.diagnostics["lexicon"] == name
    assert r.protected_values
    assert r.violations
    # ラベル名はそのパック自身の辞書から来ている
    assert set(r.protected_values) <= set(load_lexicon(name).protected_values)


@pytest.mark.parametrize("name", PACKS)
def test_each_pack_runs_reflexive(name):
    r = TruthSayingEngine(lexicon=name).analyze_reflexive(
        "相手は対象を単純化し、神格化している。",
        "自分たちの社会は実直で、秩序を堅持している。",
    )

    assert r.diagnostics["lexicon"] == name


def test_unknown_pack_is_rejected():
    with pytest.raises(ValueError):
        TruthSayingEngine(lexicon="unknown")


def test_missing_parts_stay_empty():
    # Gemini パックには修辞の層がないので、空のまま(借りてこない)
    gemini = load_lexicon("gemini_4_hydrogen")

    assert all(terms == () for terms in gemini.rhetoric.values())
    assert gemini.targets == {}
