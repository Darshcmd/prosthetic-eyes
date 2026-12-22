import math

import numpy as np
import pytest

from eyes_ego import cupgame, gaze_planner as gp, kinematics as kin, world_model as wm
from eyes_ego.belief import SlotBelief, blur_weight, entropy
from eyes_ego.person_follow import PersonFollower, crossing_scenario, run_scenario


# --- belief ------------------------------------------------------------------
def test_seen_swap_moves_probability():
    b = SlotBelief(['ball'], 4, init={'ball': 1})
    b.apply_swap(1, 3)
    assert b.map()['ball'] == 3 and b.P[0, 3] == 1.0


def test_unseen_motion_spreads_but_conserves_mass():
    b = SlotBelief(['ball'], 6, init={'ball': 4})
    unseen = [False, False, False, True, True, True]
    b.diffuse_unseen(unseen, pair_rate=0.5 / 15)
    assert math.isclose(b.P.sum(), 1.0)
    assert b.P[0, 4] < 1.0 and b.P[0, 3] > 0 and b.P[0, 0] == 0.0
    assert b.entropy() > 0


def test_partial_swap_uses_prediction_weights():
    b = SlotBelief(['ball'], 6, init={'ball': 2})
    b.apply_partial_swap(2, [3, 4, 5], weights=[0.7, 0.15, 0.15])
    assert np.allclose(b.P[0, 3:], [0.7, 0.15, 0.15]) and b.P[0, 2] == 0


def test_container_link():
    b = SlotBelief(['ball'], 6)
    b.link('ball', 'red_cup')
    b.container_seen_at('red_cup', 5)
    assert b.P[0, 5] == 1.0


def test_blurred_frame_has_less_effect():
    sharp = SlotBelief(['ball'], 4)
    blurred = SlotBelief(['ball'], 4)
    vis = [True, True, False, False]
    sharp.observe('ball', vis, None, weight=blur_weight(0.2))
    blurred.observe('ball', vis, None, weight=blur_weight(8.0))
    # a missed detection pushes mass out of view; much less so when blurred
    assert sharp.P[0, :2].sum() < 0.2
    assert blurred.P[0, :2].sum() > 0.4


# --- planner -------------------------------------------------------------------
def test_observation_model_sums_to_one():
    for rel in (None, 0.7):
        for hint in ('oracle', 'noisy'):
            probs = [p for p, _ in gp.observation_model([1, 2, 3], 6, 0.5, rel, hint)]
            assert math.isclose(sum(probs), 1.0)


def test_info_gain_looks_at_the_uncertain_side():
    space = cupgame.JointSpace(6, 2)
    b = space.delta([4, 5])  # both balls known, on the right
    views = gp.windows(6, 3)
    v = gp.choose_info_gain(b, views, 6, 0.5, space.apply_swap, entropy, 0.7)
    assert 4 in views[v] or 5 in views[v]


def test_scan_bounces():
    assert [gp.choose_scan(t, 4) for t in range(8)] == [0, 1, 2, 3, 2, 1, 0, 1]


def test_cupgame_all_visible_is_perfect_and_ordering_holds():
    rows = cupgame.run_table(games=150, seed=3)
    assert rows['all_visible'] == [100.0, 100.0, 100.0]
    # prediction improves memory with the same gaze rule (brief's main claim)
    assert rows['ig_no_pred'][1] > rows['ig_no_pred'][0] + 10


# --- world model A ---------------------------------------------------------------
def test_containment_and_no_interpenetration():
    objs = {
        'cup': wm.Obj('cup', np.array([0.0, 0.0]), np.array([1.0, 0.0])),
        'ball': wm.Obj('ball', np.array([0.0, 0.0]), container='cup'),
        'wall': wm.Obj('wall', np.array([0.2, 0.0])),
    }
    s1 = wm.step(objs, 0.05)
    assert np.allclose(s1['ball'].pos, s1['cup'].pos)
    s = s1
    for _ in range(10):
        s = wm.step(s, 0.05)
    assert np.linalg.norm(s['cup'].pos - s['wall'].pos) >= 0.08 - 1e-9


def test_model_a_beats_chance():
    acc = wm.model_a_accuracy(np.random.default_rng(0), trials=400, frac=0.4)
    assert acc > 0.4  # chance is 1/5


# --- kinematics --------------------------------------------------------------------
def test_sign_conventions():
    assert gp is not None
    d = kin.gaze_dir(0.3, 0.0)
    assert d[1] > 0  # + pan looks left
    d = kin.gaze_dir(0.0, 0.2)
    assert d[2] < 0  # + tilt looks down


def test_vergence_converges():
    j = kin.vergence([0.5, 0.0, 0.06])
    assert j['left_eye_pan'] < 0 < j['right_eye_pan']
    assert math.isclose(j['left_eye_pan'], -j['right_eye_pan'])


def test_pixel_bearing_roundtrip():
    K = [[1000, 0, 640], [0, 1000, 360], [0, 0, 1]]
    c = kin.EYE_CENTERS['left']
    p = np.array([0.6, 0.1, -0.05])
    uv = kin.point_to_pixel(p, c, K, 0.1, 0.15)
    ray = kin.pixel_to_bearing(*uv, K, 0.1, 0.15)
    o = kin.camera_origin(c, 0.1, 0.15)
    assert np.allclose(ray, (p - o) / np.linalg.norm(p - o), atol=1e-9)


def test_triangulate():
    p = np.array([0.7, 0.05, 0.1])
    cl, cr = kin.EYE_CENTERS['left'], kin.EYE_CENTERS['right']
    est = kin.triangulate(cl, p - cl, cr, p - cr)
    assert np.allclose(est, p)


# --- person follow -----------------------------------------------------------------
@pytest.mark.parametrize('seed', range(5))
def test_person_follow_through_crossing_and_occlusion(seed):
    frames = crossing_scenario(np.random.default_rng(seed))
    correct, wrong, visible = run_scenario(PersonFollower(), frames)
    assert wrong == 0
    assert correct >= 0.95 * visible  # re-acquired after the occluder


def test_appearance_only_baseline_gets_confused():
    frames = crossing_scenario(np.random.default_rng(0))
    _, wrong, _ = run_scenario(PersonFollower(motion_weight=0), frames)
    assert wrong > 0


def test_gain_per_time_prefers_near_view_when_gain_equal():
    space = cupgame.JointSpace(6, 2)
    b = space.delta([2, 3])  # mirror-symmetric belief
    views = [[0, 1, 2], [3, 4, 5]]  # mirror images: equal gain
    v = gp.choose_info_gain_rate(b, views, 6, 0.5, space.apply_swap, entropy,
                                 move_time=[0.5, 0.05])
    assert v == 1


def test_imm_switches_to_stopped_model():
    imm = wm.IMMTracker([0.0, 0.0])
    rng = np.random.default_rng(0)
    for t in range(1, 30):  # moving at 5 px/step
        imm.predict()
        imm.update(np.array([5.0 * t, 0.0]) + rng.normal(0, 1, 2))
    assert imm.mu[0] > 0.8
    pred = imm.predict()
    assert abs(pred[0] - 150.0) < 6
    for _ in range(30):  # stops
        imm.update(np.array([150.0, 0.0]) + rng.normal(0, 1, 2))
        imm.predict()
    assert imm.mu[1] > 0.5


def test_world_views_are_narrow_and_cover_the_row():
    from eyes_ego.world_config import World, joints_for_views
    w = World()
    views = [v for _, v, _ in joints_for_views(w, 'linked')]
    assert all(1 <= len(v) <= 4 for v in views)
    assert set().union(*map(set, views)) == set(range(6))
    assert len(joints_for_views(w, 'independent')) == 36
