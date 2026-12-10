"""services.executables: launchability checks for COLMAP / Brush (#58)."""
import os
import stat
import sys

import pytest

from services.executables import is_executable, require_executable
from services.errors import BrushError

posix_only = pytest.mark.skipif(os.name == "nt", reason="no execute bit on Windows")


def _make(path, mode):
    path.write_text("#!/bin/sh\nexit 0\n")
    os.chmod(path, mode)
    return str(path)


@posix_only
def test_is_executable_respects_exec_bit(tmp_path):
    assert is_executable(_make(tmp_path / "x", 0o755))
    assert not is_executable(_make(tmp_path / "y", 0o644))


def test_is_executable_false_for_missing_and_dirs(tmp_path):
    assert not is_executable(str(tmp_path / "nope"))
    assert not is_executable(str(tmp_path))
    assert not is_executable("")


def test_require_empty_path_raises_with_hint():
    with pytest.raises(BrushError, match="No Brush executable is set. Set it here."):
        require_executable("", "Brush", BrushError, hint="Set it here.")


def test_require_missing_file_raises(tmp_path):
    with pytest.raises(BrushError, match="not found"):
        require_executable(str(tmp_path / "brush_app"), "Brush", BrushError)


@posix_only
def test_require_restores_missing_exec_bit(tmp_path):
    p = _make(tmp_path / "brush_app", 0o644)
    assert require_executable(p, "Brush", BrushError) == p
    assert os.stat(p).st_mode & stat.S_IXUSR


@posix_only
def test_require_raises_when_chmod_fails(tmp_path, monkeypatch):
    p = _make(tmp_path / "brush_app", 0o644)
    def deny(*a, **kw):
        raise PermissionError("read-only")
    monkeypatch.setattr("services.executables.os.chmod", deny)
    with pytest.raises(BrushError, match="chmod \\+x"):
        require_executable(p, "Brush", BrushError)


def test_require_bare_name_resolves_on_path():
    name = os.path.basename(sys.executable)
    resolved = require_executable(name, "Python", BrushError)
    assert os.path.isabs(resolved)


def test_require_bare_name_missing_from_path():
    with pytest.raises(BrushError, match="not found on PATH"):
        require_executable("definitely-not-a-real-tool-xyz", "Brush", BrushError)
