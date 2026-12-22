import numpy as np

from eyes_ego.person_follow import PersonFollower


def test_ego_motion_compensation_keeps_lock_on_static_person():
    """Regression: without compensation the eye ran away to the pan limit (review t2)."""
    import math
    from eyes_ego import kinematics as kin
    from eyes_ego.person_follow import compensate_ego_motion
    fx = 640 / math.tan(math.radians(60))
    K = [[fx, 0, 135.0], [0, fx, 76.0], [0, 0, 1]]
    c = kin.EYE_CENTERS['left']
    tgt = np.array([2.0 * math.cos(math.radians(10)), 2.0 * math.sin(math.radians(10)), 0.06])
    f = np.ones(8) / 8
    P, pan, prev = PersonFollower(), 0.0, None
    for _ in range(8):
        uv = kin.point_to_pixel(tgt, c, K, pan, 0.0)
        if P.pos is None:
            P.select(uv, f)
        if prev is not None:
            compensate_ego_motion(P, K, c, prev, (pan, 0.0), 2.0)
        prev = (pan, 0.0)
        pos, m = P.update([(uv, f)])
        assert m == 0
        pt = kin.camera_origin(c, pan, 0.0) + 2.0 * kin.pixel_to_bearing(pos[0], pos[1], K, pan, 0.0)
        pan = kin.vergence(pt)['left_eye_pan']
    assert abs(math.degrees(pan) - 10) < 2.0
