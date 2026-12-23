from __future__ import annotations

import argparse
from pathlib import Path

from .engine import TruthSayingEngine


def main():
    """単一ファイルの通常 Truth Saying を表示する。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    args = parser.parse_args()

    try:
        # utf-8-sig: BOM 付きのファイルも読めるようにする
        text = args.file.read_text(encoding="utf-8-sig")
    except OSError as e:
        parser.error(f"ファイルを読めません: {args.file}({e.strerror})")
    except UnicodeDecodeError:
        parser.error(f"UTF-8 のテキストではありません: {args.file}")

    r = TruthSayingEngine().analyze(text)

    print(r.statement)
    print("confidence:", r.confidence)


if __name__ == "__main__":
    main()
