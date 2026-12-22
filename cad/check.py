"""Interference check: every pair of parts at the extreme poses. Prints overlaps > 0.05 mm^3.

Run: ../.venv/bin/python check.py
"""
import itertools
import sys

import eyes

P, T = eyes.PAN_RANGE, eyes.TILT_RANGE
POSES = [
    (0, 0, 0, 0),
    (P, T, P, T), (-P, -T, -P, -T),          # conjugate gaze, both corners
    (P, -T, P, -T), (-P, T, -P, T),
    (-P, 0, P, 0),                           # diverge (right eye looks right, left eye looks left)
    (P, 0, -P, 0),                           # converge
    (P, T, -P, -T), (-P, -T, P, T),
]

# Pairs that touch by design (shared faces), checked for overlap only, never "should be apart".
results = []
for pose in POSES:
    a = eyes.assembly(*pose)
    names = list(a)
    bbs = {n: a[n].bounding_box() for n in names}
    for n1, n2 in itertools.combinations(names, 2):
        if n1.replace("_servo", "") == n2.replace("_horn", ""):
            continue  # servo spline inside its own horn: mates by design (both are dummies)
        b1, b2 = bbs[n1], bbs[n2]
        if (b1.max.X < b2.min.X or b2.max.X < b1.min.X or b1.max.Y < b2.min.Y or b2.max.Y < b1.min.Y
                or b1.max.Z < b2.min.Z or b2.max.Z < b1.min.Z):
            continue
        v = (a[n1] & a[n2]).volume
        if v > 0.05:
            results.append((pose, n1, n2, v))
            print(f"pose {pose}: {n1} x {n2} overlap {v:.2f} mm^3")
print(f"checked {len(POSES)} poses, {len(results)} overlaps")
sys.exit(1 if results else 0)
