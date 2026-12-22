

def test_partial_update_rejects_bad_hints():
    """Regression (review t1): h == i or h in view crashed or left mass < 1."""
    from eyes_ego import gaze_planner as gp
    from eyes_ego.belief import JointSpace
    sp = JointSpace(6, 2)
    b = sp.delta([0, 3])
    view = [0, 1, 2]
    for obs, hint in [(('partial', 1, 1), 'oracle'), (('partial', 1, 2), 'noisy'),
                      (('partial', 4, None), 'oracle'), (('partial', 4, 4), 'noisy')]:
        post = gp.update(b, obs, view, 6, 0.5, sp.apply_swap, 0.7, hint)
        assert abs(post.sum() - 1.0) < 1e-9
