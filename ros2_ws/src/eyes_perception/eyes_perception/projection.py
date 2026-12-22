"""Pixel + eye joint angles -> bearing / point in base_link. Wraps eyes_ego.kinematics."""
import numpy as np

from eyes_ego.kinematics import EYE_CENTERS, camera_origin, pixel_to_bearing, triangulate

from .fovea import equidistant_theta


def undistort_pixel(u, v, K, D=None, distortion_model=''):
    """Fisheye (equidistant) pixel -> the pixel an ideal pinhole camera with the same K
    would see. Identity for other models / no D (current pinhole behaviour)."""
    if distortion_model != 'equidistant' or D is None:
        return u, v
    K = np.asarray(K, float).reshape(3, 3)
    xd, yd = (u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1]
    td = float(np.hypot(xd, yd))
    if td < 1e-12:
        return u, v
    th = min(float(equidistant_theta(td, D)), np.radians(89.0))
    s = np.tan(th) / td
    return K[0, 0] * xd * s + K[0, 2], K[1, 1] * yd * s + K[1, 2]


def bearing(side, u, v, K, joints, D=None, distortion_model=''):
    """Unit ray in base_link from `side` ('left'/'right') eye for pixel (u, v).

    joints: dict joint name -> angle (rad), e.g. from /joint_states.
    D, distortion_model: from camera_info; 'equidistant' undistorts the pixel first.
    """
    u, v = undistort_pixel(u, v, K, D, distortion_model)
    return pixel_to_bearing(u, v, np.asarray(K, float).reshape(3, 3),
                            joints[f'{side}_eye_pan'], joints[f'{side}_eye_tilt'])


def point_on_plane(side, u, v, K, joints, plane_z=0.0, D=None, distortion_model=''):
    """Intersect the pixel ray with the horizontal plane z = plane_z (e.g. table top)."""
    c = camera_origin(EYE_CENTERS[side], joints[f'{side}_eye_pan'], joints[f'{side}_eye_tilt'])
    d = bearing(side, u, v, K, joints, D, distortion_model)
    if abs(d[2]) < 1e-6:
        return None
    t = (plane_z - c[2]) / d[2]
    return None if t <= 0 else c + t * d


def stereo_point(uv_left, uv_right, K_left, K_right, joints, D_left=None, D_right=None,
                 distortion_model=''):
    """3D point from the same object seen by both eyes."""
    dl = bearing('left', *uv_left, K_left, joints, D_left, distortion_model)
    dr = bearing('right', *uv_right, K_right, joints, D_right, distortion_model)
    cl = camera_origin(EYE_CENTERS['left'], joints['left_eye_pan'], joints['left_eye_tilt'])
    cr = camera_origin(EYE_CENTERS['right'], joints['right_eye_pan'], joints['right_eye_tilt'])
    return triangulate(cl, dl, cr, dr)


def nearest_slot(point, slots, max_dist=0.05):
    if point is None:
        return -1
    d = np.linalg.norm(np.asarray(slots, float)[:, :2] - np.asarray(point)[:2], axis=1)
    k = int(np.argmin(d))
    return k if d[k] <= max_dist else -1
