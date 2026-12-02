# SkySplat 0.5.3

Blender 5.3 can display Gaussian splats on its own, and SkySplat now uses that. Train a splat and load it into the scene without a third-party splat addon. This release also fixes the first node in a new tree appearing as a speck.

There is no 0.5.2. This release is numbered after Blender 5.3, the version that added native splats. SkySplat's version numbers don't follow Blender's in general.

## New

- **Load Splat node** ([#68](https://github.com/kyjohnso/skysplat_blender/issues/68)). Connect it to Brush Train and click Run. The splat appears in the scene as a native Blender Gaussian splat.

  - It loads the latest iteration by default. After a run, the node lists every `export_N.ply`; choose one and Run again to swap it in.
  - The splat lands in the same coordinates as the aligned COLMAP point cloud and the cameras from **COLMAP Cameras**. No extra transform is needed.
  - Running it again replaces the splat from the last run and keeps its position and collection. Edits you made to that splat, such as deleted floaters, are lost, so finish choosing an iteration before cleaning up.
  - The object is named `SkySplat_<file>` (for example `SkySplat_export_30000`) unless you give it a name on the node.

  Load Splat needs **Blender 5.3 or newer**. On older versions the node says so and won't run. Use **Splat Output** and a splat addon there, as before.

## Fixed

- **The first node in a new SkySplat tree appeared tiny and far from the cursor.** A node editor made from a short area, such as switching the Timeline to SkySplat, starts at Blender's furthest zoom level. Enlarging the area or creating a tree didn't change that. Adding a node to an empty tree now resets the view to normal zoom first. Trees that already have nodes keep whatever zoom you chose.

## Upgrading

Remove the old version in Blender's add-on preferences, then install the zip for your platform. Projects, node trees and settings from 0.5.x carry over unchanged.

## Known limitations

Unchanged from 0.5.1:

- The Brush Train log stays empty while training runs, because Brush only prints progress to a terminal. Turn on **With Viewer** to watch training.
- Portrait and landscape cameras imported from one model all show the scene's frame shape in the viewport.

## Compatibility

Blender 5.3 is needed for Load Splat. The rest of SkySplat works on Blender 5.0 or newer, and Blender 4.x should also work.

**Full changelog:** https://github.com/kyjohnso/skysplat_blender/compare/v0.5.1...v0.5.3
