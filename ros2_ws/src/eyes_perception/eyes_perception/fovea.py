"""Software fovea: centre crop that emulates a narrow lens (no ROS).

The crop width follows from the requested horizontal field of view through the
pinhole model: w = 2 fx tan(fov/2). The crop keeps the full image's aspect ratio,
is centred on the principal point and is clamped to the image. Intrinsics shift
by the crop origin. On the 120 deg OV9281 lens the pinhole model is only an
approximation until the camera is calibrated.
"""
import math


def fovea_roi(width, height, K, fov_deg=40.0):
    """Returns (x0, y0, w, h) of the crop in full-image pixels."""
    fx, cx, cy = K[0], K[2], K[5]
    w = int(round(2 * fx * math.tan(math.radians(fov_deg) / 2)))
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
