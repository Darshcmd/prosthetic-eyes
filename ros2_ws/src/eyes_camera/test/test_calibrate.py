"""Synthetic fisheye calibration: known equidistant camera -> board views -> calibrate."""
import os

import cv2
import numpy as np
import pytest
import yaml

from eyes_camera import calibrate as cal

CFG = os.path.join(os.path.dirname(__file__), '..', 'config')
SIZE = (1280, 800)
K_TRUE = np.array([[552.0, 0, 646.0], [0, 551.0, 393.0], [0, 0, 1]])
D_TRUE = np.array([-0.035, 0.012, -0.006, 0.0015])


def random_poses(n, rng, size=SIZE, K=K_TRUE, D=D_TRUE, pattern=cal.PATTERN, square=cal.SQUARE):
    """Board poses whose corners all land inside the image, spread over the field."""
    obj = cal.board_points(pattern, square)
    centre = obj.reshape(-1, 3).mean(0)
    w, h = size
    poses = []
    while len(poses) < n:
        z = rng.uniform(0.18, 0.45)
        ang = rng.uniform(-1.0, 1.0, 2) * np.radians(60)        # direction of the board centre
        dirn = np.array([np.tan(ang[0]), np.tan(ang[1]) * h / w, 1.0])
        tilt = rng.uniform(-1, 1, 3) * np.radians([45, 45, 30])
        R, _ = cv2.Rodrigues(tilt)
        t = dirn / dirn[2] * z - R @ centre
        cam = (R @ obj.reshape(-1, 3).T).T + t
        if cam[:, 2].min() < 0.05:
            continue
        rv, _ = cv2.Rodrigues(R)
        img, _ = cv2.fisheye.projectPoints(obj, rv, t.reshape(1, 3), K, D)
        p = img.reshape(-1, 2)
        if (p[:, 0] > 5).all() and (p[:, 0] < w - 6).all() and (p[:, 1] > 5).all() and (p[:, 1] < h - 6).all():
            poses.append((rv, t, img.reshape(-1, 1, 2)))
    return poses


def theta_d(theta, D):
    t2 = theta ** 2
    return theta * (1 + D[0] * t2 + D[1] * t2 ** 2 + D[2] * t2 ** 3 + D[3] * t2 ** 4)


def test_recovers_known_fisheye_from_points():
    rng = np.random.default_rng(0)
    pts = [p + rng.normal(0, 0.15, p.shape) for _, _, p in random_poses(30, rng)]
    res = cal.calibrate_fisheye(pts, SIZE)
    K, D = res['K'], res['D']
    print('\nK true', K_TRUE[[0, 1, 0, 1], [0, 1, 2, 2]], 'recovered', K[[0, 1, 0, 1], [0, 1, 2, 2]].round(2))
    print('D true', D_TRUE, 'recovered', D.round(4), 'rms', round(res['rms'], 3))
    assert np.allclose(K[[0, 1], [0, 1]], K_TRUE[[0, 1], [0, 1]], rtol=0.005)
    assert np.allclose(K[:2, 2], K_TRUE[:2, 2], atol=1.5)
    assert np.allclose(D, D_TRUE, atol=0.01)
    # the radial mapping (what matters downstream) agrees to < 0.5 px out to 75 deg
    th = np.radians(np.linspace(0, 75, 50))
    assert np.abs(K[0, 0] * theta_d(th, D) - K_TRUE[0, 0] * theta_d(th, D_TRUE)).max() < 0.5
    assert res['rms'] < 0.25 and cal.assess(res) == []


def test_rejects_too_few_views():
    rng = np.random.default_rng(1)
    pts = [p + rng.normal(0, 0.15, p.shape) for _, _, p in random_poses(6, rng)]
    res = cal.calibrate_fisheye(pts, SIZE)
    assert any('usable views' in b for b in cal.assess(res))


def test_rejects_degenerate_views():
    # 20 near-identical fronto-parallel views at the image centre: no coverage, no tilt
    obj = cal.board_points()
    rng = np.random.default_rng(2)
    t = np.array([-0.1, -0.0625, 0.3])
    pts = []
    for _ in range(20):
        rv = rng.normal(0, 0.005, (3, 1))
        p, _ = cv2.fisheye.projectPoints(obj, rv, (t + rng.normal(0, 0.002, 3)).reshape(1, 3), K_TRUE, D_TRUE)
        pts.append(p.reshape(-1, 1, 2) + rng.normal(0, 0.15, (len(obj), 1, 2)))
    try:
        bad = cal.assess(cal.calibrate_fisheye(pts, SIZE))
    except ValueError:
        return  # ill-conditioned: rejected outright
    assert any('cover' in b for b in bad) and any('tilt' in b for b in bad)


def test_rejects_high_rms():
    rng = np.random.default_rng(3)
    pts = [p + rng.normal(0, 2.0, p.shape) for _, _, p in random_poses(25, rng)]
    bad = cal.assess(cal.calibrate_fisheye(pts, SIZE))
    assert any('RMS' in b for b in bad)


def render_view(rv, t, size, K, D, square, pattern, px_per_m=4000):
    """Render the checkerboard seen through the fisheye camera (inverse warp, anti-aliased)."""
    cols, rows = pattern
    m = 1  # one-square white margin is part of the board image (quiet zone)
    bw, bh = (cols + 1 + 2 * m), (rows + 1 + 2 * m)
    s = square * px_per_m
    board = np.full((int(bh * s), int(bw * s)), 255, np.uint8)
    for j in range(rows + 1):
        for i in range(cols + 1):
            if (i + j) % 2 == 0:
                board[int((j + m) * s):int((j + m + 1) * s), int((i + m) * s):int((i + m + 1) * s)] = 0
    board = cv2.GaussianBlur(board, (0, 0), 2)
    w, h = size
    uv = np.stack(np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64)), -1)
    xy = cv2.fisheye.undistortPoints(uv.reshape(-1, 1, 2), K, D).reshape(-1, 2)
    rays = np.column_stack([xy, np.ones(len(xy))])
    R, _ = cv2.Rodrigues(rv)
    n, t = R[:, 2], np.asarray(t).reshape(3)
    lam = (n @ t) / (rays @ n)
    X = (rays * lam[:, None] - t) @ R           # board coords (metres; corner 0 at origin)
    # board image: inner corner (0,0) sits at (m+1) squares from the board image's corner
    mx = ((X[:, 0] / square + m + 1) * s).astype(np.float32).reshape(h, w)
    my = ((X[:, 1] / square + m + 1) * s).astype(np.float32).reshape(h, w)
    mx[(lam <= 0).reshape(h, w)] = -1
    img = cv2.remap(board, mx, my, cv2.INTER_AREA, borderValue=200)
    return img


def test_rendered_images_detected_and_calibrated(tmp_path):
    """End-to-end on images at 640x400 (half resolution, to stay fast)."""
    size = (640, 400)
    K = K_TRUE.copy()
    K[:2] /= 2
    K[2, 2] = 1
    rng = np.random.default_rng(4)
    poses = random_poses(30, rng, size, K, D_TRUE)
    found, files = 0, []
    for k, (rv, t, truth) in enumerate(poses):
        img = render_view(rv, t, size, K, D_TRUE, cal.SQUARE, cal.PATTERN)
        c = cal.find_corners(img)
        if c is None:
            continue
        found += 1
        e = min(np.abs(c - truth), np.abs(c[::-1] - truth), key=lambda a: a.max())  # order may flip
        assert e.mean() < 0.25 and np.percentile(e, 95) < 0.6   # detector matches true projection
        fn = tmp_path / f'view_{k:03d}.png'
        cv2.imwrite(str(fn), img)
        files.append(fn)
    print(f'\nboard found in {found} of {len(poses)} rendered views')
    assert found >= cal.MIN_VIEWS
    out = tmp_path / 'left_eye.yaml'
    rc = cal.main(['--side', 'left', '--images', str(tmp_path / 'view_*.png'), '--out', str(out)])
    assert rc == 0 and out.exists()
    ci = cal.load_camera_info(str(out))
    assert ci['distortion_model'] == 'equidistant' and len(ci['d']) == 4
    assert (ci['width'], ci['height']) == size
    assert abs(ci['k'][0] - K[0, 0]) / K[0, 0] < 0.01 and abs(ci['k'][2] - K[0, 2]) < 2
    print('\nrendered: fx true', K[0, 0], 'recovered', round(ci['k'][0], 2),
          'D', np.round(ci['d'], 4))


def test_camera_info_yaml_roundtrip_and_ros_format(tmp_path):
    res = {'K': K_TRUE, 'D': D_TRUE, 'image_size': SIZE, 'rms': 0.2, 'used': list(range(20)),
           'coverage': 0.9, 'max_tilt_deg': 40}
    p = tmp_path / 'x.yaml'
    cal.write_camera_info(str(p), res, 'left_eye')
    d = yaml.safe_load(p.read_text())
    assert d['distortion_model'] == 'equidistant' and d['distortion_coefficients']['cols'] == 4
    assert d['camera_matrix']['rows'] == 3 and len(d['projection_matrix']['data']) == 12
    ci = cal.load_camera_info('file://' + str(p))
    assert np.allclose(ci['k'], K_TRUE.reshape(-1)) and np.allclose(ci['d'], D_TRUE)


def test_nominal_and_adapt():
    nom = cal.load_camera_info(os.path.join(CFG, 'ov9281_nominal.yaml'))
    assert nom['distortion_model'] == 'equidistant' and nom['k'][0] == pytest.approx(550.0)
    assert (nom['width'], nom['height']) == (1280, 800)
    crop, note = cal.adapt_camera_info(nom, 1280, 720)      # 720p mode: centred crop
    assert 'crop' in note and crop['k'][5] == pytest.approx(nom['k'][5] - 40)
    half, note = cal.adapt_camera_info(nom, 640, 400)       # binned: scale
    assert 'scaled' in note and half['k'][0] == pytest.approx(275.0)
    assert half['k'][2] == pytest.approx((nom['k'][2] + 0.5) * 0.5 - 0.5)   # pixel-centre convention
    for side in ('left', 'right'):
        ci = cal.load_camera_info(os.path.join(CFG, f'{side}_eye.yaml'))
        assert ci['distortion_model'] == 'equidistant' and ci['height'] == 720


def test_resolve_prefers_calibration(tmp_path):
    nominal = os.path.join(CFG, 'ov9281_nominal.yaml')
    ci, path, _ = cal.resolve_camera_info([str(tmp_path / 'missing.yaml'), nominal], 1280, 800)
    assert path == nominal
    res = {'K': K_TRUE, 'D': D_TRUE, 'image_size': SIZE, 'rms': 0.2, 'used': list(range(20)),
           'coverage': 0.9, 'max_tilt_deg': 40}
    calib = tmp_path / 'left_eye.yaml'
    cal.write_camera_info(str(calib), res, 'left_eye')
    ci, path, _ = cal.resolve_camera_info([str(calib), nominal], 1280, 800)
    assert path == str(calib) and ci['k'][0] == 552.0
    assert cal.resolve_camera_info([str(tmp_path / 'none.yaml')], 1280, 800)[0] is None
