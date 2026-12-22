"""Gaze planner: expected information gain over candidate views, plus baselines.

Swap-world observation model (cup game, brief "First result"):
  each step, with probability p_swap, one uniformly random pair of slots swaps.
  - both slots in view    -> the swap is seen exactly.
  - one slot in view      -> the eye sees a container leave; the partner is out of
                             view. With a world model, a prediction of the partner
                             is available. Two readings of "70% reliability":
                             hint='oracle': with prob. `reliability` the partner is
                               known exactly, otherwise nothing is known;
                             hint='noisy': a guess is always given and it is right
                               with prob. `reliability`, else a uniform wrong cup.
  - neither slot in view  -> nothing is seen (indistinguishable from no swap).

The belief representation is generic: `apply_swap(b, i, j)` returns a new
belief with slots i, j exchanged and `entropy_fn(b)` returns its entropy. This
lets the same code run on the exact joint belief (cup-game simulator) and on
per-object marginals (SlotBelief in the ROS memory node).
"""
from itertools import combinations

import numpy as np


def observation_model(view, n, p_swap, reliability=None, hint='oracle'):
    """List of (probability, observation) for one step. Independent of the belief."""
    V = set(view)
    U = [s for s in range(n) if s not in V]
    pairs = list(combinations(range(n), 2))
    pp = p_swap / len(pairs)
    obs = []
    p_nothing = 1 - p_swap + pp * sum(1 for i, j in pairs if i not in V and j not in V)
    obs.append((p_nothing, ('none',)))
    for i, j in pairs:
        if i in V and j in V:
            obs.append((pp, ('full', i, j)))
    for i in sorted(V):
        if not U:
            continue
        p_event = pp * len(U)
        if reliability is None or len(U) == 1:
            obs.append((p_event, ('partial', i, None)))
        elif hint == 'oracle':
            obs.append((p_event * (1 - reliability), ('partial', i, None)))
            for h in U:
                obs.append((p_event * reliability / len(U), ('partial', i, h)))
        else:
            for h in U:  # the hint is marginally uniform over U
                obs.append((p_event / len(U), ('partial', i, h)))
    return obs


def update(b, observation, view, n, p_swap, apply_swap, reliability=None, hint='oracle'):
    """Posterior belief after one step's observation."""
    V = set(view)
    U = [s for s in range(n) if s not in V]
    kind = observation[0]
    if kind == 'full':
        return apply_swap(b, observation[1], observation[2])
    if kind == 'partial':
        i, h = observation[1], observation[2]
        U = [j for j in U if j != i]  # partner is an unseen slot other than i (gaze may have moved)
        if not U:
            return b
        if h not in U:  # extrapolation landed in view, on i, or nowhere: no usable hint
            h = None
        if h is None or reliability is None or len(U) == 1:
            w = {j: 1.0 / len(U) for j in U}
        elif hint == 'oracle':
            return apply_swap(b, i, h)
        else:
            w = {j: (reliability if j == h else (1 - reliability) / (len(U) - 1)) for j in U}
        return sum(w[j] * apply_swap(b, i, j) for j in U)
    # nothing seen: mixture of "no swap" and every swap between unseen slots
    pairs = [(i, j) for i, j in combinations(range(n), 2) if i not in V and j not in V]
    pp = p_swap / (n * (n - 1) / 2)
    post = (1 - p_swap) * b
    for i, j in pairs:
        post = post + pp * apply_swap(b, i, j)
    return post / (1 - p_swap + pp * len(pairs))


def expected_entropy(b, view, n, p_swap, apply_swap, entropy_fn, reliability=None,
                     hint='oracle'):
    return sum(p * entropy_fn(update(b, o, view, n, p_swap, apply_swap, reliability, hint))
               for p, o in observation_model(view, n, p_swap, reliability, hint))


def choose_info_gain(b, views, n, p_swap, apply_swap, entropy_fn, reliability=None, rng=None,
                     hint='oracle'):
    """Index of the view with maximum expected entropy reduction (ties random)."""
    h = np.array([expected_entropy(b, v, n, p_swap, apply_swap, entropy_fn, reliability, hint)
                  for v in views])
    best = np.flatnonzero(h <= h.min() + 1e-12)
    return int(best[0] if rng is None else rng.choice(best))


# --- baselines ----------------------------------------------------------------
def choose_fixed(views):
    """Central view (left of center when the count is even)."""
    return (len(views) - 1) // 2


def choose_scan(step, n_views):
    """Sweep side to side: 0, 1, ..., n-1, n-2, ..., 1, 0, 1, ..."""
    if n_views == 1:
        return 0
    period = 2 * (n_views - 1)
    k = step % period
    return k if k < n_views else period - k


def choose_follow(slot_mass, views, rng=None):
    """View that contains the most probability mass of the hidden objects."""
    m = np.array([sum(slot_mass[s] for s in v) for v in views])
    best = np.flatnonzero(m >= m.max() - 1e-12)
    return int(best[0] if rng is None else rng.choice(best))


def windows(n, k):
    """Contiguous views of k slots on a row of n slots."""
    return [list(range(s, s + k)) for s in range(n - k + 1)]


def choose_info_gain_rate(b, views, n, p_swap, apply_swap, entropy_fn, move_time, dwell=0.2,
                          reliability=None, rng=None, hint='oracle'):
    """Information gain per unit time: (E[H(b') | no view] - E[H(b') | view v]) / (move_time[v] + dwell).

    The gain is measured against looking at nothing, because in a moving scene the
    entropy can grow whatever the eye does; this keeps the gain non-negative.

    move_time: seconds to saccade from the current gaze to each view (e.g. angle /
    servo speed). Prefers nearby views when gains are similar, and pays for long
    saccades only when they buy more information. Ties broken at random.
    """
    h0 = expected_entropy(b, [], n, p_swap, apply_swap, entropy_fn, reliability, hint)
    rate = np.array([(h0 - expected_entropy(b, v, n, p_swap, apply_swap, entropy_fn, reliability,
                                            hint)) / (move_time[k] + dwell)
                     for k, v in enumerate(views)])
    best = np.flatnonzero(rate >= rate.max() - 1e-12)
    return int(best[0] if rng is None else rng.choice(best))
