# TruthSayingEngine

A transparent, rule-based analyzer that reads a text and states, in one sentence, what the writer is angry about or concerned with — which values they see as protected, which violations they see, and toward whom. Its reflexive mode re-applies the writer's own criticism criteria to their own side, and flags asymmetries such as describing the other side at civilization-level scope while keeping one's own side's equivalent problems "local".

No LLM, no embeddings: keyword lexicons and sentence frames only, so every score can be traced back to evidence. Python 3.11+, standard library only. See [README_JA.md](README_JA.md) for details.

```sh
python -m pytest -q
python examples/reflexive_example.py
PYTHONPATH=. python -m truth_saying.cli your_text.txt
```

## Related repositories

- [Structural-Intervention-Engine](https://github.com/boijaaa/Structural-Intervention-Engine) (SIE): explores what to change next in a hand-built causal graph
