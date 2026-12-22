"""Pixel + eye joint angles -> bearing / point in base_link. Wraps eyes_ego.kinematics."""
import numpy as np

from eyes_ego.kinematics import EYE_CENTERS, camera_origin, pixel_to_bearing, triangulate


def bearing(side, u, v, K, joints):
    """Unit ray in base_link from `side` ('left'/'right') eye for pixel (u, v).

    joints: dict joint name -> angle (rad), e.g. from /joint_states.
    """
    return pixel_to_bearing(u, v, K, joints[f'{side}_eye_pan'], joints[f'{side}_eye_tilt'])


def point_on_plane(side, u, v, K, joints, plane_z=0.0):
    """Intersect the pixel ray with the horizontal plane z = plane_z (e.g. table top)."""
    c = camera_origin(EYE_CENTERS[side], joints[f'{side}_eye_pan'], joints[f'{side}_eye_tilt'])
    d = bearing(side, u, v, K, joints)
    if abs(d[2]) < 1e-6:
        return None
    t = (plane_z - c[2]) / d[2]
    return None if t <= 0 else c + t * d


def stereo_point(uv_left, uv_right, K_left, K_right, joints):
    """3D point from the same object seen by both eyes."""
    dl = bearing('left', *uv_left, K_left, joints)
    dr = bearing('right', *uv_right, K_right, joints)
    cl = camera_origin(EYE_CENTERS['left'], joints['left_eye_pan'], joints['left_eye_tilt'])
    cr = camera_origin(EYE_CENTERS['right'], joints['right_eye_pan'], joints['right_eye_tilt'])
    return triangulate(cl, dl, cr, dr)


def nearest_slot(point, slots, max_dist=0.05):
    if point is None:
        return -1
    d = np.linalg.norm(np.asarray(slots, float)[:, :2] - np.asarray(point)[:2], axis=1)
    k = int(np.argmin(d))
    return k if d[k] <= max_dist else -1
