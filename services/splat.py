"""Finding and choosing Brush's exported splat files.

Brush writes one export_<step>.ply per export interval into its output
folder. Splat Output lists them, Load Splat imports one. Pure module, no
bpy, so pytest can cover the ordering and selection rules.
"""
from __future__ import annotations

import re
from pathlib import Path


def iteration_key(path) -> tuple:
    """Sort key so export_5000.ply < export_30000.ply (numeric, not lexical).
    Files without a number sort first."""
    p = Path(path)
    m = re.search(r"(\d+)", p.stem)
    return (int(m.group(1)) if m else -1, p.name)


def list_splat_files(target) -> list[str]:
    """Absolute paths of the .ply files at target, oldest iteration first.

    target is whatever a Splat lineage's ply_path holds: either Brush's
    output folder or a single .ply file. Raises if it doesn't exist."""
    target = Path(target)
    if not target.exists():
        raise FileNotFoundError(f"Splat path does not exist: {target}")
    if target.is_file():
        return [str(target)] if target.suffix.lower() == ".ply" else []
    files = (p for p in target.iterdir() if p.is_file() and p.suffix.lower() == ".ply")
    return sorted((str(p) for p in files), key=iteration_key)


def pick_splat(files: list[str], name: str = "") -> str:
    """Choose one file from list_splat_files' result.

    An empty name means the latest iteration. Otherwise name is matched
    against file names (not full paths), so a choice survives the upstream
    output folder moving. Raises if nothing matches."""
    if not files:
        raise ValueError("No .ply files to choose from")
    if not name:
        return files[-1]
    for f in files:
        if Path(f).name == name:
            return f
    raise ValueError(f"{name} is not among the upstream splats")
