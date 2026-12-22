"""YOLO helpers for detector_node (no ROS, no ultralytics import).

OV9281 frames are mono8; COCO models expect 3 channels, so grey is replicated to
BGR. parse_results turns one ultralytics Results object into the node's tuples.
"""
import cv2


def to_bgr(img):
    """mono8 (H, W) or (H, W, 1) -> BGR; 3-channel images pass through."""
    if img.ndim == 2 or img.shape[2] == 1:
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    return img


def parse_results(res, keep=()):
    """Results -> [(name, score, cx, cy, w, h)] in pixels, only classes in keep
    (empty keep = all classes)."""
    keep = set(keep)
    out = []
    for b in res.boxes:
        name = res.names[int(b.cls[0])]
        if keep and name not in keep:
            continue
        cx, cy, w, h = (float(x) for x in b.xywh[0])
        out.append((name, float(b.conf[0]), cx, cy, w, h))
    return out


def run(model, img, conf=0.25, keep=()):
    """Runs an ultralytics model on a mono8 or BGR image."""
    res = model(to_bgr(img), conf=conf, verbose=False)[0]
    return parse_results(res, keep)
