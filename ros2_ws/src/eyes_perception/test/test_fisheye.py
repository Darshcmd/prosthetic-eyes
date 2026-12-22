"""Equidistant (fisheye) support in fovea and projection; pinhole stays the fallback."""
import math

import cv2
import numpy as np

from eyes_ego.kinematics import EYE_CENTERS, camera_origin, eye_rotation, OPTICAL_TO_LINK
from eyes_perception.fovea import (crop_intrinsics, equidistant_theta, equidistant_theta_d,
                                   fovea_roi, rectify_maps)
from eyes_perception.projection import bearing, point_on_plane, undistort_pixel

K = np.array([[550.0, 0, 641.0], [0, 549.0, 362.0], [0, 0, 1]])
D = np.array([-0.03, 0.01, -0.004, 0.001])
JOINTS = {'left_eye_pan': 0.1, 'left_eye_tilt': 0.3, 'right_eye_pan': 0, 'right_eye_tilt': 0}


def fisheye_pixel(p_opt, K=K, D=D):
    uv, _ = cv2.fisheye.projectPoints(np.asarray(p_opt, float).reshape(1, 1, 3),
                                      np.zeros(3), np.zeros(3), K, D)
    return uv.reshape(2)


def test_theta_inverse():
    th = np.radians(np.linspace(0, 80, 30))
    assert np.allclose(equidistant_theta(equidistant_theta_d(th, D), D), th, atol=1e-10)


def test_undistort_matches_opencv():
    for p in ([0.3, -0.2, 1.0], [1.5, 0.8, 1.0], [-2.0, 1.0, 1.0]):     # up to ~66 deg off-axis
        u, v = fisheye_pixel(p)
        x, y = undistort_pixel(u, v, K, D, 'equidistant')
        assert np.allclose([x, y], [K[0, 0] * p[0] / p[2] + K[0, 2], K[1, 1] * p[1] / p[2] + K[1, 2]],
                           atol=1e-6)
    assert undistort_pixel(10.0, 20.0, K, D, 'plumb_bob') == (10.0, 20.0)   # fallback unchanged


def test_fisheye_table_point_roundtrip():
    p = np.array([0.30, 0.22, 0.0])     # ~27 deg off the optical axis
    pan, tilt = JOINTS['left_eye_pan'], JOINTS['left_eye_tilt']
    c = camera_origin(EYE_CENTERS['left'], pan, tilt)
    p_opt = OPTICAL_TO_LINK.T @ (eye_rotation(pan, tilt).T @ (p - c))
    u, v = fisheye_pixel(p_opt)
    q = point_on_plane('left', u, v, K, JOINTS, 0.0, D=D, distortion_model='equidistant')
    assert np.allclose(p, q, atol=1e-6)
    d = bearing('left', u, v, K, JOINTS, D, 'equidistant')
    assert np.allclose(d, (p - c) / np.linalg.norm(p - c), atol=1e-9)
    # ignoring the fisheye model would put the cup centimetres away
    assert np.linalg.norm(point_on_plane('left', u, v, K, JOINTS, 0.0) - p) > 0.01


def test_fovea_roi_equidistant():
    Kf = K.reshape(-1)
    _, _, w, h = fovea_roi(1280, 720, Kf, 40, D, 'equidistant')
    assert w == round(2 * 550 * equidistant_theta_d(math.radians(20), D))
    # pinhole fallback is unchanged when the model is not equidistant
    assert fovea_roi(1280, 720, Kf, 40, D, 'plumb_bob')[2] == round(2 * 550 * math.tan(math.radians(20)))
    # the crop edge sits at +-20 deg for the true fisheye camera
    x0, y0, w, h = fovea_roi(1280, 720, Kf, 40, D, 'equidistant')
    u_edge = fisheye_pixel([math.tan(math.radians(20)), 0, 1])[0]
    assert abs((x0 + w) - u_edge) < 1.5
    K2, _ = crop_intrinsics(Kf, np.hstack([K, np.zeros((3, 1))]).reshape(-1), x0, y0)
    u, v = fisheye_pixel([0.2, 0.1, 1.0])
    assert np.allclose(undistort_pixel(u - x0, v - y0, K2, D, 'equidistant'),
                       np.array(undistort_pixel(u, v, K, D, 'equidistant')) - [x0, y0], atol=1e-6)


def test_rectify_maps_give_pinhole_fovea():
    m1, m2, Kn, Pn = rectify_maps(K, D, 1280, 720, 40)
    Kn = np.reshape(Kn, (3, 3))
    h, w = m1.shape
    assert abs(Kn[0, 0] - w / (2 * math.tan(math.radians(20)))) < 1e-6 and len(Pn) == 12
    p = np.array([0.15, -0.08, 1.0])
    up, vp = Kn[0, 0] * p[0] + Kn[0, 2], Kn[1, 1] * p[1] + Kn[1, 2]      # pinhole pixel
    src = (m1[int(round(vp)), int(round(up))], m2[int(round(vp)), int(round(up))])
    # source of that rectified pixel = fisheye projection of the same ray (to rounding)
    assert np.allclose(src, fisheye_pixel(p), atol=1.0)
