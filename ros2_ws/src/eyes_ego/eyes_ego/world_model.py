"""World model A: constant velocity + no interpenetration + containment.

Brief, Method 2: "a moving object continues on a smooth path, objects do not
pass through each other, and a covered object moves with its container."
Also holds the swap-trajectory generator used to measure prediction
reliability (instead of assuming 70%) and to train world model B.
"""
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Obj:
    id: str
    pos: np.ndarray
    vel: np.ndarray = field(default_factory=lambda: np.zeros(2))
    radius: float = 0.04
    container: str = None  # id of the object covering this one


def step(objs, dt):
    """Advance a dict id -> Obj by dt. Returns a new dict (inputs untouched)."""
    new = {k: Obj(o.id, o.pos.copy(), o.vel.copy(), o.radius, o.container) for k, o in objs.items()}
    free = [o for o in new.values() if o.container is None]
    for o in free:
        o.pos = o.pos + o.vel * dt
    # no interpenetration: overlapping free objects stop at their old positions
    for a_i in range(len(free)):
        for b_i in range(a_i + 1, len(free)):
            a, b = free[a_i], free[b_i]
            if np.linalg.norm(a.pos - b.pos) < a.radius + b.radius:
                pa, pb = objs[a.id].pos, objs[b.id].pos
                if np.linalg.norm(pa - pb) >= a.radius + b.radius:  # was apart, now overlaps
                    a.pos, b.pos = pa.copy(), pb.copy()
                    a.vel, b.vel = np.zeros(2), np.zeros(2)
    # containment: covered objects ride with their container
    for o in new.values():
        if o.container is not None and o.container in new:
            o.pos = new[o.container].pos.copy()
            o.vel = new[o.container].vel.copy()
    return new


def estimate_velocity(track, dt, window=3):
    track = np.asarray(track, float)
    k = min(window, len(track) - 1)
    if k < 1:
        return np.zeros(track.shape[1])
    return (track[-1] - track[-1 - k]) / (k * dt)


def predict_destination(track, slots, start_slot, dt, remaining_time, sigma=0.03):
    """Model A partner prediction for a container that started to move.

    Extrapolates the last velocity over `remaining_time` and scores slots by
    distance of the extrapolated end point. Returns probabilities over slots
    (start slot excluded).
    """
    slots = np.asarray(slots, float)
    end = np.asarray(track, float)[-1] + estimate_velocity(track, dt) * remaining_time
    d2 = ((slots - end) ** 2).sum(axis=1)
    logits = -d2 / (2 * sigma ** 2)
    logits[start_slot] = -np.inf
    p = np.exp(logits - logits.max())
    return p / p.sum()


# --- swap trajectories -------------------------------------------------------
def min_jerk(s):
    return 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5


def simulate_swap(rng, n=6, spacing=0.1, i=None, j=None, frames=None, noise=0.003):
    """Two cups at slots i, j exchange along opposite half-ellipses.

    Returns (track_i, track_j, i, j) with tracks of shape (frames, 2) in metres
    (x along the row, y towards/away from the eye).
    """
    if i is None:
        i, j = rng.choice(n, 2, replace=False)
    frames = frames or int(rng.integers(20, 41))
    h = rng.uniform(0.03, 0.08) * rng.choice([-1, 1])
    s = min_jerk(np.linspace(0, 1, frames))
    xi, xj = i * spacing, j * spacing
    ti = np.stack([xi + (xj - xi) * s, h * np.sin(np.pi * s)], 1)
    tj = np.stack([xj + (xi - xj) * s, -h * np.sin(np.pi * s)], 1)
    ti += rng.normal(0, noise, ti.shape)
    tj += rng.normal(0, noise, tj.shape)
    return ti, tj, int(i), int(j)


def model_a_accuracy(rng, trials=2000, frac=0.3, n=6, spacing=0.1, dt=1 / 30, nominal_frames=30):
    """Fraction of swaps where model A's top prediction is the true partner,
    seeing only the first `frac` of the moving cup's trajectory."""
    slots = np.stack([np.arange(n) * spacing, np.zeros(n)], 1)
    hits = 0
    for _ in range(trials):
        ti, _, i, j = simulate_swap(rng, n, spacing)
        f = max(2, int(frac * len(ti)))
        p = predict_destination(ti[:f], slots, i, dt, (nominal_frames - f) * dt)
        hits += int(np.argmax(p) == j)
    return hits / trials


# --- IMM-style baseline --------------------------------------------------------
class IMMTracker:
    """Two-model interacting multiple model filter for a 2D point.

    Model 0: constant velocity. Model 1: constant position (stopped / hidden and
    still). A Markov switch matrix mixes the models each step. This is the
    classic tracking baseline that world models A/B should be compared against.
    """

    def __init__(self, pos, dt=1.0, q_cv=1.0, q_cp=0.5, r=4.0, p_stay=0.95):
        self.dt = dt
        F_cv = np.eye(4)
        F_cv[0, 2] = F_cv[1, 3] = dt
        F_cp = np.diag([1.0, 1.0, 0.0, 0.0])
        self.F = [F_cv, F_cp]
        self.Q = [q_cv * np.diag([dt ** 3 / 3] * 2 + [dt] * 2), q_cp * np.diag([dt, dt, 1e-3, 1e-3])]
        self.H = np.hstack([np.eye(2), np.zeros((2, 2))])
        self.R = r * np.eye(2)
        self.T = np.array([[p_stay, 1 - p_stay], [1 - p_stay, p_stay]])
        x0 = np.array([pos[0], pos[1], 0.0, 0.0])
        self.x = [x0.copy(), x0.copy()]
        self.P = [np.diag([r, r, 100.0, 100.0]) for _ in range(2)]
        self.mu = np.array([0.5, 0.5])

    def _mix(self):
        c = self.T.T @ self.mu
        w = (self.T * self.mu[:, None]) / c[None, :]  # w[i, j] = P(was i | now j)
        xs, Ps = [], []
        for j in range(2):
            xj = sum(w[i, j] * self.x[i] for i in range(2))
            Pj = sum(w[i, j] * (self.P[i] + np.outer(self.x[i] - xj, self.x[i] - xj))
                     for i in range(2))
            xs.append(xj)
            Ps.append(Pj)
        return xs, Ps, c

    def predict(self):
        """Predict one step; returns the combined predicted position."""
        xs, Ps, c = self._mix()
        self.x = [self.F[j] @ xs[j] for j in range(2)]
        self.P = [self.F[j] @ Ps[j] @ self.F[j].T + self.Q[j] for j in range(2)]
        self.mu = c
        return self.position()

    def update(self, z):
        z = np.asarray(z, float)
        lik = np.zeros(2)
        for j in range(2):
            S = self.H @ self.P[j] @ self.H.T + self.R
            y = z - self.H @ self.x[j]
            K = self.P[j] @ self.H.T @ np.linalg.inv(S)
            self.x[j] = self.x[j] + K @ y
            self.P[j] = (np.eye(4) - K @ self.H) @ self.P[j]
            lik[j] = np.exp(-0.5 * y @ np.linalg.solve(S, y)) / np.sqrt(np.linalg.det(2 * np.pi * S))
        mu = self.mu * lik + 1e-300
        self.mu = mu / mu.sum()

    def position(self):
        return sum(self.mu[j] * self.x[j][:2] for j in range(2))
