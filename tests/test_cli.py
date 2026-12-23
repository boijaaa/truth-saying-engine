import sys

import pytest

from truth_saying import cli


def run(monkeypatch, path):
    monkeypatch.setattr(sys, "argv", ["truth_saying", str(path)])
    cli.main()


def test_prints_statement(monkeypatch, capsys, tmp_path):
    f = tmp_path / "a.txt"
    # BOM 付きでも同じように読める
    f.write_text("権力への忖度で事実を隠す悪質な弾圧だ。", encoding="utf-8-sig")
    run(monkeypatch, f)

    assert "confidence:" in capsys.readouterr().out


def test_missing_file_is_a_short_error(monkeypatch, capsys, tmp_path):
    with pytest.raises(SystemExit) as e:
        run(monkeypatch, tmp_path / "none.txt")

    assert e.value.code == 2
    assert "ファイルを読めません" in capsys.readouterr().err


def test_non_utf8_file_is_a_short_error(monkeypatch, capsys, tmp_path):
    f = tmp_path / "sjis.txt"
    f.write_bytes("日本語".encode("cp932"))
    with pytest.raises(SystemExit) as e:
        run(monkeypatch, f)

    assert e.value.code == 2
    assert "UTF-8" in capsys.readouterr().err
