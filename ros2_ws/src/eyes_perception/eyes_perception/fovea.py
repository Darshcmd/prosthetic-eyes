"""Software fovea: centre crop (or fisheye-to-pinhole remap) that emulates a narrow lens (no ROS).

The crop width follows from the requested horizontal field of view through the
camera model: pinhole w = 2 fx tan(fov/2), or for distortion_model 'equidistant'
(OV9281 fisheye, OpenCV cv::fisheye) w = 2 fx theta_d(fov/2). The crop keeps the
full image's aspect ratio, is centred on the principal point and is clamped to the
image. Intrinsics shift by the crop origin (valid for both models; D is unchanged).
rectify_maps() turns a fisheye fovea into a true pinhole view instead.
"""
import math

import numpy as np


def equidistant_theta_d(theta, D):
    """Distorted angle theta_d = theta (1 + k1 t^2 + k2 t^4 + k3 t^6 + k4 t^8); r = f theta_d."""
    k = list(D)[:4] + [0.0] * (4 - len(list(D)[:4]))
    t2 = theta * theta
    return theta * (1 + t2 * (k[0] + t2 * (k[1] + t2 * (k[2] + t2 * k[3]))))


def equidistant_theta(theta_d, D, iters=20):
    """Inverse of equidistant_theta_d (Newton), elementwise on arrays."""
    k = list(D)[:4] + [0.0] * (4 - len(list(D)[:4]))
    th = np.array(theta_d, dtype=float)
    for _ in range(iters):
        t2 = th * th
        f = th * (1 + t2 * (k[0] + t2 * (k[1] + t2 * (k[2] + t2 * k[3])))) - theta_d
        df = 1 + t2 * (3 * k[0] + t2 * (5 * k[1] + t2 * (7 * k[2] + t2 * 9 * k[3])))
        th = th - f / df
    return th


def fovea_roi(width, height, K, fov_deg=40.0, D=None, distortion_model=''):
    """Returns (x0, y0, w, h) of the crop in full-image pixels."""
    fx, cx, cy = K[0], K[2], K[5]
    half = math.radians(fov_deg) / 2
    if distortion_model == 'equidistant' and D is not None:
        w = int(round(2 * fx * equidistant_theta_d(half, D)))
    else:
        w = int(round(2 * fx * math.tan(min(half, math.radians(89.9)))))
    w = max(2, min(width, w))
    h = max(2, min(height, int(round(w * height / width))))
    x0 = int(round(min(max(cx - w / 2, 0), width - w)))
    y0 = int(round(min(max(cy - h / 2, 0), height - h)))
    return x0, y0, w, h


def crop_intrinsics(K, P, x0, y0):
    """K (9 values) and P (12 values) for the cropped image."""
    K = list(K)
    P = list(P)
    K[2] -= x0
    K[5] -= y0
    P[2] -= x0
    P[6] -= y0
    return K, P


def crop(img, roi):
    x0, y0, w, h = roi
    return img[y0:y0 + h, x0:x0 + w]


def rectify_maps(K, D, width, height, fov_deg=40.0):
    """cv2.remap maps for a pinhole fovea of fov_deg (horizontal) from an equidistant image.

    Output size = fovea_roi size; returns (map1, map2, K_new, P_new) with K_new/P_new the
    pinhole intrinsics (distortion zero) of the remapped image.
    """
    import cv2
    K = np.asarray(K, float).reshape(3, 3)
    _, _, w, h = fovea_roi(width, height, K.reshape(-1), fov_deg, D, 'equidistant')
    f = w / (2 * math.tan(math.radians(fov_deg) / 2))
    Kn = np.array([[f, 0, (w - 1) / 2.0], [0, f, (h - 1) / 2.0], [0, 0, 1]])
    m1, m2 = cv2.fisheye.initUndistortRectifyMap(
        K, np.asarray(D, float).reshape(4, 1), np.eye(3), Kn, (w, h), cv2.CV_32FC1)
    P = np.hstack([Kn, np.zeros((3, 1))])
    return m1, m2, Kn.reshape(-1).tolist(), P.reshape(-1).tolist()
