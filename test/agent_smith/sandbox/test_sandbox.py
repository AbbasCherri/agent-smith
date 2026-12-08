import sys
from subprocess import CompletedProcess

import pytest

import sandbox as sandbox_module
from sandbox import (
    UnAuthorizedImportException,
    _sanatize_script,
    _validate_imports,
    sandbox,
)

ALLOWED = ["math", "json", "collections"]


def write_script(tmp_path, body: str) -> str:
    path = tmp_path / "script.py"
    path.write_text(body)
    return str(path)


# ---------- _validate_imports ----------

def test_validate_no_imports(tmp_path):
    path = write_script(tmp_path, "print('hi')\nx = 1\n")
    assert _validate_imports(path, ALLOWED) == (False, "")


def test_validate_authorized_import(tmp_path):
    path = write_script(tmp_path, "import math\nprint(math.pi)\n")
    assert _validate_imports(path, ALLOWED) == (False, "")
 

def test_validate_multiple_authorized_imports(tmp_path):
    path = write_script(tmp_path, "import math\nimport json\nimport collections\n")
    assert _validate_imports(path, ALLOWED) == (False, "")


def test_validate_from_import_authorized(tmp_path):
    path = write_script(tmp_path, "from collections import deque\n")
    assert _validate_imports(path, ALLOWED) == (False, "")


def test_validate_unauthorized_import_flagged(tmp_path):
    path = write_script(tmp_path, "import os\n")
    dirty, where = _validate_imports(path, ALLOWED)
    assert dirty is True
    assert "import os" in where


def test_validate_reports_correct_line_number(tmp_path):
    path = write_script(tmp_path, "import math\nx = 1\nimport os\n")
    dirty, where = _validate_imports(path, ALLOWED)
    assert dirty is True
    assert "line 3" in where


def test_validate_from_import_unauthorized(tmp_path):
    path = write_script(tmp_path, "from os import path\n")
    assert _validate_imports(path, ALLOWED)[0] is True


def test_validate_mixed_import_line_flagged(tmp_path):
    path = write_script(tmp_path, "import math, os\n")
    assert _validate_imports(path, ALLOWED)[0] is True


def test_validate_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        _validate_imports(str(tmp_path / "nope.py"), ALLOWED)


# ---------- _sanatize_script ----------

def test_sanatize_clean_script_returns_none(tmp_path):
    path = write_script(tmp_path, "import math\n")
    assert _sanatize_script(path) is None


def test_sanatize_unauthorized_import_raises(tmp_path):
    path = write_script(tmp_path, "import subprocess\n")
    with pytest.raises(UnAuthorizedImportException):
        _sanatize_script(path)


def test_sanatize_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        _sanatize_script(str(tmp_path / "nope.py"))


# ---------- sandbox ----------

@pytest.fixture
def fake_run(monkeypatch):
    calls = []

    def _run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return CompletedProcess(cmd, 0, stdout="output\n", stderr="")

    monkeypatch.setattr(sandbox_module.subprocess, "run", _run)
    monkeypatch.setattr(sys, "argv", ["sandbox"])
    return calls


def test_sandbox_returns_stdout(tmp_path, fake_run):
    path = write_script(tmp_path, "print('x')\n")
    assert sandbox(path) == "output\n"


def test_sandbox_builds_hardened_podman_command(tmp_path, fake_run):
    path = write_script(tmp_path, "print('x')\n")
    sandbox(path)
    cmd, kwargs = fake_run[0]
    assert cmd[:3] == ["podman", "run", "--rm"]
    assert cmd[cmd.index("--network") + 1] == "none"
    assert "--read-only" in cmd
    assert cmd[cmd.index("--memory") + 1] == "512m"
    assert cmd[cmd.index("--cpus") + 1] == "1"
    assert cmd[cmd.index("--pids-limit") + 1] == "50"
    assert cmd[cmd.index("--cap-drop") + 1] == "ALL"
    assert cmd[cmd.index("--security-opt") + 1] == "no-new-privileges"
    assert cmd[cmd.index("--user") + 1] == "sandbox"
    assert cmd[-2:] == ["python3", "/home/sandbox/script.py"]
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True


def test_sandbox_mounts_script_read_only(tmp_path, fake_run):
    path = write_script(tmp_path, "print('x')\n")
    sandbox(path)
    cmd, _ = fake_run[0]
    volume = cmd[cmd.index("-v") + 1]
    assert volume.endswith(":/home/sandbox/script.py:ro,Z")


def test_sandbox_respects_cli_resource_flags(tmp_path, fake_run, monkeypatch):
    path = write_script(tmp_path, "print('x')\n")
    monkeypatch.setattr(sys, "argv", ["sandbox", "-c", "2", "-pl", "10"])
    sandbox(path)
    cmd, _ = fake_run[0]
    assert cmd[cmd.index("--cpus") + 1] == "2.0"
    assert cmd[cmd.index("--pids-limit") + 1] == "10"


def test_sandbox_does_not_run_container_on_unauthorized_import(tmp_path, fake_run):
    path = write_script(tmp_path, "import os\nos.system('id')\n")
    try:
        sandbox(path)
    except UnAuthorizedImportException:
        pass
    assert fake_run == []
