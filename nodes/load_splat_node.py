"""SkysplatLoadSplatNode — imports a trained splat into the scene with
Blender 5.3's native Gaussian splat support.

From 5.3, wm.ply_import recognises a 3DGS .ply and builds a PointCloud
whose type is 'GAUSSIAN_SPLAT'. This node feeds it the splat chosen from
the upstream Splat socket, so no third-party splat addon is needed.

Alignment: the import uses forward Y / up Z, which leaves positions as they
are in the file. Brush trains in the (already aligned) COLMAP frame, which
is also the frame COLMAP Cameras keys its cameras in, so the splat and the
cameras line up with no extra transform.

Idempotent re-runs: the object a previous run created is replaced, keeping
its transform and collections, so switching iterations or re-training
doesn't stack copies.

The node registers on every Blender the addon supports, but only runs on
5.3+; older versions get a message saying so.
"""
from __future__ import annotations

from pathlib import Path

try:
    import bpy
    from bpy.props import StringProperty
    HAS_BPY = True
except ImportError:
    HAS_BPY = False


MIN_BLENDER = (5, 3, 0)


if HAS_BPY:
    from .base import SkysplatNode
    from .add_menu import register_add_menu_entry

    def native_splats_supported() -> bool:
        """True when this Blender's PointCloud can be a Gaussian splat.
        Checks the RNA rather than the version number, so a build that
        carries the feature under a different version still works."""
        pc = getattr(bpy.types, "PointCloud", None)
        if pc is None:
            return False
        prop = pc.bl_rna.properties.get("type")
        return prop is not None and "GAUSSIAN_SPLAT" in prop.enum_items.keys()

    def _remove_object(obj):
        data = obj.data
        bpy.data.objects.remove(obj)
        if data is not None and data.users == 0:
            bpy.data.batch_remove([data])

    class SKYSPLAT_NODE_OT_choose_splat(bpy.types.Operator):
        """Choose which splat Load Splat imports. Run the node to load it."""
        bl_idname = "skysplat_node.choose_splat"
        bl_label = "Choose Splat"

        node_name: StringProperty()
        file_name: StringProperty(description="Splat file name; empty for the latest")

        def execute(self, context):
            tree = getattr(context.space_data, "node_tree", None)
            node = tree.nodes.get(self.node_name) if tree else None
            if node is None:
                self.report({'ERROR'}, f"Node not found: {self.node_name}")
                return {'CANCELLED'}
            node.splat_file = self.file_name
            return {'FINISHED'}

    class SkysplatLoadSplatNode(SkysplatNode):
        bl_idname = "SkysplatLoadSplatNode"
        bl_label = "Load Splat"

        splat_file: StringProperty(
            name="Splat File", default="",
            description="File name of the splat to import from the upstream "
                        "output folder. Empty imports the latest iteration",
        )
        object_name: StringProperty(
            name="Object Name", default="",
            description="Name for the imported object. Empty names it after "
                        "the file, e.g. SkySplat_export_30000",
        )

        def init(self, context):
            super().init(context)
            self.inputs.new("SkysplatSplatSocket", "Splat")

        def draw_buttons(self, context, layout):
            self.draw_status(layout)

            if not native_splats_supported():
                v = ".".join(str(n) for n in MIN_BLENDER[:2])
                layout.label(text=f"Needs Blender {v}+ for native splats", icon="ERROR")
                layout.label(text="Use Splat Output and a splat addon instead")
                return

            layout.prop(self, "object_name", text="", icon="OBJECT_DATA")

            cache = self.get_cached_output()
            files = cache.get("files", []) if cache else []
            if files:
                col = layout.column(align=True)
                op = col.operator(
                    "skysplat_node.choose_splat", text="Latest",
                    depress=not self.splat_file,
                    icon="RADIOBUT_ON" if not self.splat_file else "RADIOBUT_OFF",
                )
                op.node_name = self.name
                op.file_name = ""
                for f in reversed(files):
                    name = Path(f).name
                    chosen = self.splat_file == name
                    op = col.operator(
                        "skysplat_node.choose_splat", text=name, depress=chosen,
                        icon="RADIOBUT_ON" if chosen else "RADIOBUT_OFF",
                    )
                    op.node_name = self.name
                    op.file_name = name
            elif self.splat_file:
                layout.label(text=self.splat_file, icon="RADIOBUT_ON")

            obj_name = cache.get("object") if cache else None
            if obj_name and bpy.data.objects.get(obj_name) is not None:
                layout.label(text=f"{obj_name} ({cache.get('count', 0):,} splats)",
                             icon="OUTLINER_OB_POINTCLOUD")

            self.draw_run_row(layout)

        def params_dict(self) -> dict:
            return {"splat_file": self.splat_file, "object_name": self.object_name}

        def run(self, context):
            from ..services.splat import list_splat_files, pick_splat

            if not native_splats_supported():
                v = ".".join(str(n) for n in MIN_BLENDER[:2])
                raise RuntimeError(f"Load Splat needs Blender {v}+ (this is {bpy.app.version_string})")

            lineage = self.get_upstream_lineage("Splat")
            if lineage is None:
                raise RuntimeError("Load Splat requires an upstream Splat input that has been Run")
            ply_path = lineage.get("ply_path")
            if not ply_path:
                raise RuntimeError("Upstream Splat lineage has no ply_path")

            try:
                files = list_splat_files(ply_path)
                path = pick_splat(files, self.splat_file)
            except (FileNotFoundError, ValueError) as exc:
                raise RuntimeError(str(exc)) from exc

            obj = self._import(context, path)

            # Swap out the previous run's object, inheriting where the user
            # put it. Done after the import so a failed import keeps it.
            previous = bpy.data.objects.get(self.get_cached_output().get("object") or "")
            if previous is not None and previous is not obj and previous.type == 'POINTCLOUD':
                matrix = previous.matrix_world.copy()
                collections = list(previous.users_collection)
                was_active = context.view_layer.objects.active == previous
                _remove_object(previous)
                for coll in list(obj.users_collection):
                    coll.objects.unlink(obj)
                for coll in collections:
                    coll.objects.link(obj)
                obj.matrix_world = matrix
                if was_active:
                    context.view_layer.objects.active = obj

            name = self.object_name or f"SkySplat_{Path(path).stem}"
            obj.name = name
            obj.data.name = name

            output = {
                "object": obj.name,
                "file": path,
                "files": files,
                "count": len(obj.data.points),
            }
            self.store_output(output, self.params_dict())

        def _import(self, context, path: str):
            # Importers want object mode; leave edit/sculpt on whatever was active.
            if context.mode != 'OBJECT' and context.view_layer.objects.active is not None:
                bpy.ops.object.mode_set(mode='OBJECT')

            before = set(bpy.data.objects)
            result = bpy.ops.wm.ply_import(
                filepath=path,
                forward_axis='Y', up_axis='Z',
                global_scale=1.0, use_scene_unit=False,
                import_attributes=True,
            )
            new = [o for o in bpy.data.objects if o not in before]
            if 'FINISHED' not in result or not new:
                for o in new:
                    _remove_object(o)
                raise RuntimeError(f"PLY import failed for {path}")

            obj = new[0]
            for extra in new[1:]:
                _remove_object(extra)
            if obj.type != 'POINTCLOUD' or getattr(obj.data, "type", "") != 'GAUSSIAN_SPLAT':
                _remove_object(obj)
                raise RuntimeError(f"{Path(path).name} didn't import as a Gaussian splat")
            return obj


    classes = (SKYSPLAT_NODE_OT_choose_splat, SkysplatLoadSplatNode)

    def register():
        for cls in classes:
            bpy.utils.register_class(cls)
        register_add_menu_entry(SkysplatLoadSplatNode.bl_idname, "Load Splat")

    def unregister():
        for cls in reversed(classes):
            bpy.utils.unregister_class(cls)

else:
    def register(): pass
    def unregister(): pass
