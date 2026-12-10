"""Tests for services/colmap.py — pure portions (read/write model)."""
from pathlib import Path

import numpy as np
import pytest

from services.colmap import read_model, write_model, ColmapModel
from services.errors import ColmapError


FIXTURE = Path(__file__).parent.parent / "fixtures" / "sparse"


class TestReadWriteModel:
    def test_reads_fixture_two_images(self):
        model = read_model(FIXTURE)
        assert isinstance(model, ColmapModel)
        assert len(model.cameras) == 1
        assert len(model.images) == 2
        assert len(model.points3D) == 2

    def test_round_trip_preserves_image_names(self, tmp_path):
        model = read_model(FIXTURE)
        write_model(model, tmp_path)
        round_tripped = read_model(tmp_path)
        names = {img.name for img in round_tripped.images.values()}
        assert names == {"frame_001.png", "frame_002.png"}

    def test_round_trip_preserves_point_xyz(self, tmp_path):
        model = read_model(FIXTURE)
        write_model(model, tmp_path)
        round_tripped = read_model(tmp_path)
        assert np.allclose(round_tripped.points3D[1].xyz, [1.0, 2.0, 3.0])

    def test_read_missing_dir_raises(self, tmp_path):
        with pytest.raises(ColmapError):
            read_model(tmp_path / "missing")


import subprocess
from unittest.mock import patch, MagicMock

from services.colmap import (
    run_reconstruction, FramesSource, ColmapParams, ColmapResult, Auto, Manual,
    ColmapModel, merge_models,
)


@pytest.fixture(autouse=True)
def _colmap_exe_always_found(monkeypatch):
    # run_reconstruction checks the executable before doing anything;
    # these tests mock the subprocess layer, so COLMAP needn't be installed.
    monkeypatch.setattr("services.colmap.require_executable", lambda path, *a, **kw: path)


class TestRunReconstruction:
    def _fake_run(self, returncode=0):
        # Used for the get_colmap_version_and_options help probe (subprocess.run).
        result = MagicMock(spec=subprocess.CompletedProcess)
        result.returncode = returncode
        result.stdout = "ok"
        result.stderr = ""
        return result

    def _fake_popen(self, returncode=0):
        # COLMAP steps now run via Popen so they can be terminated mid-run.
        # (No spec= — subprocess.Popen is itself patched in these tests.)
        p = MagicMock()
        p.wait.return_value = returncode
        p.poll.return_value = returncode
        p.returncode = returncode
        return p

    def test_calls_colmap_in_correct_sequence(self, tmp_path):
        sources = [FramesSource(
            path=tmp_path / "frames",
            source_id="vid1",
            camera_model=Auto(),
        )]
        (tmp_path / "frames").mkdir()
        (tmp_path / "frames" / "f1.png").write_bytes(b"")
        (tmp_path / "frames" / "f2.png").write_bytes(b"")
        (tmp_path / "frames" / "f3.png").write_bytes(b"")

        params = ColmapParams(matching="exhaustive", use_gpu=False)
        workspace = tmp_path / "ws"

        with patch("services.colmap.subprocess.run") as run_mock, \
             patch("services.colmap.subprocess.Popen") as popen_mock, \
             patch("services.colmap._read_resulting_model") as read_mock:
            run_mock.side_effect = lambda *a, **kw: self._fake_run(0)
            popen_mock.side_effect = lambda *a, **kw: self._fake_popen(0)
            read_mock.return_value = ColmapModel(cameras={}, images={}, points3D={})

            result = run_reconstruction(sources, workspace, params, log_path=tmp_path / "log")

        # COLMAP steps go through Popen; assert the sequence there.
        commands = [c.args[0] for c in popen_mock.call_args_list]
        assert any("feature_extractor" in c for c in commands)
        assert any("exhaustive_matcher" in c for c in commands)
        assert any("mapper" in c for c in commands)
        assert isinstance(result, ColmapResult)
        # Flat folder -> one shared camera.
        feat = next(c for c in commands if "feature_extractor" in c)
        assert "--ImageReader.single_camera" in feat
        assert "--ImageReader.single_camera_per_folder" not in feat

    def test_subfolders_use_per_folder_camera_and_span_source_map(self, tmp_path):
        # Merge Frames produces image_root/<video>/*.png — one camera per video.
        root = tmp_path / "merged"
        for vid in ("vid_a", "vid_b"):
            (root / vid).mkdir(parents=True)
            for i in range(3):
                (root / vid / f"f{i}.png").write_bytes(b"")

        sources = [FramesSource(path=root, source_id="merged", camera_model=Auto())]
        with patch("services.colmap.subprocess.run") as run_mock, \
             patch("services.colmap.subprocess.Popen") as popen_mock, \
             patch("services.colmap._read_resulting_model") as read_mock:
            run_mock.side_effect = lambda *a, **kw: self._fake_run(0)
            popen_mock.side_effect = lambda *a, **kw: self._fake_popen(0)
            read_mock.return_value = ColmapModel(cameras={}, images={}, points3D={})
            result = run_reconstruction(
                sources, tmp_path / "ws", ColmapParams(use_gpu=False),
                log_path=tmp_path / "log",
            )

        feat = next(c.args[0] for c in popen_mock.call_args_list
                    if "feature_extractor" in c.args[0])
        assert "--ImageReader.single_camera_per_folder" in feat
        assert "--ImageReader.single_camera" not in feat
        # source_map attributes every image to its originating video folder.
        assert len(result.source_map) == 6
        assert set(result.source_map.values()) == {"vid_a", "vid_b"}

    def test_raises_colmap_error_on_failure(self, tmp_path):
        sources = [FramesSource(path=tmp_path / "frames", source_id="vid1", camera_model=Auto())]
        (tmp_path / "frames").mkdir()
        for i in range(3):
            (tmp_path / "frames" / f"f{i}.png").write_bytes(b"")
        with patch("services.colmap.subprocess.run") as run_mock, \
             patch("services.colmap.subprocess.Popen") as popen_mock:
            run_mock.side_effect = lambda *a, **kw: self._fake_run(0)
            popen_mock.side_effect = lambda *a, **kw: self._fake_popen(1)  # step fails
            with pytest.raises(ColmapError):
                run_reconstruction(
                    sources, tmp_path / "ws",
                    ColmapParams(use_gpu=False),
                    log_path=tmp_path / "log",
                )

    def test_source_map_populated(self, tmp_path):
        sources = [FramesSource(path=tmp_path / "frames", source_id="north", camera_model=Auto())]
        (tmp_path / "frames").mkdir()
        for i in range(3):
            (tmp_path / "frames" / f"f{i}.png").write_bytes(b"")
        with patch("services.colmap.subprocess.run") as run_mock, \
             patch("services.colmap.subprocess.Popen") as popen_mock, \
             patch("services.colmap._read_resulting_model") as read_mock:
            run_mock.side_effect = lambda *a, **kw: self._fake_run(0)
            popen_mock.side_effect = lambda *a, **kw: self._fake_popen(0)
            read_mock.return_value = ColmapModel(cameras={}, images={}, points3D={})
            result = run_reconstruction(
                sources, tmp_path / "ws",
                ColmapParams(use_gpu=False),
                log_path=tmp_path / "log",
            )
        # All images attributed to "north"
        assert all(v == "north" for v in result.source_map.values())


class TestMergeModels:
    def _fake_popen(self, returncode=0):
        p = MagicMock()
        p.wait.return_value = returncode
        p.poll.return_value = returncode
        p.returncode = returncode
        return p

    def test_invokes_model_merger_subcommand(self, tmp_path):
        a = tmp_path / "a"
        b = tmp_path / "b"
        out = tmp_path / "out"
        a.mkdir(); b.mkdir()
        with patch("services.colmap.subprocess.Popen") as popen_mock:
            popen_mock.side_effect = lambda *a, **kw: self._fake_popen(0)
            result = merge_models(a, b, out, log_path=tmp_path / "log")
        cmd = popen_mock.call_args.args[0]
        assert cmd[0] == "colmap"
        assert cmd[1] == "model_merger"
        assert "--input_path1" in cmd
        assert "--input_path2" in cmd
        assert result == out

    def test_raises_on_failure(self, tmp_path):
        a = tmp_path / "a"; b = tmp_path / "b"; a.mkdir(); b.mkdir()
        with patch("services.colmap.subprocess.Popen") as popen_mock:
            popen_mock.side_effect = lambda *a, **kw: self._fake_popen(1)
            with pytest.raises(ColmapError):
                merge_models(a, b, tmp_path / "out", log_path=tmp_path / "log")

    def test_uses_custom_executable(self, tmp_path):
        a = tmp_path / "a"; b = tmp_path / "b"; a.mkdir(); b.mkdir()
        with patch("services.colmap.subprocess.Popen") as popen_mock:
            popen_mock.side_effect = lambda *a, **kw: self._fake_popen(0)
            merge_models(
                a, b, tmp_path / "out",
                log_path=tmp_path / "log",
                colmap_executable="/custom/path/colmap",
            )
        cmd = popen_mock.call_args.args[0]
        assert cmd[0] == "/custom/path/colmap"


class TestColmapEnv:
    """Windows needs QT_PLUGIN_PATH pointed at COLMAP's folder (#41)."""

    def test_none_off_windows(self, tmp_path):
        from services import colmap
        exe = tmp_path / "colmap"
        exe.write_bytes(b"")
        with patch("services.colmap.platform.system", return_value="Darwin"):
            assert colmap._colmap_env(str(exe)) is None

    def test_sets_qt_plugin_path_on_windows(self, tmp_path):
        import os
        from services import colmap
        exe = tmp_path / "colmap.exe"
        exe.write_bytes(b"")
        with patch("services.colmap.platform.system", return_value="Windows"):
            env = colmap._colmap_env(f'"{exe}"')
        assert env["QT_PLUGIN_PATH"] == str(tmp_path)
        assert env["PATH"].split(os.pathsep)[0] == str(tmp_path)

    def test_none_when_executable_is_not_a_file(self):
        from services import colmap
        with patch("services.colmap.platform.system", return_value="Windows"):
            assert colmap._colmap_env("colmap") is None


# ---------------------------------------------------------------------------
# Global mapper (GLOMAP, `colmap global_mapper`, COLMAP 4.0+) — #35
# ---------------------------------------------------------------------------

from services import colmap as colmap_mod

_HELP_4X = """COLMAP 4.2.1 -- Structure-from-Motion and Multi-View Stereo

Usage:
  colmap [command] [options]

Example usage:
  colmap mapper --image_path IMAGES --database_path DATABASE --output_path MODEL

Available commands:
  help
  feature_extractor
  global_mapper
  mapper
"""

_HELP_313 = _HELP_4X.replace("COLMAP 4.2.1", "COLMAP 3.13.0").replace("  global_mapper\n", "")


class TestListsCommand:
    def test_finds_global_mapper_in_4x_help(self):
        assert colmap_mod._lists_command(_HELP_4X, "global_mapper")

    def test_absent_in_313_help(self):
        assert not colmap_mod._lists_command(_HELP_313, "global_mapper")

    def test_ignores_usage_example_lines(self):
        # "mapper" appears inside the example line; only the listing counts.
        assert not colmap_mod._lists_command("  colmap mapper --image_path X\n", "mapper")

    def test_empty_output(self):
        assert not colmap_mod._lists_command("", "global_mapper")


class TestGlobalMapper:
    def _frames(self, tmp_path):
        frames = tmp_path / "frames"
        frames.mkdir()
        for i in range(3):
            (frames / f"f{i}.png").write_bytes(b"")
        return [FramesSource(path=frames, source_id="v", camera_model=Auto())]

    def _opts(self, has_global):
        return {
            "feature_gpu_option": "FeatureExtraction.use_gpu",
            "matching_gpu_option": "FeatureMatching.use_gpu",
            "version": "4.2.1" if has_global else "3.13.0",
            "has_global_mapper": has_global,
        }

    def test_refuses_before_any_step_when_colmap_too_old(self, tmp_path):
        with patch("services.colmap.get_colmap_version_and_options", return_value=self._opts(False)), \
             patch("services.colmap._run_colmap_step") as step:
            with pytest.raises(ColmapError, match="COLMAP 4.0 or newer"):
                run_reconstruction(
                    self._frames(tmp_path), tmp_path / "ws",
                    ColmapParams(mapper="global", use_gpu=False),
                    log_path=tmp_path / "log",
                )
        step.assert_not_called()

    def test_runs_global_mapper_into_sparse_0(self, tmp_path):
        calls = []

        def fake_step(log, exe, sub, *args, register_proc=None):
            calls.append((sub, args))
            if sub == "global_mapper":
                out = Path(args[args.index("--output_path") + 1])
                assert out.is_dir(), "global_mapper needs output_path to exist"
                (out / "cameras.bin").write_bytes(b"")

        with patch("services.colmap.get_colmap_version_and_options", return_value=self._opts(True)), \
             patch("services.colmap._run_colmap_step", side_effect=fake_step), \
             patch("services.colmap._read_resulting_model",
                   return_value=ColmapModel(cameras={}, images={}, points3D={})):
            run_reconstruction(
                self._frames(tmp_path), tmp_path / "ws",
                ColmapParams(mapper="global", use_gpu=False),
                log_path=tmp_path / "log",
            )

        subs = [c[0] for c in calls]
        assert "global_mapper" in subs and "mapper" not in subs
        gm_args = dict(zip(calls[subs.index("global_mapper")][1][::2],
                           calls[subs.index("global_mapper")][1][1::2]))
        sparse0 = tmp_path / "ws" / "distorted" / "sparse" / "0"
        assert Path(gm_args["--output_path"]) == sparse0
        undist = dict(zip(calls[subs.index("image_undistorter")][1][::2],
                          calls[subs.index("image_undistorter")][1][1::2]))
        assert Path(undist["--input_path"]) == sparse0

    def test_incremental_is_default_and_unchanged(self, tmp_path):
        calls = []
        with patch("services.colmap.get_colmap_version_and_options", return_value=self._opts(True)), \
             patch("services.colmap._run_colmap_step",
                   side_effect=lambda log, exe, sub, *a, **kw: calls.append(sub)), \
             patch("services.colmap._read_resulting_model",
                   return_value=ColmapModel(cameras={}, images={}, points3D={})):
            run_reconstruction(
                self._frames(tmp_path), tmp_path / "ws",
                ColmapParams(use_gpu=False), log_path=tmp_path / "log",
            )
        assert "mapper" in calls and "global_mapper" not in calls


class TestFlattenGlobalOutput:
    def test_model_already_flat_is_left_alone(self, tmp_path):
        (tmp_path / "cameras.bin").write_bytes(b"x")
        colmap_mod._flatten_global_output(tmp_path)
        assert (tmp_path / "cameras.bin").exists()

    def test_numbered_components_keep_0_and_move_up(self, tmp_path):
        for comp in ("0", "1"):
            (tmp_path / comp).mkdir()
            for f in ("cameras.bin", "images.bin", "points3D.bin"):
                (tmp_path / comp / f).write_text(comp)
        colmap_mod._flatten_global_output(tmp_path)
        assert (tmp_path / "images.bin").read_text() == "0"
        assert not (tmp_path / "0").exists() and not (tmp_path / "1").exists()

    def test_no_model_raises(self, tmp_path):
        with pytest.raises(ColmapError, match="wrote no model"):
            colmap_mod._flatten_global_output(tmp_path)


class TestOptionsCache:
    def test_reprobes_when_binary_changes(self, tmp_path):
        exe = tmp_path / "colmap"
        exe.write_text("")
        probes = []

        def fake_run(cmd, **kw):
            probes.append(cmd)
            r = MagicMock(spec=subprocess.CompletedProcess)
            r.returncode, r.stdout, r.stderr = 0, _HELP_313, ""
            return r

        with patch("services.colmap.subprocess.run", side_effect=fake_run):
            colmap_mod.get_colmap_version_and_options(str(exe))
            first = len(probes)
            colmap_mod.get_colmap_version_and_options(str(exe))
            assert len(probes) == first  # cached
            import os
            st = exe.stat()
            os.utime(exe, (st.st_atime, st.st_mtime + 10))  # "upgraded"
            colmap_mod.get_colmap_version_and_options(str(exe))
            assert len(probes) == 2 * first
