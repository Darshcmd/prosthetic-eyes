import numpy as np

from eyes_ego.kinematics import EYE_CENTERS, point_to_pixel
from eyes_perception.color_blob import detect_color_blobs
from eyes_perception.projection import nearest_slot, point_on_plane

K = [[1061.0, 0, 640.0], [0, 1061.0, 360.0], [0, 0, 1]]


def test_color_blobs():
    img = np.zeros((720, 1280, 3), np.uint8)
    img[300:400, 200:280] = (255, 0, 0)    # blue cup (BGR)
    img[500:540, 900:940] = (0, 0, 255)    # red ball
    dets = {d[0]: d for d in detect_color_blobs(img)}
    assert set(dets) == {'cup', 'ball'}
    assert abs(dets['cup'][2] - 239.5) < 1 and abs(dets['ball'][3] - 519.5) < 1


def test_table_point_roundtrip():
    joints = {'left_eye_pan': 0.1, 'left_eye_tilt': 0.3, 'right_eye_pan': 0, 'right_eye_tilt': 0}
    p = np.array([0.35, 0.05, 0.0])
    uv = point_to_pixel(p, EYE_CENTERS['left'], K, 0.1, 0.3)
    q = point_on_plane('left', *uv, K, joints, 0.0)
    assert np.allclose(p, q, atol=1e-9)
    slots = [[0.35, -0.05, 0], [0.35, 0.05, 0]]
    assert nearest_slot(q, slots) == 1


def test_gray_blobs():
    from eyes_perception.color_blob import detect_gray_blobs
    img = np.full((720, 1280), 128, np.uint8)
    img[300:400, 200:280] = 20     # dark cup
    img[500:540, 900:940] = 240    # bright ball
    assert sorted(d[0] for d in detect_gray_blobs(img)) == ['ball', 'cup']


def test_fovea_crop_and_intrinsics():
    from eyes_perception.fovea import crop, crop_intrinsics, fovea_roi
    from eyes_ego.kinematics import pixel_to_bearing
    K = [369.5, 0, 640, 0, 369.5, 360, 0, 0, 1]
    P = [369.5, 0, 640, 0, 0, 369.5, 360, 0, 0, 0, 1, 0]
    x0, y0, w, h = fovea_roi(1280, 720, K, 40)
    assert w == round(2 * 369.5 * np.tan(np.radians(20))) and abs(w / h - 16 / 9) < 0.02
    assert crop(np.zeros((720, 1280)), (x0, y0, w, h)).shape == (h, w)
    K2, P2 = crop_intrinsics(K, P, x0, y0)
    # the same scene point gives the same bearing in full and cropped image
    Kf, Kc = np.reshape(K, (3, 3)), np.reshape(K2, (3, 3))
    assert np.allclose(pixel_to_bearing(700, 400, Kf, 0.1, 0.2),
                       pixel_to_bearing(700 - x0, 400 - y0, Kc, 0.1, 0.2))
    assert fovea_roi(1280, 720, K, 179)[2] == 1280  # clamps to the image
