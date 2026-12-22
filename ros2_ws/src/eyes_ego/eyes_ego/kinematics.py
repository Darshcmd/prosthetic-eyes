"""Eye kinematics shared by every package (pure numpy, no ROS).

Conventions (DESIGN.md, REP-103): base_link x forward, y left, z up.
pan  = rotation about z, + looks left.
tilt = rotation about y (applied after pan), + looks down.
Gaze direction for (pan, tilt) = Rz(pan) @ Ry(tilt) @ [1, 0, 0].
"""
import math

import numpy as np

EYE_CENTERS = {
    'left': np.array([0.0, 0.032, 0.06]),
    'right': np.array([0.0, -0.032, 0.06]),
}
JOINTS = ['left_eye_pan', 'left_eye_tilt', 'right_eye_pan', 'right_eye_tilt']
# Camera optical center sits 10 mm in front of the eye rotation center along the
# gaze axis (OV9281 USB module, lens tip at 11.2 mm; DESIGN.md v0.2, must match URDF and CAD).
CAMERA_OFFSET = 0.010
# Software limits (mechanical limits are +-0.61 / +-0.44 rad, see URDF).
PAN_LIMIT = math.radians(30.0)
TILT_LIMIT = math.radians(20.0)
# Waveshare OV9281 USB camera (A), 120 deg M7 lens: nominal full field of view at 1280x720
# (horizontal from the lens spec; vertical scaled by the 16:9 aspect, pinhole approximation).
HFOV = math.radians(120.0)
VFOV = 2 * math.atan(math.tan(HFOV / 2) * 720 / 1280)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def eye_rotation(pan, tilt):
    """Rotation from the eye (tilt link) frame to base_link."""
    return rot_z(pan) @ rot_y(tilt)


def gaze_dir(pan, tilt):
    return eye_rotation(pan, tilt)[:, 0]


def angles_to_point(eye_center, point):
    """(pan, tilt) that points the eye at a 3D point in base_link."""
    d = np.asarray(point, float) - np.asarray(eye_center, float)
    pan = math.atan2(d[1], d[0])
    tilt = math.atan2(-d[2], math.hypot(d[0], d[1]))
    return pan, tilt


def clamp_angles(pan, tilt):
    return (float(np.clip(pan, -PAN_LIMIT, PAN_LIMIT)),
            float(np.clip(tilt, -TILT_LIMIT, TILT_LIMIT)))


def vergence(point, centers=EYE_CENTERS):
    """Joint angles for linked stereo gaze: both eyes fixate the same 3D point."""
    out = {}
    for side in ('left', 'right'):
        pan, tilt = clamp_angles(*angles_to_point(centers[side], point))
        out[f'{side}_eye_pan'] = pan
        out[f'{side}_eye_tilt'] = tilt
    return out


# Optical frame: z forward, x right, y down. Link frame: x forward, y left, z up.
OPTICAL_TO_LINK = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])


def camera_origin(eye_center, pan, tilt, offset=CAMERA_OFFSET):
    """Camera optical center in base_link (moves with the eye)."""
    return np.asarray(eye_center, float) + offset * gaze_dir(pan, tilt)


def pixel_to_bearing(u, v, K, pan, tilt):
    """Unit ray direction in base_link for pixel (u, v), intrinsics K (3x3), eye angles.

    The ray starts at camera_origin(...), not at the eye center.
    """
    fx, fy, cx, cy = K[0][0], K[1][1], K[0][2], K[1][2]
    ray_opt = np.array([(u - cx) / fx, (v - cy) / fy, 1.0])
    ray = eye_rotation(pan, tilt) @ (OPTICAL_TO_LINK @ ray_opt)
    return ray / np.linalg.norm(ray)


def point_to_pixel(point, eye_center, K, pan, tilt, offset=CAMERA_OFFSET):
    """Project a base_link point into the eye camera. Returns (u, v) or None if behind."""
    d = np.asarray(point, float) - camera_origin(eye_center, pan, tilt, offset)
    p_link = eye_rotation(pan, tilt).T @ d
    p_opt = OPTICAL_TO_LINK.T @ p_link
    if p_opt[2] <= 1e-6:
        return None
    return (K[0][0] * p_opt[0] / p_opt[2] + K[0][2],
            K[1][1] * p_opt[1] / p_opt[2] + K[1][2])


def in_fov(eye_center, pan, tilt, point, hfov=HFOV, vfov=VFOV, offset=CAMERA_OFFSET):
    d = np.asarray(point, float) - camera_origin(eye_center, pan, tilt, offset)
    x, y, z = eye_rotation(pan, tilt).T @ d
    if x <= 0:
        return False
    return abs(math.atan2(y, x)) <= hfov / 2 and abs(math.atan2(z, x)) <= vfov / 2


def triangulate(c1, d1, c2, d2):
    """Midpoint of the shortest segment between two rays (stereo fixation)."""
    c1, d1, c2, d2 = (np.asarray(a, float) for a in (c1, d1, c2, d2))
    w = c1 - c2
    a, b, c = d1 @ d1, d1 @ d2, d2 @ d2
    d, e = d1 @ w, d2 @ w
    den = a * c - b * b
    if abs(den) < 1e-9:
        return None
    s = (b * e - c * d) / den
    t = (a * e - b * d) / den
    return (c1 + s * d1 + c2 + t * d2) / 2
