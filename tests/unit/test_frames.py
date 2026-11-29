"""Tests for services/frames.py — frame folder discovery."""
from pathlib import Path

from services.frames import discover_frames, merge_frame_dirs, split_frame_dir


class TestDiscoverFrames:
    def test_empty_dir_returns_empty_list(self, tmp_path):
        assert discover_frames(tmp_path) == []

    def test_returns_image_files_sorted(self, tmp_path):
        for name in ["frame_003.png", "frame_001.png", "frame_002.png"]:
            (tmp_path / name).write_bytes(b"")
        result = discover_frames(tmp_path)
        assert [p.name for p in result] == ["frame_001.png", "frame_002.png", "frame_003.png"]

    def test_filters_non_image_files(self, tmp_path):
        (tmp_path / "frame_001.png").write_bytes(b"")
        (tmp_path / "notes.txt").write_text("hi")
        (tmp_path / "video.mp4").write_bytes(b"")
        result = discover_frames(tmp_path)
        assert [p.name for p in result] == ["frame_001.png"]

    def test_accepts_jpg_jpeg_png(self, tmp_path):
        (tmp_path / "a.jpg").write_bytes(b"")
        (tmp_path / "b.jpeg").write_bytes(b"")
        (tmp_path / "c.PNG").write_bytes(b"")
        result = discover_frames(tmp_path)
        assert {p.name for p in result} == {"a.jpg", "b.jpeg", "c.PNG"}

    def test_missing_dir_raises(self, tmp_path):
        import pytest
        with pytest.raises(FileNotFoundError):
            discover_frames(tmp_path / "nope")


class TestMergeFrameDirs:
    def _make_video(self, tmp_path, name, n):
        d = tmp_path / name
        d.mkdir()
        for i in range(n):
            (d / f"frame_{i:03d}.png").write_bytes(b"")
        return d

    def test_creates_one_subfolder_per_source(self, tmp_path):
        a = self._make_video(tmp_path, "vid_a", 3)
        b = self._make_video(tmp_path, "vid_b", 4)
        merged = tmp_path / "merged"
        mapping = merge_frame_dirs([("vid_a", a), ("vid_b", b)], merged)

        assert set(mapping.values()) == {"vid_a", "vid_b"}
        assert {d.name for d in merged.iterdir()} == set(mapping.keys())
        for sub in merged.iterdir():
            # Must be a REAL directory (not a dir symlink) — COLMAP won't
            # recurse symlinked dirs correctly.
            assert sub.is_dir() and not sub.is_symlink()
            imgs = discover_frames(sub)
            assert len(imgs) >= 3
            # Files must NOT be symlinks — COLMAP records a symlink's resolved
            # target path (../../…), which breaks per-folder cameras and the
            # undistorter. Hardlinks look like regular files.
            for img in imgs:
                assert not img.is_symlink()

    def test_uniquifies_colliding_source_ids(self, tmp_path):
        a = self._make_video(tmp_path, "first", 3)
        b = self._make_video(tmp_path, "second", 3)
        merged = tmp_path / "merged"
        mapping = merge_frame_dirs([("frames", a), ("frames", b)], merged)
        # two sources with the same id -> two distinct subfolders
        assert len(mapping) == 2
        assert len(set(mapping.keys())) == 2

    def test_wipes_root_on_rerun(self, tmp_path):
        a = self._make_video(tmp_path, "vid_a", 3)
        merged = tmp_path / "merged"
        merge_frame_dirs([("vid_a", a), ("stale", self._make_video(tmp_path, "stale", 3))], merged)
        # re-run with only one source: the stale subfolder must be gone
        mapping = merge_frame_dirs([("vid_a", a)], merged)
        assert set(d.name for d in merged.iterdir()) == set(mapping.keys())
        assert "stale" not in {d.name for d in merged.iterdir()}

    def test_missing_source_raises(self, tmp_path):
        import pytest
        with pytest.raises(FileNotFoundError):
            merge_frame_dirs([("x", tmp_path / "nope")], tmp_path / "merged")


class TestSplitFrameDir:
    def _make_photos(self, tmp_path, names):
        d = tmp_path / "photos"
        d.mkdir()
        for n in names:
            (d / n).write_bytes(b"x")
        return d

    def test_one_subfolder_per_image(self, tmp_path):
        src = self._make_photos(tmp_path, ["IMG_001.jpg", "IMG_002.JPG", "pano.png"])
        out = tmp_path / "split"
        mapping = split_frame_dir(src, out)

        assert mapping == {"IMG_001": "IMG_001.jpg", "IMG_002": "IMG_002.JPG", "pano": "pano.png"}
        for sub, fname in mapping.items():
            d = out / sub
            assert d.is_dir() and not d.is_symlink()
            imgs = discover_frames(d)
            assert [p.name for p in imgs] == [fname]
            assert not imgs[0].is_symlink()

    def test_uniquifies_same_stem(self, tmp_path):
        src = self._make_photos(tmp_path, ["a.jpg", "a.png"])
        mapping = split_frame_dir(src, tmp_path / "split")
        assert len(mapping) == 2
        assert set(mapping.values()) == {"a.jpg", "a.png"}

    def test_wipes_root_on_rerun(self, tmp_path):
        src = self._make_photos(tmp_path, ["a.jpg", "b.jpg"])
        out = tmp_path / "split"
        split_frame_dir(src, out)
        (src / "b.jpg").unlink()
        mapping = split_frame_dir(src, out)
        assert {d.name for d in out.iterdir()} == set(mapping) == {"a"}

    def test_feeds_merge_as_one_camera_folder_per_image(self, tmp_path):
        """Per-Image Cameras output into Merge Frames alongside a video: the
        nested per-image folders are flattened to one level so COLMAP's
        --single_camera_per_folder sees one folder per photo + one per video."""
        photos = self._make_photos(tmp_path, ["p1.jpg", "p2.jpg"])
        split = tmp_path / "split"
        split_frame_dir(photos, split)
        video = tmp_path / "vid_a"
        video.mkdir()
        for i in range(3):
            (video / f"frame_{i:03d}.png").write_bytes(b"")

        merged = tmp_path / "merged"
        mapping = merge_frame_dirs([("vid_a", video), ("photos", split)], merged)

        assert mapping == {"vid_a": "vid_a", "photos__p1": "photos", "photos__p2": "photos"}
        assert len(discover_frames(merged / "vid_a")) == 3
        assert [p.name for p in discover_frames(merged / "photos__p1")] == ["p1.jpg"]
        # strictly one level deep: no nested dirs anywhere under merged
        for sub in merged.iterdir():
            assert not any(p.is_dir() for p in sub.iterdir())
