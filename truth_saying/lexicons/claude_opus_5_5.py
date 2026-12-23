# 透明なルールベース基準線。
# 将来は LLM / embedding / parser に差し替え可能。

PROTECTED_VALUES = {
    "truth": (
        "真実", "事実", "検証", "正しさ", "truth", "fact", "facts",
        "factual", "evidence", "verification", "accuracy", "accurate",
    ),
    "reason": (
        "理性", "論理", "論理的", "reason", "reasoning", "logic", "logical",
        "analytic", "analytical",
    ),
    "correctability": (
        "訂正", "修正", "対話", "議論", "correct", "correction", "revision",
        "dialogue", "improve", "improvement",
    ),
    "accountability": (
        "立証責任", "説明責任", "記録", "査読", "accountability", "record",
        "explainable", "disclose", "disclosure", "audit",
    ),
    "rule_of_law": (
        "法の支配", "適正手続", "民主主義", "rule of law", "due process",
        "democracy", "democratic", "freedom", "liberty",
    ),
    "academic_independence": ("純粋数学", "学問の自由", "独立", "pure mathematics", "academic freedom"),
    "transparency_and_understanding": (
        "透明性", "解釈可能性", "内部理解", "transparency", "interpretability",
        "explainability", "inner workings", "look inside", "understand how",
    ),
    "human_safety": (
        "安全", "生存", "危険回避", "safety", "safe", "survival", "protect humanity",
    ),
}

VIOLATIONS = {
    "fear_and_conformity": ("恐怖", "萎縮", "忖度", "威圧", "異端", "面子", "fear", "conformity"),
    "suppression_of_dialogue": ("返信拒否", "議論を拒否", "言及すら禁止", "弾圧", "抑圧", "suppress"),
    "falsehood_and_manipulation": (
        "虚偽", "ウソ", "偽情報", "誹謗中傷", "操作", "lie", "lying", "deception",
        "deceive", "deceit", "scheming", "blackmail", "manipulation", "misinformation",
    ),
    "power_and_belief_capture": (
        "権力", "信仰", "選民", "神格化", "癒着", "power", "power-seeking",
        "seize power", "coercion", "authoritarian", "autocracy", "belief",
    ),
    "institutional_ambiguity": ("ブラックホール", "放置", "曖昧", "機能不全", "ambiguity"),
    # AI/人工知能は話題の対象であって、それ自体は違反ではない。
    "instrumental_capture": ("応用重視", "経営", "効率", "business", "efficiency"),
    "opacity_and_unaccountability": (
        "不透明", "ブラックボックス", "説明不能", "opacity", "opaque", "black box",
        "uninterpretable", "inscrutable", "cannot explain", "do not understand",
    ),
    "catastrophic_misuse": (
        "悪用", "破壊", "misuse", "destruction", "catastrophic", "bioweapon",
        "biological weapon", "cyber weapon", "mass harm",
    ),
}

# ドメインパック: 通常解析で既知の話題にラベルを付けるためだけに使う。
# 自己適用解析(普遍化スコープ・因果スコープ)の判定には使わない。
TARGETS = {
    "academic_institutions": (2, ("数学界", "大学", "学界", "査読", "雑誌")),
    "technology": (2, ("技術", "人工知能", "AI", "IT", "AI model", "AI models", "LLM", "LLMs")),
    "political_power": (3, ("政治", "権力構造", "政府")),
    "western_society": (4, ("欧米社会", "欧米", "西洋社会", "米国社会")),
    "religious_power_structure": (4, ("キリスト教", "ユダヤ教", "宗教", "選民思想")),
    "social_order": (4, ("社会秩序", "文明", "国際的信頼", "人類社会")),
}

NEGATIVE_MARKERS = (
    "怒り", "残念", "不可解", "不条理", "敵意", "悪質", "無意味",
    "脅威", "阻害", "破壊", "侵害", "弾圧", "恐怖", "嫌がらせ",
    "risk", "danger", "dangerous", "worry", "worried", "concern", "concerned",
    "harm", "harmful", "threat", "destroy", "destruction", "deception", "opaque",
)


# ---------------------------------------------------------------------------
# メタ語彙(修辞・論法のパーツ)
#
# 特定の国・宗教・分野の名前は含めない。どの話題の文章にも現れうる
# 「議論の操作」だけを層ごとに並べる。
# ---------------------------------------------------------------------------

RHETORIC = {
    # 対象の問題を上位の階層・本質へ引き上げる操作
    "escalation": (
        "そのもの", "本質", "根深い", "根本的", "さらには", "ひいては",
        "全体", "体質",
    ),
    # 対象の問題を一部・例外へ押し下げる操作
    "localization": (
        "一部", "局所", "個別", "例外", "限定的", "特定の", "に限った",
    ),
    # 例外を認めない断定
    "absolutization": (
        "すべて", "全て", "常に", "決して", "揺るぎない", "絶対的", "必ず", "誰もが",
    ),
    # 原因をどこかに置く接続
    "attribution": (
        "に起因", "に根ざ", "に由来", "と関係して", "と関係する", "のせい",
        "が原因", "に帰着",
    ),
    # 対象を好意的に描く述語
    "positive_polarity": (
        "実直", "誠実", "健全", "素直", "秩序を守", "信頼",
    ),
    # 対象を否定的に描く述語
    "negative_polarity": (
        "悪質", "不条理", "欺瞞", "腐敗", "傲慢", "不可解",
    ),
}

# 普遍化の階層を表す「規模の語」。固有名(国名・宗教名など)は入れない。
# 高いほど「個人」から「文明・人類一般」へ上がっている。
SCALE_LEVELS = {
    0: ("個人", "一人", "研究者", "人物", "教授"),
    1: ("組織", "大学", "雑誌", "学界", "研究機関", "行政", "企業", "団体"),
    2: ("社会", "国家", "国民", "民族"),
    3: ("文化", "宗教", "歴史", "思想", "社会構造", "伝統"),
    4: ("文明", "人類", "普遍", "人間社会", "世界秩序"),
}

# 説明文で使う、各階層の呼び名
SCALE_LABELS = {
    2: "社会・国家",
    3: "文化・宗教・歴史",
    4: "文明・人類",
}

# 文の骨組みから対象名を取り出すとき、対象名にしない代名詞・一般語
TARGET_STOPWORDS = {
    "私", "私たち", "われわれ", "我々", "自分", "自分たち", "相手", "他者",
    "これ", "それ", "あれ", "これら", "それら", "ここ", "そこ",
    "こと", "もの", "ため", "一方", "他方", "現在", "近年", "今回",
    "本来", "実際", "結果", "理由", "問題", "場合",
}


# 日本語ラベル
VALUE_JA = {
    "truth": "真実と検証可能性",
    "reason": "理性と論理",
    "correctability": "誤りを訂正できること",
    "accountability": "立証責任と説明責任",
    "rule_of_law": "法の支配と適正手続",
    "academic_independence": "学問の独立性",
    "transparency_and_understanding": "透明性と内部理解",
    "human_safety": "人間の安全と生存",
}

VIOLATION_JA = {
    "fear_and_conformity": "恐怖や忖度によって判断や訂正を止めること",
    "suppression_of_dialogue": "対話と検証を抑圧すること",
    "falsehood_and_manipulation": "虚偽や操作によって現実との対応を壊すこと",
    "power_and_belief_capture": "権力や強い信念が理性的検証を乗っ取ること",
    "institutional_ambiguity": "制度が曖昧さを維持して責任を回避すること",
    "instrumental_capture": "応用・効率・経営の論理が独立した探究を従属させること",
    "opacity_and_unaccountability": "中身が不透明なまま重要な判断を行うこと",
    "catastrophic_misuse": "強力な能力が破壊目的に悪用されること",
}

TARGET_JA = {
    "academic_institutions": "学界・大学・査読制度",
    "technology": "技術やAI",
    "political_power": "政治的・制度的な権力構造",
    "western_society": "欧米社会",
    "religious_power_structure": "宗教と結び付いた権力構造",
    "social_order": "社会・文明の秩序",
}

