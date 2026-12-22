"""Person-follow mode: keep looking at one chosen person among several.

Appearance embedding (colour histogram here; OSNet re-ID backends in reid.py, matched
through `dist_fn`) + constant-velocity prediction that coasts through
occlusions. The motion gate stops a look-alike far from the predicted position
from stealing the track.
"""
import numpy as np


def color_histogram(crop_bgr, bins=8):
    """Normalised joint BGR histogram (bins^3 values). Pure numpy."""
    q = (np.asarray(crop_bgr, np.int32).reshape(-1, 3) * bins) // 256
    idx = q[:, 0] * bins * bins + q[:, 1] * bins + q[:, 2]
    h = np.bincount(idx, minlength=bins ** 3).astype(float)
    return h / max(h.sum(), 1.0)


def bhattacharyya(h1, h2):
    bc = np.sum(np.sqrt(np.clip(h1, 0, None) * np.clip(h2, 0, None)))
    return float(np.sqrt(max(0.0, 1.0 - bc)))


class PersonFollower:
    """Single-target follower in image coordinates (pixels).

    detections passed to update(): list of (center_xy, feature).
    """

    def __init__(self, app_dist_max=0.25, gate_px=50.0, gate_growth=2.0, motion_weight=1.0,
                 template_rate=0.05, max_coast=60, dist_fn=bhattacharyya):
        self.app_dist_max = app_dist_max
        self.gate_px = gate_px
        self.gate_growth = gate_growth
        self.motion_weight = motion_weight
        self.template_rate = template_rate
        self.max_coast = max_coast
        self.dist_fn = dist_fn
        self.pos = None
        self.vel = np.zeros(2)
        self.template = None
        self.missed = 0

    @property
    def active(self):
        return self.pos is not None and self.missed <= self.max_coast

    def select(self, center, feature):
        self.pos = np.asarray(center, float)
        self.vel = np.zeros(2)
        self.template = np.asarray(feature, float)
        self.missed = 0

    def update(self, detections, dt=1.0):
        """Returns (predicted or measured target position, matched index or None)."""
        if self.pos is None:
            return None, None
        pred = self.pos + self.vel * dt
        gate = self.gate_px + self.gate_growth * self.missed
        best, best_cost = None, np.inf
        for k, (c, f) in enumerate(detections):
            app = self.dist_fn(self.template, f)
            dist = np.linalg.norm(np.asarray(c, float) - pred)
            if app > self.app_dist_max or (self.motion_weight > 0 and dist > gate):
                continue
            cost = app + self.motion_weight * dist / gate
            if cost < best_cost:
                best, best_cost = k, cost
        if best is None:
            self.pos = pred  # coast through occlusion
            self.missed += 1
            return pred, None
        z = np.asarray(detections[best][0], float)
        if self.missed == 0:  # after a gap keep the coasting velocity
            self.vel = 0.5 * self.vel + 0.5 * (z - self.pos) / dt
        self.pos = z
        self.missed = 0
        f = np.asarray(detections[best][1], float)
        self.template = (1 - self.template_rate) * self.template + self.template_rate * f
        return z, best


def compensate_ego_motion(follower, K, eye_center, prev_angles, cur_angles, distance=2.0):
    """Move the tracked pixel position by the image shift caused by the eye's own rotation.

    Without this the prediction stays where the target was before the saccade, the gate
    misses, and the tracker coasts away from the target. The target is assumed to sit
    `distance` m along its previous bearing (the parallax error is small: 10 mm camera offset).
    """
    if follower.pos is None or np.allclose(prev_angles, cur_angles):
        return
    from . import kinematics as kin
    ray = kin.pixel_to_bearing(follower.pos[0], follower.pos[1], K, *prev_angles)
    pt = kin.camera_origin(eye_center, *prev_angles) + distance * ray
    uv = kin.point_to_pixel(pt, eye_center, K, *cur_angles)
    if uv is not None:
        follower.pos = np.asarray(uv, float)


# --- synthetic test scenario -------------------------------------------------
def crossing_scenario(rng, frames=140, occluder=(300.0, 380.0), feat_noise=0.15, dims=64):
    """Target walks left->right; one distractor walks the same line the other way
    (they cross inside an occluder); a look-alike walks a parallel line 120 px
    below; a fourth person crosses vertically. People inside the occluder's x
    range are not detected.

    Returns list over frames of list of (center, feature, true_id).
    """
    def colour(seed_vec):
        v = np.abs(seed_vec)
        return v / v.sum()

    base = {k: colour(rng.normal(size=dims)) for k in ('target', 'cross', 'vertical')}
    base['lookalike'] = colour(0.75 * base['target'] * dims + 0.25 * rng.normal(size=dims))
    people = {
        'target': (np.array([100.0, 240.0]), np.array([4.0, 0.0])),
        'cross': (np.array([600.0, 240.0]), np.array([-4.0, 0.0])),
        'lookalike': (np.array([560.0, 360.0]), np.array([-3.0, 0.0])),
        'vertical': (np.array([200.0, 40.0]), np.array([0.0, 4.0])),
    }
    out = []
    for t in range(frames):
        dets = []
        for pid, (p0, v) in people.items():
            c = p0 + v * t
            if occluder[0] <= c[0] <= occluder[1] or not (0 <= c[0] <= 640 and 0 <= c[1] <= 480):
                continue
            f = np.clip(base[pid] * (1 + rng.normal(0, feat_noise, dims)), 1e-6, None)
            dets.append((c + rng.normal(0, 2.0, 2), f / f.sum(), pid))
        rng.shuffle(dets)
        out.append(dets)
    return out


def run_scenario(follower, frames):
    """Returns (correct matches, wrong matches, frames with target visible)."""
    first = next(d for d in frames[0] if d[2] == 'target')
    follower.select(first[0], first[1])
    correct = wrong = visible = 0
    for dets in frames[1:]:
        _, k = follower.update([(c, f) for c, f, _ in dets])
        visible += any(d[2] == 'target' for d in dets)
        if k is not None:
            if dets[k][2] == 'target':
                correct += 1
            else:
                wrong += 1
    return correct, wrong, visible
