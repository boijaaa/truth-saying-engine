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


def test_pronoun_it_is_not_information_technology():
    engine = TruthSayingEngine()

    assert not engine.analyze("It is raining and it is cold.").diagnostics["target_scores"]
    assert engine.analyze("IT業界は大きい。").target == "technology"


def test_quiet_criticism_without_negative_words_is_kept():
    # 否定的な語がなくても、価値や対象の証拠が十分なら懸念として拾う
    r = TruthSayingEngine().analyze("\n".join(["AIには透明性と説明責任と事実が必要だ。"] * 5))

    assert r.diagnostics["affect_score"] == 0
    assert r.confidence == 0.667
    assert r.statement == "あなたは、技術やAIを強い懸念の対象として見ている。"


def test_unknown_target_without_negative_words_stays_cautious():
    # 辞書にない対象は、否定的な語がない文章では 0 点として確信度に入る
    r = TruthSayingEngine().analyze("\n".join(["ザルツは事実と論理と証拠を大切にする。"] * 5))

    assert r.target == "ザルツ"
    assert r.confidence == 0.333
    assert "生成できない" in r.statement


def test_finding_a_target_does_not_lower_confidence():
    engine = TruthSayingEngine(lexicon="gemini_4_hydrogen")

    with_target = engine.analyze("ザルツ庁は嘘を隠蔽した。深刻な権力の支配だ。")
    without = engine.analyze("嘘を隠蔽した。深刻な権力の支配だ。")

    assert with_target.target == "ザルツ庁"
    assert without.target is None
    assert with_target.confidence == without.confidence
