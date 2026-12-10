"""Checks that an external tool (COLMAP, Brush) can actually be launched.

Without these, a missing or non-executable binary surfaces later as a
bare subprocess error (PermissionError, FileNotFoundError, or a COLMAP
step failing with no output) that doesn't say which path was wrong.
"""
from __future__ import annotations

import os
import shutil
import stat


def is_executable(path: str) -> bool:
    """True if path is a file this process can run.

    Windows has no execute bit, so any existing file counts there.
    """
    if not path or not os.path.isfile(path):
        return False
    return os.name == "nt" or os.access(path, os.X_OK)


def _add_exec_bits(path: str) -> bool:
    """Try to chmod +x a file; True if it is executable afterwards.

    Python's zipfile (which installs addons) drops Unix permissions, so a
    bundled binary can arrive without its execute bit.
    """
    try:
        mode = os.stat(path).st_mode
        os.chmod(path, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        return False
    return is_executable(path)


def require_executable(path: str, label: str, error_cls: type[Exception], *, hint: str = "") -> str:
    """Return a launchable path for a tool, or raise error_cls saying why not.

    A bare command name ("colmap") is looked up on PATH. A file that exists
    without its execute bit gets one added if we're allowed to.
    """
    suffix = f" {hint}" if hint else ""
    if not path:
        raise error_cls(f"No {label} executable is set.{suffix}")

    if not os.path.isfile(path) and os.sep not in path and (os.altsep is None or os.altsep not in path):
        found = shutil.which(path)
        if found:
            return found
        raise error_cls(f"{label} executable '{path}' was not found on PATH.{suffix}")

    if not os.path.isfile(path):
        raise error_cls(f"{label} executable not found: {path}.{suffix}")

    if not is_executable(path) and not _add_exec_bits(path):
        raise error_cls(
            f"{label} at {path} is not executable and its permissions couldn't be fixed. "
            f"Run: chmod +x \"{path}\""
        )
    return path
