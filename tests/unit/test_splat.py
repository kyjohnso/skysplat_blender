"""Tests for services/splat.py: listing and choosing Brush exports."""
from pathlib import Path

import pytest

from services.splat import iteration_key, list_splat_files, pick_splat


def _touch(d: Path, *names):
    for n in names:
        (d / n).touch()


class TestListSplatFiles:
    def test_numeric_order(self, tmp_path):
        _touch(tmp_path, "export_30000.ply", "export_5000.ply", "export_10000.ply")
        names = [Path(f).name for f in list_splat_files(tmp_path)]
        assert names == ["export_5000.ply", "export_10000.ply", "export_30000.ply"]

    def test_ignores_other_files(self, tmp_path):
        _touch(tmp_path, "export_5000.ply", "notes.txt", "cfg.json")
        (tmp_path / "sub.ply").mkdir()
        assert [Path(f).name for f in list_splat_files(tmp_path)] == ["export_5000.ply"]

    def test_uppercase_extension(self, tmp_path):
        _touch(tmp_path, "export_5000.PLY")
        assert len(list_splat_files(tmp_path)) == 1

    def test_single_file_target(self, tmp_path):
        _touch(tmp_path, "splat.ply")
        assert list_splat_files(tmp_path / "splat.ply") == [str(tmp_path / "splat.ply")]

    def test_non_ply_file_target(self, tmp_path):
        _touch(tmp_path, "splat.spz")
        assert list_splat_files(tmp_path / "splat.spz") == []

    def test_empty_dir(self, tmp_path):
        assert list_splat_files(tmp_path) == []

    def test_missing(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            list_splat_files(tmp_path / "nope")


class TestPickSplat:
    FILES = ["/o/export_5000.ply", "/o/export_10000.ply", "/o/export_30000.ply"]

    def test_latest_by_default(self):
        assert pick_splat(self.FILES) == "/o/export_30000.ply"

    def test_by_name(self):
        assert pick_splat(self.FILES, "export_10000.ply") == "/o/export_10000.ply"

    def test_unknown_name(self):
        with pytest.raises(ValueError, match="export_99.ply"):
            pick_splat(self.FILES, "export_99.ply")

    def test_no_files(self):
        with pytest.raises(ValueError):
            pick_splat([])


def test_unnumbered_sorts_first():
    assert iteration_key("point_cloud.ply") < iteration_key("export_1.ply")
