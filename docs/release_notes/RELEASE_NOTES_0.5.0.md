# SkySplat v0.5.0: Node Editor and Multi-Video Reconstruction

This release adds a node editor for the whole pipeline and lets you build one COLMAP model and one splat from several videos and photos at once. The sidebar (N-menu) workflow still works but is now legacy and will be deprecated.

<img src="https://raw.githubusercontent.com/kyjohnso/skysplat_blender/main/images/node_graph_multi_video.png" width="900" alt="SkySplat node graph">

## Highlights

- **Node editor.** A new "SkySplat" editor type with 13 nodes covering sources, frame extraction, COLMAP, alignment, cameras, and Brush training. Add nodes with Shift+A, or drag a link into empty space to search compatible nodes.
- **Multiple videos in one model (#51).** The Merge Frames node combines any number of sources into a single COLMAP reconstruction. Each source gets its own camera model, so landscape and portrait clips, or clips from different phones, can be mixed.
- **Photos with video.** A Frames Folder node brings in stills, and the Per-Image Cameras node gives each photo its own camera model for sets shot with mixed cameras, zooms, or orientations.
- **Align in the viewport.** Transform COLMAP previews the point cloud under an empty; move, rotate, and scale it, then bake the transform into the model before training.
- **One animated camera per source.** COLMAP Cameras creates a keyframed Blender camera for each video (and each photo when Per-Image Cameras is used).
- **Background runs with live logs.** COLMAP and Brush run off the main thread so Blender stays responsive. Each node has a log viewer, an open-folder button, and a Stop button.
- **Load COLMAP and Export COLMAP nodes** for bringing in an existing sparse model and writing the aligned model out for other tools.
- **Splat Output node** lists the exported `.ply` files with a copy-path button.

## Getting started

The [README](https://github.com/kyjohnso/skysplat_blender#node-workflow-walkthrough) has a step-by-step walkthrough. Example data (two phone videos and nine photos of a 1911 Indy car) is at [1911_indycar_example.zip](https://skysplat.net/1911_indycar_example.zip) (350 MB).

## Fixes

- Transform COLMAP now keeps cameras aligned with the points when the transform includes scale. Non-uniform scale and mirroring are rejected with a clear error.
- Brush Dataset on Windows now copies images in per-source subfolders, so merged multi-video datasets are no longer empty.
- The Windows "Qt platform plugin not found" fix from 0.4.2 now applies to COLMAP runs from the node editor as well as the sidebar.
- Re-running Frame Extract or COLMAP clears stale output from the previous run.
- Fixed a Brush scale learning-rate schedule panic; learning-rate defaults now match Brush.

## Under the hood

- Pipeline logic moved out of the UI panels into a `services` package shared by the sidebar and the nodes, with a unit test suite (121 tests).
- Node outputs live in `skysplat_workspace/<step>_<id>/` next to the `.blend` file.
- The release archives now include the `nodes` and `services` packages.

## Known limitations

- The Brush Train log is empty because Brush only prints progress to a terminal. Turn on **With Viewer** to watch training.
- Blender has one render resolution per scene, so cameras from sources with different shapes (landscape and portrait) are all drawn with the first camera's frame shape. Positions and orientations are correct.
- Combining separately reconstructed COLMAP models is not included yet.
- Nodes run one at a time; run the graph from left to right.

## Compatibility

Blender 5.0 or newer is recommended; Blender 4.x should also work. Tested on macOS and Windows.

**Full Changelog**: https://github.com/kyjohnso/skysplat_blender/compare/v0.4.2...v0.5.0
