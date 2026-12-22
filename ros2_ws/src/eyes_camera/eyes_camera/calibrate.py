"""Fisheye (equidistant) calibration of one OV9281 eye, plus camera_info loading (no ROS).

  calibrate_eye --side left                       # capture from /dev/left_eye_cam, calibrate, write
  calibrate_eye --side left --images 'shots/left/*.png'   # calibrate from saved images

Model: OpenCV fisheye = ROS "equidistant" (image_geometry uses cv::fisheye):
  theta_d = theta (1 + k1 theta^2 + k2 theta^4 + k3 theta^6 + k4 theta^8),  r = f theta_d.
Output: a ROS camera_calibration yaml (default ~/.ros/camera_info/<side>_eye.yaml, the
camera_info_manager default) that camera_node prefers over the nominal model.
A calibration is rejected (nothing written, exit code 1) when it has too few views, a high
RMS reprojection error, poor image coverage, no tilted views, or implausible intrinsics.
Board (docs/hardware/CALIBRATION.md): 9 x 6 inner corners, 25 mm squares.
"""
import argparse
import datetime
import glob
import math
import os
import re
import sys
import time

import cv2
import numpy as np
import yaml

PATTERN = (9, 6)          # inner corners (cols, rows) = OpenCV patternSize
SQUARE = 0.025            # m
NOMINAL_F_MM, PIXEL_UM = 1.65, 3.0        # M7 lens EFL, OV9281 pixel pitch
NOMINAL_WIDTH = 1280                      # nominal f = 550 px at full sensor width

# Acceptance thresholds
MIN_VIEWS = 15
MAX_RMS = 0.5             # px
MIN_COVERAGE = 0.7        # fraction of an 8 x 5 grid of image cells that hold a corner
MIN_TILT_DEG = 20.0       # at least one view with the board this far from fronto-parallel
F_RANGE = (0.7, 1.4)      # fx / nominal f
C_TOL = 0.1               # |c - image centre| / image size
GRID = (8, 5)


def calib_dir():
    return os.path.join(os.path.expanduser('~'), '.ros', 'camera_info')


def default_output(camera_name):
    return os.path.join(calib_dir(), f'{camera_name}.yaml')


def nominal_f(width=NOMINAL_WIDTH):
    """Datasheet focal length in pixels, scaled if the stream is resized from 1280 wide."""
    return NOMINAL_F_MM / (PIXEL_UM * 1e-3) * width / NOMINAL_WIDTH


def board_points(pattern=PATTERN, square=SQUARE):
    cols, rows = pattern
    obj = np.zeros((rows * cols, 1, 3), np.float64)
    obj[:, 0, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square
    return obj


def find_corners(gray, pattern=PATTERN, fast=False):
    """Sub-pixel checkerboard corners (N x 1 x 2 float64) or None."""
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    if fast:
        flags |= cv2.CALIB_CB_FAST_CHECK
    ok, c = cv2.findChessboardCorners(gray, pattern, flags=flags)
    if ok:
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.01)
        c = cv2.cornerSubPix(gray, c, (5, 5), (-1, -1), crit)
    elif not fast:
        ok, c = cv2.findChessboardCornersSB(gray, pattern, flags=cv2.CALIB_CB_ACCURACY)
    return c.reshape(-1, 1, 2).astype(np.float64) if ok else None


def coverage(img_points, image_size, grid=GRID):
    """Fraction of grid cells (image split grid[0] x grid[1]) that contain a corner."""
    w, h = image_size
    pts = np.concatenate([p.reshape(-1, 2) for p in img_points]) if img_points else np.zeros((0, 2))
    ix = np.clip((pts[:, 0] / w * grid[0]).astype(int), 0, grid[0] - 1)
    iy = np.clip((pts[:, 1] / h * grid[1]).astype(int), 0, grid[1] - 1)
    return len(set(zip(ix.tolist(), iy.tolist()))) / float(grid[0] * grid[1])


def _tilt_deg(rvec):
    R, _ = cv2.Rodrigues(np.asarray(rvec, np.float64))
    return math.degrees(math.acos(min(1.0, abs(R[2, 2]))))   # board normal vs optical axis


def calibrate_fisheye(img_points, image_size, pattern=PATTERN, square=SQUARE, max_drop=5):
    """cv2.fisheye.calibrate (k1..k4, no skew). Views that make the problem ill-conditioned
    are dropped (at most max_drop). Returns a result dict; raises ValueError if it cannot run."""
    w, h = image_size
    views = [np.asarray(p, np.float64).reshape(-1, 1, 2) for p in img_points]
    idx = list(range(len(views)))
    flags = (cv2.fisheye.CALIB_RECOMPUTE_EXTRINSIC | cv2.fisheye.CALIB_CHECK_COND
             | cv2.fisheye.CALIB_FIX_SKEW | cv2.fisheye.CALIB_USE_INTRINSIC_GUESS)
    crit = (cv2.TERM_CRITERIA_COUNT + cv2.TERM_CRITERIA_EPS, 200, 1e-9)
    dropped = []
    while True:
        if len(idx) < 3:
            raise ValueError('fewer than 3 usable views')
        f0 = nominal_f(w)
        K = np.array([[f0, 0, (w - 1) / 2.0], [0, f0, (h - 1) / 2.0], [0, 0, 1]])
        D = np.zeros((4, 1))
        obj = [board_points(pattern, square)] * len(idx)
        try:
            _, K, D, rvecs, tvecs = cv2.fisheye.calibrate(
                obj, [views[i] for i in idx], (w, h), K, D, flags=flags, criteria=crit)
            break
        except cv2.error as e:
            m = re.search(r'input array (\d+)', str(e))
            if not m or len(dropped) >= max_drop:
                raise ValueError(f'calibration failed: {str(e).strip().splitlines()[-1]}')
            dropped.append(idx.pop(int(m.group(1))))
    errs, sq = [], []
    for i, rv, tv in zip(idx, rvecs, tvecs):
        proj, _ = cv2.fisheye.projectPoints(board_points(pattern, square), rv, tv, K, D)
        d = (proj - views[i]).reshape(-1, 2)
        sq.append((d ** 2).sum(axis=1))
        errs.append(float(np.sqrt((d ** 2).sum(axis=1).mean())))
    return {
        'K': K, 'D': D.reshape(-1), 'image_size': (w, h),
        'rms': float(np.sqrt(np.concatenate(sq).mean())),
        'view_rms': errs, 'used': idx, 'dropped': dropped,
        'coverage': coverage([views[i] for i in idx], (w, h)),
        'max_tilt_deg': max(_tilt_deg(rv) for rv in rvecs),
    }


def assess(res, min_views=MIN_VIEWS, max_rms=MAX_RMS, min_coverage=MIN_COVERAGE,
           min_tilt_deg=MIN_TILT_DEG):
    """List of reasons to reject the calibration (empty = accept)."""
    w, h = res['image_size']
    K = res['K']
    bad = []
    if len(res['used']) < min_views:
        bad.append(f"only {len(res['used'])} usable views (need {min_views})")
    if not res['rms'] <= max_rms:
        bad.append(f"RMS reprojection error {res['rms']:.3f} px > {max_rms} px")
    if res['coverage'] < min_coverage:
        bad.append(f"corners cover {res['coverage']:.0%} of the image (need {min_coverage:.0%}); "
                   'move the board into the corners and edges')
    if res['max_tilt_deg'] < min_tilt_deg:
        bad.append(f"max board tilt {res['max_tilt_deg']:.0f} deg (need {min_tilt_deg:.0f}); "
                   'tilt the board')
    f0 = nominal_f(w)
    for name, f in (('fx', K[0, 0]), ('fy', K[1, 1])):
        if not F_RANGE[0] * f0 <= f <= F_RANGE[1] * f0:
            bad.append(f'{name} = {f:.1f} px implausible (nominal {f0:.0f})')
    if abs(K[0, 2] - w / 2) > C_TOL * w or abs(K[1, 2] - h / 2) > C_TOL * h:
        bad.append(f'principal point ({K[0, 2]:.1f}, {K[1, 2]:.1f}) far from image centre')
    if not np.all(np.isfinite(res['D'])):
        bad.append('non-finite distortion')
    return bad


def camera_info_dict(K, D, image_size, camera_name):
    """ROS camera_calibration yaml content, distortion_model equidistant (D = k1..k4)."""
    w, h = image_size
    K = np.asarray(K, float)
    P = np.hstack([K, np.zeros((3, 1))])
    m = lambda a, r, c: {'rows': r, 'cols': c,  # noqa: E731
                         'data': [float(x) for x in np.asarray(a).reshape(-1)]}
    return {
        'image_width': int(w), 'image_height': int(h), 'camera_name': camera_name,
        'camera_matrix': m(K, 3, 3),
        'distortion_model': 'equidistant',
        'distortion_coefficients': m(np.asarray(D).reshape(-1)[:4], 1, 4),
        'rectification_matrix': m(np.eye(3), 3, 3),
        'projection_matrix': m(P, 3, 4),
    }


def write_camera_info(path, res, camera_name, note=''):
    d = camera_info_dict(res['K'], res['D'], res['image_size'], camera_name)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    head = (f"# Fisheye (equidistant) calibration written by calibrate_eye, "
            f"{datetime.datetime.now().isoformat(timespec='seconds')}\n"
            f"# RMS reprojection error {res['rms']:.3f} px, {len(res['used'])} views, "
            f"coverage {res['coverage']:.0%}, max tilt {res['max_tilt_deg']:.0f} deg. {note}\n")
    with open(path, 'w') as f:
        f.write(head)
        yaml.safe_dump(d, f, default_flow_style=None, sort_keys=False)


# ---------------------------------------------------------------- camera_info for the node

def load_camera_info(path):
    """ROS camera_calibration yaml -> plain dict (keys width, height, distortion_model, d, k, r, p)."""
    if path.startswith('file://'):
        path = path[len('file://'):]
    with open(os.path.expanduser(path)) as f:
        d = yaml.safe_load(f)
    return {
        'width': int(d['image_width']), 'height': int(d['image_height']),
        'distortion_model': d.get('distortion_model', 'plumb_bob'),
        'd': [float(x) for x in d['distortion_coefficients']['data']],
        'k': [float(x) for x in d['camera_matrix']['data']],
        'r': [float(x) for x in d['rectification_matrix']['data']],
        'p': [float(x) for x in d['projection_matrix']['data']],
    }


def adapt_camera_info(ci, width, height):
    """Fit camera_info to the stream size. Same aspect ratio: scale. Otherwise assume a
    centred crop at the same pixel scale (e.g. 1280x800 sensor -> 1280x720 mode).
    Returns (ci, note); note is '' when nothing changed."""
    W, H = ci['width'], ci['height']
    if (W, H) == (width, height):
        return ci, ''
    k, p = list(ci['k']), list(ci['p'])
    if abs(W * height - H * width) <= max(W, H):
        s = width / float(W)
        for i in (0, 1, 4):
            k[i] *= s
        for i in (0, 1, 3, 5, 7):
            p[i] *= s
        for i in (2, 5):            # principal point: pixel centres scale about -0.5
            k[i] = (k[i] + 0.5) * s - 0.5
        for i in (2, 6):
            p[i] = (p[i] + 0.5) * s - 0.5
        note = f'scaled {W}x{H} -> {width}x{height}'
    else:
        dx, dy = (W - width) / 2.0, (H - height) / 2.0
        k[2] -= dx
        k[5] -= dy
        p[2] -= dx
        p[6] -= dy
        note = f'assumed centred crop {W}x{H} -> {width}x{height}'
    return dict(ci, width=width, height=height, k=k, p=p), note


def resolve_camera_info(candidates, width, height):
    """First existing yaml among candidates, adapted to width x height.
    Returns (ci, path, note) or (None, None, '')."""
    for path in candidates:
        if path and os.path.isfile(os.path.expanduser(path.replace('file://', '', 1))):
            ci, note = adapt_camera_info(load_camera_info(path), width, height)
            return ci, path, note
    return None, None, ''


# ---------------------------------------------------------------- capture + CLI

def open_camera(device, width, height, fps=30):
    from .pipelines import uvc_mjpeg_pipeline
    cap = cv2.VideoCapture(uvc_mjpeg_pipeline(device, width, height, fps, jetson=False),
                           cv2.CAP_GSTREAMER)
    if not cap.isOpened():
        cap = cv2.VideoCapture(device, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_FPS, fps)
    return cap


def is_new_view(corners, accepted, image_size, min_move=0.06):
    """True if the board moved (centroid or size) enough from every accepted view."""
    w, h = image_size
    c = corners.reshape(-1, 2)
    cen, size = c.mean(0) / (w, h), np.ptp(c, 0) / (w, h)
    for a in accepted:
        a = a.reshape(-1, 2)
        if (np.abs(cen - a.mean(0) / (w, h)).max() < min_move
                and np.abs(size - np.ptp(a, 0) / (w, h)).max() < min_move):
            return False
    return True


def capture(device, width, height, n_views, save_dir, pattern, show=True):
    cap = open_camera(device, width, height)
    if not cap.isOpened():
        raise SystemExit(f'cannot open {device} (stop eye_camera first: it holds the device)')
    os.makedirs(save_dir, exist_ok=True)
    for old in glob.glob(os.path.join(save_dir, 'view_*.png')):
        os.remove(old)   # never mix views from an earlier run (lens may have moved)
    accepted, last = [], 0.0
    print(f'Move the board slowly: centre, all four corners, edges, near/far, tilted '
          f'about 30-45 deg. Auto-captures {n_views} views. q = stop early.')
    while len(accepted) < n_views:
        ok, frame = cap.read()
        if not ok:
            continue
        gray = frame if frame.ndim == 2 else cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        c = find_corners(gray, pattern, fast=True)
        if c is not None and time.time() - last > 0.7 and is_new_view(c, accepted, (width, height)):
            accepted.append(c)
            last = time.time()
            cv2.imwrite(os.path.join(save_dir, f'view_{len(accepted):03d}.png'), gray)
            print(f'  view {len(accepted)}/{n_views}  coverage {coverage(accepted, (width, height)):.0%}')
        if show:
            try:
                vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
                for a in accepted:
                    for p in a.reshape(-1, 2)[::4]:
                        cv2.circle(vis, (int(p[0]), int(p[1])), 2, (0, 255, 0), -1)
                if c is not None:
                    cv2.drawChessboardCorners(vis, pattern, c.astype(np.float32), True)
                cv2.imshow('calibrate_eye', vis)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            except cv2.error:
                show = False     # headless OpenCV: no window
    cap.release()
    if show:
        cv2.destroyAllWindows()
    return sorted(glob.glob(os.path.join(save_dir, 'view_*.png')))


def main(argv=None):
    ap = argparse.ArgumentParser(description='Fisheye (equidistant) calibration of one eye.')
    ap.add_argument('--side', choices=['left', 'right'], required=True)
    ap.add_argument('--device', help='default /dev/<side>_eye_cam')
    ap.add_argument('--images', help="glob of saved images, e.g. 'shots/left/*.png' (no capture)")
    ap.add_argument('--save-dir', help='where captured views go (default ~/.ros/camera_info/<side>_eye_views)')
    ap.add_argument('--out', help='output yaml (default ~/.ros/camera_info/<side>_eye.yaml)')
    ap.add_argument('--width', type=int, default=1280)
    ap.add_argument('--height', type=int, default=720, help='must match eye_camera height')
    ap.add_argument('--views', type=int, default=30)
    ap.add_argument('--cols', type=int, default=PATTERN[0], help='inner corners per row')
    ap.add_argument('--rows', type=int, default=PATTERN[1], help='inner corners per column')
    ap.add_argument('--square', type=float, default=SQUARE, help='square size in m')
    ap.add_argument('--max-rms', type=float, default=MAX_RMS)
    ap.add_argument('--min-views', type=int, default=MIN_VIEWS)
    ap.add_argument('--min-coverage', type=float, default=MIN_COVERAGE)
    ap.add_argument('--no-gui', action='store_true')
    ap.add_argument('--force', action='store_true', help='write even if rejected')
    a = ap.parse_args(argv)
    name = f'{a.side}_eye'
    pattern = (a.cols, a.rows)
    out = a.out or default_output(name)
    save_dir = a.save_dir or os.path.join(calib_dir(), f'{name}_views')

    files = (sorted(glob.glob(os.path.expanduser(a.images))) if a.images else
             capture(a.device or f'/dev/{name}_cam', a.width, a.height, a.views, save_dir,
                     pattern, show=not a.no_gui))
    pts, size, names = [], None, []
    for fn in files:
        img = cv2.imread(fn, cv2.IMREAD_GRAYSCALE)
        if img is None:
            continue
        if size is None:
            size = (img.shape[1], img.shape[0])
        elif size != (img.shape[1], img.shape[0]):
            raise SystemExit(f'{fn}: size {img.shape[1]}x{img.shape[0]} differs from {size}')
        c = find_corners(img, pattern)
        if c is not None:
            pts.append(c)
            names.append(fn)
    print(f'{len(pts)} of {len(files)} images have a {pattern[0]}x{pattern[1]} board')
    if len(pts) < 3:
        print('REJECTED: not enough board views')
        return 1
    try:
        res = calibrate_fisheye(pts, size, pattern, a.square)
    except ValueError as e:
        print(f'REJECTED: {e}')
        return 1
    K, D = res['K'], res['D']
    print(f"fx {K[0, 0]:.2f}  fy {K[1, 1]:.2f}  cx {K[0, 2]:.2f}  cy {K[1, 2]:.2f}  "
          f"(nominal f {nominal_f(size[0]):.0f})")
    print('D (k1..k4) ' + ' '.join(f'{x:+.5f}' for x in D))
    print(f"RMS {res['rms']:.3f} px over {len(res['used'])} views, coverage {res['coverage']:.0%}, "
          f"max tilt {res['max_tilt_deg']:.0f} deg")
    for i in res['dropped']:
        print(f'  dropped ill-conditioned view {names[i]}')
    worst = sorted(zip(res['view_rms'], res['used']), reverse=True)[:3]
    print('worst views: ' + ', '.join(f'{os.path.basename(names[i])} {e:.2f}px' for e, i in worst))
    bad = assess(res, a.min_views, a.max_rms, a.min_coverage)
    for b in bad:
        print(f'REJECTED: {b}')
    if bad and not a.force:
        print('Nothing written. Fix the above and run again (saved views can be reused with --images).')
        return 1
    write_camera_info(out, res, name, 'FORCED despite: ' + '; '.join(bad) if bad else '')
    # Visual check: straight edges in the scene must look straight in this image.
    img = cv2.imread(names[res['used'][0]], cv2.IMREAD_GRAYSCALE)
    Knew = cv2.fisheye.estimateNewCameraMatrixForUndistortRectify(K, D, size, np.eye(3), balance=0.0)
    und = cv2.fisheye.undistortImage(img, K, D, Knew=Knew)
    check = os.path.splitext(out)[0] + '_undistorted.png'
    cv2.imwrite(check, und)
    print(f'wrote {out}\nwrote {check} (board lines must be straight)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
