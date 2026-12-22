"""Colour-blob detector for the cup game (runs anywhere, no GPU, no model file).

Returns detections as (class_name, score, cx, cy, w, h) in pixels.
"""
import cv2
import numpy as np

# HSV ranges (OpenCV: H 0..179). Tune for your cups/balls and lighting.
DEFAULT_CLASSES = {
    'cup': [((100, 120, 50), (130, 255, 255))],                              # blue cups
    'ball': [((0, 120, 70), (10, 255, 255)), ((170, 120, 70), (179, 255, 255))],  # red ball
}


def detect_color_blobs(bgr, classes=None, min_area=150):
    classes = classes or DEFAULT_CLASSES
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    out = []
    for name, ranges in classes.items():
        mask = np.zeros(hsv.shape[:2], np.uint8)
        for lo, hi in ranges:
            mask |= cv2.inRange(hsv, np.array(lo, np.uint8), np.array(hi, np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, _, stats, cents = cv2.connectedComponentsWithStats(mask)
        for k in range(1, n):
            x, y, w, h, area = stats[k]
            if area < min_area:
                continue
            fill = area / float(w * h)
            out.append((name, float(min(1.0, fill)), float(cents[k][0]), float(cents[k][1]),
                        float(w), float(h)))
    return out


# Mono camera (OV9281): classes by grey level. Example: dark cups on a light table,
# a bright (white) ball. Tune for your props and lighting.
DEFAULT_GRAY_CLASSES = {'cup': (0, 60), 'ball': (220, 255)}


def detect_gray_blobs(gray, classes=None, min_area=150):
    classes = classes or DEFAULT_GRAY_CLASSES
    out = []
    for name, (lo, hi) in classes.items():
        mask = cv2.inRange(gray, int(lo), int(hi))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, _, stats, cents = cv2.connectedComponentsWithStats(mask)
        for k in range(1, n):
            x, y, w, h, area = stats[k]
            if area < min_area:
                continue
            out.append((name, float(min(1.0, area / float(w * h))), float(cents[k][0]),
                        float(cents[k][1]), float(w), float(h)))
    return out
