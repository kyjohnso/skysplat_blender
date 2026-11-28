"""Apply a 4×4 transform to a COLMAP sparse model.

Transforms BOTH the 3D points and the camera poses. Camera poses must
be re-derived because COLMAP stores world→camera transforms (rotation
quaternion + translation), so applying a world transform requires
inverting the camera matrix, applying the world transform, and
reinverting.

Pure module: uses numpy + mathutils (both pip-installable). No bpy.
"""
from __future__ import annotations

import numpy as np
from mathutils import Matrix, Vector

# Dual-import: relative works in Blender, absolute works under pytest.
try:
    from ..utils.read_write_model import Image, Point3D, qvec2rotmat, rotmat2qvec
except ImportError:
    from utils.read_write_model import Image, Point3D, qvec2rotmat, rotmat2qvec

from .colmap import ColmapModel


def apply_transform(model: ColmapModel, mat4: Matrix) -> ColmapModel:
    """Return a new ColmapModel with cameras and points transformed by mat4.

    The transform is interpreted as a world transform — points and
    camera positions are placed by mat4 @ point. The original model
    is not mutated.
    """
    rot_world, scale, trans_world = _decompose_similarity(mat4)
    new_points = {
        pid: _transform_point(p, mat4) for pid, p in model.points3D.items()
    }
    new_images = {
        iid: _transform_image_pose(img, rot_world, scale, trans_world)
        for iid, img in model.images.items()
    }
    # Cameras (intrinsics) are unchanged by a world transform.
    return ColmapModel(cameras=dict(model.cameras), images=new_images, points3D=new_points)


def _decompose_similarity(mat4: Matrix):
    """Split mat4 into (rotation 3x3, uniform scale, translation).

    A COLMAP pose is a rigid world->camera transform, so the only world
    transforms it can absorb are similarities: rotation + translation +
    UNIFORM scale. Non-uniform scale or a mirror would need a sheared or
    left-handed camera, which the format can't store.
    """
    m = np.array(mat4, dtype=float)
    linear = m[:3, :3]
    axis_scales = np.linalg.norm(linear, axis=0)
    scale = float(axis_scales.mean())
    if scale <= 0 or not np.allclose(axis_scales, scale, rtol=1e-3):
        raise ValueError(
            "COLMAP models can only be transformed with uniform scale; got "
            f"per-axis scale {tuple(round(float(v), 4) for v in axis_scales)}. "
            "Set X/Y/Z scale to the same value."
        )
    rot = linear / scale
    if np.linalg.det(rot) < 0:
        raise ValueError(
            "COLMAP models can't be mirrored (negative scale on an odd number of axes)."
        )
    return rot, scale, m[:3, 3]


def _transform_point(point: Point3D, mat4: Matrix) -> Point3D:
    p = Vector((point.xyz[0], point.xyz[1], point.xyz[2]))
    p_new = mat4 @ p
    return Point3D(
        id=point.id,
        xyz=np.array([p_new.x, p_new.y, p_new.z]),
        rgb=point.rgb,
        error=point.error,
        image_ids=point.image_ids,
        point2D_idxs=point.point2D_idxs,
    )


def _transform_image_pose(image: Image, rot_world, scale: float, trans_world) -> Image:
    # COLMAP stores world->camera (R_wc, t_wc): x_cam = R_wc @ P_w + t_wc.
    # The world moves by a similarity, P_w_new = scale * R_world @ P_w + t_world.
    # Substituting P_w and multiplying through by scale (camera-frame
    # distances grow with the scene, the rotation stays a pure rotation):
    #   R_wc_new = R_wc @ R_world.T
    #   t_wc_new = scale * t_wc - R_wc_new @ t_world
    R_wc = qvec2rotmat(image.qvec)
    t_wc = np.array(image.tvec, dtype=float)

    R_wc_new = R_wc @ rot_world.T
    t_wc_new = scale * t_wc - R_wc_new @ trans_world

    return Image(
        id=image.id,
        qvec=rotmat2qvec(R_wc_new),
        tvec=t_wc_new,
        camera_id=image.camera_id,
        name=image.name,
        xys=image.xys,
        point3D_ids=image.point3D_ids,
    )
