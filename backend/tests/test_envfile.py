import os

from app.envfile import load_env_file, parse_env


def test_parse_handles_comments_quotes_blanks_and_spaces():
    text = '# comment\n\nA=1\n  B = two words \nC="quoted value"\nD=\'single\'\nE=\nbad line\n1X=no\nF=a=b\n'
    assert parse_env(text) == {"A": "1", "B": "two words", "C": "quoted value", "D": "single", "E": "", "F": "a=b"}


def test_the_file_never_overrides_a_real_environment_variable(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text("NEXUS_T_ONE=from-file\nNEXUS_T_TWO=from-file\n", encoding="utf-8")
    monkeypatch.setenv("NEXUS_T_ONE", "from-environment")
    monkeypatch.delenv("NEXUS_T_TWO", raising=False)
    assert load_env_file(f) == ["NEXUS_T_TWO"]
    assert os.environ["NEXUS_T_ONE"] == "from-environment" and os.environ["NEXUS_T_TWO"] == "from-file"
    monkeypatch.delenv("NEXUS_T_TWO", raising=False)


def test_a_missing_file_is_fine_and_a_windows_bom_is_ignored(tmp_path, monkeypatch):
    assert load_env_file(tmp_path / "nope.env") == []
    f = tmp_path / ".env"
    f.write_bytes(b"\xef\xbb\xbfNEXUS_T_BOM=ok\r\n")                     # Notepad on Windows can save a BOM and CRLF
    monkeypatch.delenv("NEXUS_T_BOM", raising=False)
    assert load_env_file(f) == ["NEXUS_T_BOM"] and os.environ["NEXUS_T_BOM"] == "ok"
    monkeypatch.delenv("NEXUS_T_BOM", raising=False)
