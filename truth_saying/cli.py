from __future__ import annotations

import argparse
from pathlib import Path

from .engine import TruthSayingEngine
from .lexicons import PACKS, DEFAULT_PACK


def main():
    """単一ファイルの通常 Truth Saying を表示する。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--lexicon", choices=PACKS, default=DEFAULT_PACK)
    args = parser.parse_args()

    text = args.file.read_text(encoding="utf-8")
    r = TruthSayingEngine(lexicon=args.lexicon).analyze(text)

    print(r.statement)
    print("confidence:", r.confidence)
    for item in r.diagnostics.get("value_conflicts", []):
        print("価値の衝突候補", item["values"], item["evidence"])
    for item in r.diagnostics.get("defense_candidates", []):
        print("防衛表現候補", item["label"], item["hits"], item["sentence"])


if __name__ == "__main__":
    main()
