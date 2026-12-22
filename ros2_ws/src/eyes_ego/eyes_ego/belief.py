"""Memory: per-object categorical belief over discrete positions (slots).

Brief, Method 1: "EGO keeps a probability for each possible position of each
object. When a container covers an object, the object is linked to the
container and moves with it. Movement that EGO sees moves the probability.
Movement that EGO does not see spreads it."
Brief, Method 4: frames taken during fast eye motion get a low weight.
"""
from itertools import combinations

import numpy as np


def entropy(p, axis=-1):
    p = np.asarray(p, float)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.where(p > 0, -p * np.log2(p), 0.0)
    return t.sum(axis=axis)


def blur_weight(gaze_speed, threshold=1.0, w_min=0.1):
    """Observation weight from eye angular speed (rad/s).

    Below threshold the frame is trusted (1.0); above it the weight falls as
    threshold/speed, never below w_min. Threshold must be tuned on hardware.
    """
    if gaze_speed <= threshold:
        return 1.0
    return max(w_min, threshold / gaze_speed)


class SlotBelief:
    """P[k, s] = probability that object k is at slot s.

    Containers (e.g. cups) occupy slots; covered objects (balls) have no direct
    observation and move only when container motion is applied to their slot.
    `links` records which named container currently covers an object, when the
    containers are distinguishable.
    """

    def __init__(self, objects, n_slots, init=None):
        self.objects = list(objects)
        self.n = n_slots
        self.P = np.full((len(self.objects), n_slots), 1.0 / n_slots)
        self.links = {}  # object -> container id
        if init:
            for obj, slot in init.items():
                self.set_known(obj, slot)

    def idx(self, obj):
        return self.objects.index(obj)

    def set_known(self, obj, slot):
        k = self.idx(obj)
        self.P[k] = 0.0
        self.P[k, slot] = 1.0

    def link(self, obj, container):
        self.links[obj] = container

    def unlink(self, obj):
        self.links.pop(obj, None)

    def container_seen_at(self, container, slot):
        """A distinguishable container was observed at `slot`: linked objects go there."""
        for obj, c in self.links.items():
            if c == container:
                self.set_known(obj, slot)

    # --- motion -------------------------------------------------------------
    def apply_swap(self, i, j):
        """Seen motion: containers at slots i and j exchanged; contents follow."""
        self.P[:, [i, j]] = self.P[:, [j, i]]

    def apply_permutation(self, perm):
        """Seen motion: content of slot s moves to slot perm[s]."""
        newP = np.zeros_like(self.P)
        newP[:, perm] = self.P
        self.P = newP

    def apply_partial_swap(self, i, candidates, weights=None):
        """Container at i left the view; partner is one of `candidates`.

        weights: probability of each candidate being the partner (e.g. from a
        world-model prediction); uniform if None.
        """
        candidates = list(candidates)
        w = np.ones(len(candidates)) if weights is None else np.asarray(weights, float)
        w = w / w.sum()
        out = np.zeros_like(self.P)
        for wj, j in zip(w, candidates):
            Q = self.P.copy()
            Q[:, [i, j]] = Q[:, [j, i]]
            out += wj * Q
        self.P = out

    def diffuse_unseen(self, unseen, pair_rate):
        """Unseen motion spreads probability among unseen slots.

        pair_rate: probability that a specific unseen pair swapped in this step
        given nothing was seen. Exact for single-swap-per-step dynamics on the
        per-object marginal.
        """
        u = np.flatnonzero(np.asarray(unseen, bool))
        m = len(u)
        if m < 2 or pair_rate <= 0:
            return
        Pu = self.P[:, u]
        tot = Pu.sum(axis=1, keepdims=True)
        self.P[:, u] = (1 - (m - 1) * pair_rate) * Pu + pair_rate * (tot - Pu)

    # --- observation ----------------------------------------------------------
    def observe(self, obj, visible, found=None, p_detect=0.9, p_false=0.01, weight=1.0):
        """Direct observation of a (not covered) object.

        visible: bool mask of slots in view. found: slot where detected, or None.
        Likelihood is tempered by `weight` (blurred frames count less).
        """
        k = self.idx(obj)
        visible = np.asarray(visible, bool)
        if found is None:
            L = np.where(visible, 1 - p_detect, 1.0)
        else:
            L = np.full(self.n, p_false)
            L[found] = p_detect
        post = self.P[k] * L ** weight
        s = post.sum()
        self.P[k] = post / s if s > 0 else np.full(self.n, 1.0 / self.n)

    def entropy(self):
        return float(entropy(self.P).sum())

    def map(self):
        return {o: int(np.argmax(self.P[k])) for k, o in enumerate(self.objects)}


class JointSpace:
    """Exact joint belief over unordered placements of identical hidden balls.

    Per-object marginals (SlotBelief) lose the constraint that two balls cannot be
    under the same cup and their correlation after partial swaps; the cup game
    memory therefore keeps a vector over all C(n, k) placements.
    """

    def __init__(self, n, n_balls):
        self.n = n
        self.states = list(combinations(range(n), n_balls))
        index = {s: k for k, s in enumerate(self.states)}
        self.swap_idx = {}
        for i, j in combinations(range(n), 2):
            src = np.empty(len(self.states), int)
            for k, s in enumerate(self.states):
                t = tuple(sorted(j if c == i else i if c == j else c for c in s))
                src[index[t]] = k
            self.swap_idx[(i, j)] = src
        self.index = index
        # slot_of[k, s] = 1 if state k has a ball under cup s
        self.occupancy = np.array([[1.0 if c in s else 0.0 for c in range(n)] for s in self.states])

    def apply_swap(self, b, i, j):
        if i > j:
            i, j = j, i
        return b[self.swap_idx[(i, j)]]

    def marginals(self, b):
        """P(some ball under cup s) for each slot."""
        return b @ self.occupancy

    def delta(self, state):
        b = np.zeros(len(self.states))
        b[self.index[tuple(sorted(state))]] = 1.0
        return b
