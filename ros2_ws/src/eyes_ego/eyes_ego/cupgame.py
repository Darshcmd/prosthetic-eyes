"""Toy simulation of the hard cup game (brief, "First result").

Six identical cups in a row, two balls, 10 steps, 50% chance of one swap per
step (uniform over all cup pairs). The eye sees k adjacent cups. Balls start
at known cups. A game is correct only if both balls are located (MAP of the
belief equals the true ball set). All strategies share the same memory (exact
Bayesian belief over the C(n, 2) ball placements); only gaze choice differs.

Run:  python -m eyes_ego.cupgame --games 2000
"""
import argparse
import time
from itertools import combinations

import numpy as np

from . import gaze_planner as gp
from .belief import JointSpace, entropy  # noqa: F401  (JointSpace re-exported)

STRATEGIES = ['fixed', 'scan', 'follow', 'ig_no_pred', 'ig_pred', 'all_visible']
LABELS = {
    'fixed': 'Fixed gaze',
    'scan': 'Scan from side to side',
    'follow': 'Follow the probable cups',
    'ig_no_pred': 'Information gain without prediction',
    'ig_pred': 'Information gain with prediction (EGO)',
    'all_visible': 'All cups visible (upper limit)',
}
# Brief v3 table, columns: (3 in view, no pred), (3 in view, 70%), (2 in view, 70%)
BRIEF = {
    'fixed': (23.8, 53.6, 42.0), 'scan': (19.5, 52.1, 41.6), 'follow': (27.9, 61.6, 48.2),
    'ig_no_pred': (28.6, 61.6, 48.0), 'ig_pred': (28.6, 63.2, 52.5), 'all_visible': (100, 100, 100),
}
CONFIGS = [(3, None), (3, 0.7), (2, 0.7)]


def sample_step(rng, truth, view, n, p_swap, reliability=None, hint='oracle'):
    """One world step: maybe swap a uniformly random pair; return (new truth, observation).

    Observations follow gaze_planner.observation_model; shared by play() and sim_node.
    """
    V = set(view)
    U = [s for s in range(n) if s not in V]
    if rng.random() >= p_swap:
        return truth, ('none',)
    pairs = list(combinations(range(n), 2))
    i, j = pairs[rng.integers(len(pairs))]
    truth = sorted(j if c == i else i if c == j else c for c in truth)
    if i in V and j in V:
        return truth, ('full', i, j)
    if i not in V and j not in V:
        return truth, ('none',)
    vis, part = (i, j) if i in V else (j, i)
    h = None
    if reliability is not None and len(U) > 1:
        if rng.random() < reliability:
            h = part
        elif hint == 'noisy':
            h = int(rng.choice([u for u in U if u != part]))
    return truth, ('partial', vis, h)


def play(strategy, rng, space, k_view, reliability, n_balls=2, steps=10, p_swap=0.5,
         hint='oracle'):
    n = space.n
    views = [list(range(n))] if strategy == 'all_visible' else gp.windows(n, k_view)
    truth = sorted(rng.choice(n, n_balls, replace=False).tolist())
    b = space.delta(truth)
    for t in range(steps):
        if strategy in ('fixed', 'all_visible'):
            v = gp.choose_fixed(views)
        elif strategy == 'scan':
            v = gp.choose_scan(t, len(views))
        elif strategy == 'follow':
            v = gp.choose_follow(b @ space.occupancy, views, rng)
        else:
            plan_rel = reliability if strategy == 'ig_pred' else None
            v = gp.choose_info_gain(b, views, n, p_swap, space.apply_swap, entropy, plan_rel, rng,
                                   hint)
        view = views[v]
        truth, obs = sample_step(rng, truth, view, n, p_swap, reliability, hint)
        b = gp.update(b, obs, view, n, p_swap, space.apply_swap, reliability, hint)
    best = np.flatnonzero(b >= b.max() - 1e-12)
    guess = space.states[rng.choice(best)]
    return list(guess) == truth


def run_table(games=2000, seed=0, n=6, n_balls=2, steps=10, p_swap=0.5, hint='oracle'):
    space = JointSpace(n, n_balls)
    rows = {}
    for s in STRATEGIES:
        rows[s] = []
        for k_view, rel in CONFIGS:
            rng = np.random.default_rng(seed)
            wins = sum(play(s, rng, space, k_view, rel, n_balls, steps, p_swap, hint)
                       for _ in range(games))
            rows[s].append(100.0 * wins / games)
    return rows


def format_table(rows, games, hint='oracle'):
    half = 1.96 * np.sqrt(0.25 / games) * 100
    lines = [f'{games} games per cell, hint model={hint}, 95% CI at most +-{half:.1f} points',
             f'{"Gaze strategy":42s} | 3 view no pred | 3 view 70% | 2 view 70%   (brief)']
    for s in STRATEGIES:
        ours = ' | '.join(f'{x:6.1f}%' for x in rows[s])
        brief = ' / '.join(f'{x:.1f}' for x in BRIEF[s])
        lines.append(f'{LABELS[s]:42s} | {ours}   ({brief})')
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--games', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--hint', choices=['oracle', 'noisy'], default='oracle')
    a = ap.parse_args(argv)
    t0 = time.time()
    rows = run_table(a.games, a.seed, hint=a.hint)
    print(format_table(rows, a.games, a.hint))
    print(f'({time.time() - t0:.0f} s)')


if __name__ == '__main__':
    main()
