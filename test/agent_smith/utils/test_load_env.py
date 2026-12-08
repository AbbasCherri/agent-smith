import os

from agent_smith.utils.load_env import load_env


def test_loads_variables(tmp_path, monkeypatch):
    monkeypatch.delenv("LOAD_ENV_A", raising=False)
    monkeypatch.delenv("LOAD_ENV_B", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("LOAD_ENV_A=one\nLOAD_ENV_B=two\n")

    load_env(env_file)

    assert os.environ["LOAD_ENV_A"] == "one"
    assert os.environ["LOAD_ENV_B"] == "two"
    monkeypatch.delenv("LOAD_ENV_A")
    monkeypatch.delenv("LOAD_ENV_B")


def test_missing_file_is_noop(tmp_path):
    load_env(tmp_path / "does_not_exist.env")


def test_skips_comments_blank_lines_and_malformed(tmp_path, monkeypatch):
    monkeypatch.delenv("LOAD_ENV_C", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("# comment\n\nNOEQUALS\n  LOAD_ENV_C=ok  \n")

    load_env(env_file)

    assert os.environ["LOAD_ENV_C"] == "ok"
    assert "NOEQUALS" not in os.environ
    monkeypatch.delenv("LOAD_ENV_C")


def test_does_not_override_existing(tmp_path, monkeypatch):
    monkeypatch.setenv("LOAD_ENV_D", "original")
    env_file = tmp_path / ".env"
    env_file.write_text("LOAD_ENV_D=new\n")

    load_env(env_file)

    assert os.environ["LOAD_ENV_D"] == "original"
