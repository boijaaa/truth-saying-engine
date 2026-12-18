"""Evaluate user-labelled examples with a declared set of labels per pack."""
from .engine import TruthSayingEngine


def evaluate(cases, lexicon, labels, kind="values"):
    """cases: iterable of (text, expected_labels). Metrics are micro-averaged."""
    engine = TruthSayingEngine(lexicon=lexicon)
    scores = {"values": ("protected_scores", engine.lex.protected_values),
              "violations": ("violation_scores", engine.lex.violations)}
    if kind not in scores:
        raise ValueError("kind must be values or violations")
    field, mapping = scores[kind]
    labels = set(labels)
    if not labels or labels - mapping.keys():
        raise ValueError("Specify a nonempty set of known labels")
    tp = fp = tn = fn = n = 0
    errors = []
    for text, expected in cases:
        expected = set(expected)
        if expected - labels:
            raise ValueError("Expected labels must be in the evaluation set")
        actual = labels.intersection(engine.analyze_context(text).diagnostics[field])
        tp += len(actual & expected)
        fp += len(actual - expected)
        fn += len(expected - actual)
        tn += len(labels - actual - expected)
        if actual != expected:
            errors.append(dict(index=n, text=text, extra=sorted(actual - expected),
                               missed=sorted(expected - actual)))
        n += 1

    def ratio(a, b):
        return a / b if b else None

    return dict(lexicon=lexicon, kind=kind, labels=sorted(labels), cases=n,
                tp=tp, fp=fp, tn=tn, fn=fn, precision=ratio(tp, tp + fp),
                recall=ratio(tp, tp + fn), f1=ratio(2 * tp, 2 * tp + fp + fn),
                false_positive_rate=ratio(fp, fp + tn), errors=errors)
