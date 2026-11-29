#!/usr/bin/env python3
"""Build release zip files for skysplat_blender.

Cross-platform equivalent of build_release_zipfiles.sh (stdlib only).

Usage:
    python build_release_zipfiles.py <version> [--platform all|base|win|linux|mac]

Writes the zips into the gitignored releases/ folder without touching git or
GitHub: the release workflow only runs on a pushed v* tag, so this is how to
build a test install zip without cutting a release. The version string only
names the zip files; the addon inside still reports what __init__.py says.

Zip entries always use forward slashes, and the Linux/macOS Brush binaries
are stored with their execute bit set, so zips built on Windows unpack
correctly on every platform.
"""
from __future__ import annotations

import argparse
import stat
import sys
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
RELEASE_DIR = SCRIPT_DIR / "releases"
TOP_LEVEL = "skysplat_blender"

# Common files to include in all releases (excluding binaries and images).
# Keep in sync with COMMON_FILES in build_release_zipfiles.sh.
COMMON_FILES = [
    "__init__.py",
    ".gitattributes",
    ".gitignore",
    "config.py",
    "LICENSE",
    "README.md",
    "requirements.txt",
    ".claude",
    ".github",
    "docs",
    "nodes",
    "operators",
    "services",
    "ui",
    "utils",
    "website",
]

# Mirrors the `zip -x` patterns in the bash script.
EXCLUDED_DIRS = {"__pycache__", ".git"}
EXCLUDED_FILES = {".DS_Store"}
EXCLUDED_SUFFIXES = {".pyc"}

PLATFORMS = {
    # name -> (zip name template, Brush binary or None)
    "base": ("skysplat_blender_{version}.zip", None),
    "win": ("skysplat_blender_win_{version}.zip", "brush_app_windows.exe"),
    "linux": ("skysplat_blender_linux_{version}.zip", "brush_app_linux"),
    "mac": ("skysplat_blender_mac_{version}.zip", "brush_app_mac"),
}

UNIX_EXECUTABLE = (stat.S_IFREG | 0o755) << 16  # external_attr: -rwxr-xr-x


def _is_excluded(path: Path) -> bool:
    if path.is_dir():
        return path.name in EXCLUDED_DIRS
    return path.name in EXCLUDED_FILES or path.suffix in EXCLUDED_SUFFIXES


def _iter_files(root: Path):
    """Yield files under root (or root itself), skipping excluded entries."""
    if root.is_file():
        if not _is_excluded(root):
            yield root
        return
    for path in sorted(root.rglob("*")):
        if any(part in EXCLUDED_DIRS for part in path.relative_to(root).parts):
            continue
        if path.is_file() and not _is_excluded(path):
            yield path


def _add_file(zf: zipfile.ZipFile, src: Path, arcname: str, *, executable: bool = False):
    info = zipfile.ZipInfo.from_file(src, arcname)
    info.compress_type = zipfile.ZIP_DEFLATED
    if executable:
        info.external_attr = UNIX_EXECUTABLE
    with open(src, "rb") as f:
        zf.writestr(info, f.read())


def create_zip(version: str, platform: str) -> Path:
    zip_template, binary_file = PLATFORMS[platform]
    zip_path = RELEASE_DIR / zip_template.format(version=version)
    print(f"Creating {zip_path.name}...")

    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for item in COMMON_FILES:
            src = SCRIPT_DIR / item
            if not src.exists():
                continue
            for path in _iter_files(src):
                rel = path.relative_to(SCRIPT_DIR).as_posix()
                _add_file(zf, path, f"{TOP_LEVEL}/{rel}")

        if binary_file:
            bin_src = SCRIPT_DIR / "binaries" / binary_file
            if bin_src.is_file():
                _add_file(
                    zf, bin_src, f"{TOP_LEVEL}/binaries/{binary_file}",
                    executable=not binary_file.endswith(".exe"),
                )
                print(f"  Added binary: binaries/{binary_file}")
            else:
                print(f"  Warning: Binary not found: binaries/{binary_file}")
            for extra in ("README.md", ".gitkeep"):
                extra_src = SCRIPT_DIR / "binaries" / extra
                if extra_src.is_file():
                    _add_file(zf, extra_src, f"{TOP_LEVEL}/binaries/{extra}")

    print(f"  Created {zip_path.name}")
    return zip_path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("version", help="version string for the zip names, e.g. 0.5.1")
    parser.add_argument(
        "--platform", choices=["all", *PLATFORMS], default="all",
        help="which zip(s) to build (default: all)",
    )
    args = parser.parse_args(argv)

    RELEASE_DIR.mkdir(exist_ok=True)
    print(f"Building release zip files for version {args.version}...")

    platforms = list(PLATFORMS) if args.platform == "all" else [args.platform]
    built = [create_zip(args.version, p) for p in platforms]

    print(f"\nRelease zip files created in {RELEASE_DIR}:")
    for path in built:
        print(f"  {path.name:45s} {path.stat().st_size / 1e6:8.1f} MB")
    print("\nDone!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
