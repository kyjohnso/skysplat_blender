"""Tests for the empty-tree view reset rule in nodes/add_menu.py."""
from nodes.add_menu import needs_view_reset


def test_empty_tree_at_min_zoom_resets():
    # A node editor made from the Timeline starts at ~20 view units/px.
    assert needs_view_reset(0, 20.0)


def test_empty_tree_zoomed_in_resets():
    assert needs_view_reset(0, 0.1)


def test_empty_tree_normal_zoom_kept():
    assert not needs_view_reset(0, 1.0)
    assert not needs_view_reset(0, 1.37)


def test_tree_with_nodes_never_resets():
    assert not needs_view_reset(3, 20.0)
