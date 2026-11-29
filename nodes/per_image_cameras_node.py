"""SkysplatPerImageCamerasNode — give every image in a Frames input its own
COLMAP camera, for folders of stills from mixed cameras/zooms/orientations.

Stages each image into its own subfolder (services/frames.split_frame_dir),
so COLMAP's --single_camera_per_folder solves one set of intrinsics per image.
Wire it between a Frames Folder and Merge Frames (to combine with videos) or
straight into COLMAP Reconstruct (photos only). Stills that all share one
camera don't need it — connect their Frames Folder directly."""
from __future__ import annotations

from pathlib import Path

try:
    import bpy
    HAS_BPY = True
except ImportError:
    HAS_BPY = False

if HAS_BPY:
    from .base import SkysplatNode
    from .add_menu import register_add_menu_entry

    class SkysplatPerImageCamerasNode(SkysplatNode):
        bl_idname = "SkysplatPerImageCamerasNode"
        bl_label = "Per-Image Cameras"

        def init(self, context):
            super().init(context)
            self.inputs.new("SkysplatFramesSocket", "Frames")
            self.outputs.new("SkysplatFramesSocket", "Frames")

        def draw_buttons(self, context, layout):
            self.draw_status(layout)
            self.draw_run_row(layout)

        def params_dict(self) -> dict:
            return {}

        def run(self, context):
            from ..services.frames import split_frame_dir

            lineage = self.get_upstream_lineage("Frames")
            if lineage is None:
                raise RuntimeError("Per-Image Cameras requires an upstream Frames input that has been Run")
            path = lineage.get("path")
            if not path or not Path(path).exists():
                raise RuntimeError(f"Upstream frames path missing or doesn't exist: {path}")

            split_root = self.get_workspace_dir() / "split"
            mapping = split_frame_dir(Path(path), split_root)
            if not mapping:
                raise RuntimeError(f"No images found in {path}")

            output = {
                "Frames": {
                    "path": split_root,
                    "source_id": lineage.get("source_id") or Path(path).name,
                    "image_count": len(mapping),
                    "sources": mapping,  # {subdir_name: image filename}
                }
            }
            self.store_output(output, self.params_dict())


    classes = (SkysplatPerImageCamerasNode,)

    def register():
        for cls in classes:
            bpy.utils.register_class(cls)
        register_add_menu_entry(SkysplatPerImageCamerasNode.bl_idname, "Per-Image Cameras")

    def unregister():
        for cls in reversed(classes):
            bpy.utils.unregister_class(cls)

else:
    def register(): pass
    def unregister(): pass
