import numpy as np

from eyes_ego.world_config import World
from eyes_ego.world_model import min_jerk
from eyes_perception.cup_tracker import CupTracker

S = World().slots()[:, :2]   # slot 0 at y = +0.30 ... slot 5 at y = -0.30, x = 0.60
DT = 1 / 30


def still(tr, t, pts, n=30, **kw):
    for _ in range(n):
        tr.update(t, pts, **kw)
        t += DT
    return t


def test_static_cups_and_balls():
    tr = CupTracker(S)
    still(tr, 0.0, list(S), 5, balls=[S[1], S[4]])
    ev = tr.step()
    assert sorted(t.start for t in tr.tracks) == list(range(6))
    assert [e for e in ev if e['cls'] == 'cup'] == []
    assert sorted(e['slot'] for e in ev if e['cls'] == 'ball') == [1, 4]
    assert tr.step() == []  # ball sightings do not carry over to the next step


def test_seen_swap():
    tr = CupTracker(S)
    t = still(tr, 0.0, list(S), 5)
    tr.step()
    i, j = 1, 3
    for s in min_jerk(np.linspace(0, 1, 31)):
        bulge = np.array([0.05 * np.sin(np.pi * s), 0.0])
        pts = list(S)
        pts[i] = S[i] + (S[j] - S[i]) * s + bulge
        pts[j] = S[j] + (S[i] - S[j]) * s - bulge
        tr.update(t, pts)
        t += DT
    still(tr, t, list(S))
    ev = tr.step()
    assert sorted((e['prev'], e['slot']) for e in ev) == [(1, 3), (3, 1)]
    assert all(e['fraction'] == 1.0 for e in ev)
    assert len(tr.tracks) == 6


def test_swap_leaving_view_is_partial():
    """Cup 2 heads for slot 4 and leaves the view (y < 0); its partner is never seen moving."""
    tr = CupTracker(S, step_period=1.5, swap_duration=1.0)
    in_view = lambda p: p[1] > 0.0  # noqa: E731  slots 0-2
    t = still(tr, 0.0, [S[0], S[1], S[2]], 5, in_frame=in_view)
    tr.step()
    for k in range(31):
        p = S[2] + (S[4] - S[2]) * k / 30
        tr.update(t, [S[0], S[1]] + ([p] if p[1] > 0 else []), in_frame=in_view)
        t += DT
    ev = tr.step()
    assert len(ev) == 1
    e = ev[0]
    assert (e['prev'], e['slot'], e['partner']) == (2, -1, 4)
    assert 0.1 < e['fraction'] < 0.4      # it was seen for about a quarter of the path
    assert np.allclose(S[2] + e['vel'] * 1.5, S[4])  # memory_node's extrapolation hits slot 4


def test_saccade_frames_down_weighted():
    moved = {}
    for w in (1.0, 0.2):
        tr = CupTracker(S)
        t = still(tr, 0.0, [S[0]], 5)
        tr.update(t, [S[0] + [0.0, 0.03]], weight=w)  # rolling-shutter smear
        moved[w] = np.linalg.norm(tr.tracks[0].pos - S[0])
    assert moved[0.2] < 0.3 * moved[1.0]
    tr = CupTracker(S)
    tr.update(0.0, [S[0]], balls=[S[0]], weight=0.5)  # saccade: no new tracks or balls
    tr.update(DT, [S[0]], balls=[S[0]], weight=0.5)
    assert tr.tracks == [] and tr.step() == []
