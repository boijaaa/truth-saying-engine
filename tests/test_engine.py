from truth_saying import TruthSayingEngine


def test_normal_analysis():
    text = '''
    私たちは事実と論理を重視し、誤りがあれば対話によって訂正すると公言している。
    しかし実際には、権力への忖度と恐怖から議論を拒否し、記録を曖昧なまま放置している。
    '''

    r = TruthSayingEngine().analyze(text)

    assert r.statement
    assert r.protected_values
    assert r.violations


def test_reflexive_analysis():
    external = '''
    相手は対象を単純化し、神格化し、実態と乖離した一般化を行っている。
    権威への忖度によって対話も止めている。
    '''

    internal = '''
    自分たちの社会は実直で、揺るぎない秩序を素直に堅持している。
    '''

    r = TruthSayingEngine().analyze_reflexive(
        external,
        internal,
        "外部社会",
        "自己側社会",
    )

    assert r.self_application_score > 0
    assert r.blind_spots


def test_ascii_terms_use_word_boundaries():
    text = "Training interpretability remains important."

    r = TruthSayingEngine().analyze(text)

    assert "technology" not in r.diagnostics["target_scores"]
    assert "instrumental_capture" not in r.diagnostics["violation_scores"]


def test_ai_is_a_target_not_automatically_a_violation():
    text = "AI systems require transparency and evidence."

    r = TruthSayingEngine().analyze(text)

    assert "technology" in r.diagnostics["target_scores"]
    assert "instrumental_capture" not in r.diagnostics["violation_scores"]
    assert "transparency_and_understanding" in r.protected_values


def test_long_neutral_ai_text_does_not_force_anger():
    text = " ".join(["AI is a technology."] * 100)

    r = TruthSayingEngine().analyze(text)

    assert r.affect == "concern"
    assert not r.violations


def test_english_interpretability_signals():
    text = (
        "AI models are opaque and we do not understand their inner workings. "
        "Interpretability and transparency could improve safety and reveal deception."
    )

    r = TruthSayingEngine().analyze(text)

    assert r.protected_values[0] == "transparency_and_understanding"
    assert "opacity_and_unaccountability" in r.violations
    assert r.target == "technology"
