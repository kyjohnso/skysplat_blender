# SkySplat 0.5.1

A bug-fix release for 0.5.0. If Brush training works for you today, nothing changes; if it died instantly on Windows, this is the fix.

## Fixed

- **Brush training aborted before the first step on Windows** when Blender was started from the Start menu or a desktop shortcut ([#65](https://github.com/kyjohnso/skysplat_blender/issues/65)). The log showed a `cubecl-common ... cache_file.rs` panic followed by a burn-fusion panic.

  Brush's GPU backend saves a tuning cache in a `target/` folder inside its working directory. SkySplat never set that directory, so Brush inherited Blender's, which for a shortcut launch is the read-only install folder under Program Files. Brush now always runs in `~/skysplat_workspace/brush_cache/`, from both the Brush Train node and the legacy sidebar panel.

  As a side effect the tuning results are kept between runs on every platform, rather than landing wherever Blender happened to be started from.

## For developers

- `build_release_zipfiles.py` builds the same four zips as the shell script using only the Python standard library, so a test zip can be built on Windows without `zip`:

  ```
  python build_release_zipfiles.py 0.5.1 --platform win
  ```

  The version argument only names the files. It does not publish anything.

## Upgrading

Remove the old version in Blender's add-on preferences, then install the zip for your platform. Projects, node trees and settings from 0.5.0 carry over unchanged.

You may see a new `brush_cache` folder in `~/skysplat_workspace/`. It is small and safe to delete; Brush recreates it on the next run.

## Known limitations

Unchanged from 0.5.0:

- The Brush Train log stays empty while training runs, because Brush only prints progress to a terminal. Turn on **With Viewer** to watch training.
- Portrait and landscape cameras imported from one model all show the scene's frame shape in the viewport.

## Compatibility

Blender 5.0 or newer is recommended; Blender 4.x should also work.

**Full changelog:** https://github.com/kyjohnso/skysplat_blender/compare/v0.5.0...v0.5.1
