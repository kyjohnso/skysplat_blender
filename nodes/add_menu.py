"""SkySplat node add-menu wiring.

Exposes a global registry that node modules append themselves to via
register_add_menu_entry(). The Add menu (Shift-A) reads from this
registry to populate the SkySplat submenu.
"""
from __future__ import annotations

try:
    import bpy
    from bpy.types import Menu
    HAS_BPY = True
except ImportError:
    HAS_BPY = False
    Menu = object


_entries: list[tuple[str, str]] = []  # (bl_idname, label)

# Zoom range (view units per pixel) treated as "normal" for an empty tree.
# A node editor made from a short area (e.g. the Timeline) starts at
# Blender's minimum zoom, ~20 units/px, and keeps it when the area is
# enlarged or a tree is created, so the first node would land tiny and far
# off. Outside this range an empty tree's view is reset to 1:1 first.
NORMAL_SCALE_RANGE = (0.5, 2.0)


def needs_view_reset(node_count: int, units_per_px: float) -> bool:
    """True when the view should be reset before adding a node: only for
    an empty tree, so a user's deliberate zoom on a real graph is kept."""
    lo, hi = NORMAL_SCALE_RANGE
    return node_count == 0 and not (lo <= units_per_px <= hi)


def register_add_menu_entry(bl_idname: str, label: str) -> None:
    """Called by node modules at registration time to add themselves
    to the Shift-A menu."""
    _entries.append((bl_idname, label))


def clear_add_menu_entries() -> None:
    _entries.clear()


def add_menu_entries() -> tuple:
    """All registered (bl_idname, label) pairs. Also used by
    link_drag_search to discover node types."""
    return tuple(_entries)


if HAS_BPY:

    def _view_window_region(context):
        area = context.area
        if area is None or area.type != 'NODE_EDITOR':
            return None
        return next((r for r in area.regions if r.type == 'WINDOW'), None)

    def _view_center_and_scale(region):
        v = region.view2d
        x0, y0 = v.region_to_view(0, 0)
        x1, y1 = v.region_to_view(region.width, region.height)
        return ((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0) / max(region.width, 1)

    def reset_empty_tree_view(context) -> bool:
        """Reset an empty SkySplat tree's view to 1:1 zoom, keeping its
        center. Returns True if the view was changed."""
        space = context.space_data
        tree = getattr(space, "edit_tree", None)
        region = _view_window_region(context)
        if tree is None or region is None:
            return False
        center, scale = _view_center_and_scale(region)
        if not needs_view_reset(len(tree.nodes), scale):
            return False
        with context.temp_override(area=context.area, region=region):
            bpy.ops.view2d.reset()
            # reset keeps the bottom-left corner, so pan back to the old
            # center. At 1:1, pixels and view units are the same.
            new_center, _ = _view_center_and_scale(region)
            bpy.ops.view2d.pan(
                deltax=round(center[0] - new_center[0]),
                deltay=round(center[1] - new_center[1]),
            )
        return True

    class SKYSPLAT_NODE_OT_add_node(bpy.types.Operator):
        """Add a SkySplat node at the mouse, fixing a zoomed-out empty view first"""
        bl_idname = "skysplat_node.add_node"
        bl_label = "Add SkySplat Node"
        bl_options = {'INTERNAL'}

        type: bpy.props.StringProperty()

        def invoke(self, context, event):
            reset_empty_tree_view(context)
            # node.add_node reads the mouse position itself, against the
            # (possibly just reset) view.
            return bpy.ops.node.add_node('INVOKE_DEFAULT', type=self.type, use_transform=True)

    class NODE_MT_skysplat_add(Menu):
        bl_idname = "NODE_MT_skysplat_add"
        bl_label = "SkySplat"

        def draw(self, context):
            layout = self.layout
            for idname, label in _entries:
                op = layout.operator("skysplat_node.add_node", text=label)
                op.type = idname


    def _draw_skysplat_submenu(self, context):
        if context.space_data.tree_type != "SkySplatNodeTree":
            return
        # Note: this menu can't feed Blender's native link-drag-search —
        # that popup is hard-disabled for custom trees (NTREE_CUSTOM) in
        # node_relationships.cc. See link_drag_search.py for our own.
        self.layout.menu(NODE_MT_skysplat_add.bl_idname, icon="NODETREE")


    classes = (SKYSPLAT_NODE_OT_add_node, NODE_MT_skysplat_add)

    def register():
        for cls in classes:
            bpy.utils.register_class(cls)
        bpy.types.NODE_MT_add.append(_draw_skysplat_submenu)

    def unregister():
        bpy.types.NODE_MT_add.remove(_draw_skysplat_submenu)
        for cls in reversed(classes):
            bpy.utils.unregister_class(cls)
        clear_add_menu_entries()

else:
    def register(): pass
    def unregister(): pass
