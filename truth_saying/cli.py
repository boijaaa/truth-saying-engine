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
    parser.add_argument("--context", action="store_true", help="文脈と行為の候補を表示")
    parser.add_argument("--speaker", help="分析する主体名（文脈解析を有効化）")
    parser.add_argument("--compare", action="store_true", help="全辞書の一致語を比較")
    args = parser.parse_args()

    try:
        # utf-8-sig: BOM 付きのファイルも読めるようにする
        text = args.file.read_text(encoding="utf-8-sig")
    except OSError as e:
        parser.error(f"ファイルを読めません: {args.file}({e.strerror})")
    except UnicodeDecodeError:
        parser.error(f"UTF-8 のテキストではありません: {args.file}")

    engine = TruthSayingEngine(lexicon=args.lexicon)
    if args.compare:
        comparison = engine.compare_packs(text, args.speaker)
        for key in ("shared", "unique"):
            print(key, comparison[key])
    if args.context or args.speaker or args.compare:
        r = engine.analyze_context(text, args.speaker)
        for item in r.diagnostics["clauses"]:
            print("節", item)
        for item in r.diagnostics.get("action_conflicts", []):
            print("表明と行為の不一致候補", item)
    else:
        r = engine.analyze(text)

    print(r.statement)
    print("confidence:", r.confidence)
    for item in r.diagnostics.get("value_conflicts", []):
        print("価値の衝突候補", item["values"], item["evidence"])
    for item in r.diagnostics.get("defense_candidates", []):
        print("防衛表現候補", item["label"], item["hits"], item["sentence"])


if __name__ == "__main__":
    main()
