"""Draw the README figures.

Illustrations: hand-drawn style after Ian Xiaohei Illustrations
(https://github.com/helloianneo/ian-xiaohei-illustrations, MIT, by Ian): pure white,
thin wobbly black lines, a few red/orange/blue handwritten notes, and the black
figure Xiaohei doing the core action. Drawn here with matplotlib's sketch mode.
Charts: plain, from the numbers in docs/REPORT.md.

Run:  .venv/bin/python docs/figures/make_figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle, Wedge  # noqa: E402

OUT = Path(__file__).parent
INK, RED, ORANGE, BLUE = "#111111", "#d8342a", "#f07a1a", "#2d6fd6"
HAND = "Bradley Hand"
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- drawing kit
def canvas():
    plt.xkcd(scale=0.8, length=120, randomness=2)
    plt.rcParams.update({"font.family": HAND, "path.effects": [],
                         "figure.facecolor": "white", "axes.facecolor": "white"})
    fig = plt.figure(figsize=(16, 9), dpi=80)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def note(ax, x, y, s, color=INK, size=30, **kw):
    ax.text(x, y, s, color=color, fontsize=size, fontfamily=HAND, ha="center", va="center", **kw)


def arrow(ax, a, b, color=ORANGE, rad=0.25, lw=3):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->", color=color, lw=lw,
                                                    connectionstyle=f"arc3,rad={rad}"))


def line(ax, xs, ys, color=INK, lw=2.2, **kw):
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", **kw)


def xiaohei(ax, x, y, w=1.2, h=1.5, arms=(), legs=True, look=(0, 0), seed=0):
    """Black bean with white dot eyes and thin legs. (x, y) = bottom centre of body.
    arms: list of (hand_x, hand_y). look shifts the eyes a little."""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    k = 1 + 0.06 * np.sin(3 * t + r.uniform(0, 6)) + r.normal(0, 0.015, t.size)
    px = x + 0.5 * w * np.cos(t) * k * (1 - 0.12 * np.sin(t))
    py = y + h / 2 + 0.5 * h * np.sin(t) * k
    ax.add_patch(Polygon(np.c_[px, py], closed=True, fc=INK, ec=INK, lw=2, zorder=5))
    for dx in (-0.2 * w, 0.2 * w):
        ax.add_patch(Circle((x + dx + look[0], y + 0.68 * h + look[1]), 0.07 * w,
                            fc="white", ec="white", zorder=6))
    if legs:
        for dx in (-0.18 * w, 0.18 * w):
            line(ax, [x + dx, x + dx * 1.3], [y + 0.08, y - 0.55], lw=2.4)
            line(ax, [x + dx * 1.3, x + dx * 1.3 + 0.15 * np.sign(dx)], [y - 0.55, y - 0.55], lw=2.4)
    for hx, hy in arms:
        sx = x + (0.45 * w if hx > x else -0.45 * w)
        line(ax, [sx, (sx + hx) / 2, hx], [y + 0.5 * h, y + 0.5 * h + 0.15, hy], lw=2.2)


def eyeball(ax, x, y, r=1.3, gaze=(0, 0)):
    ax.add_patch(Circle((x, y), r, fc="white", ec=INK, lw=2.4, zorder=3))
    gx, gy = x + gaze[0] * r * 0.35, y + gaze[1] * r * 0.35
    ax.add_patch(Circle((gx, gy), 0.42 * r, fc="white", ec=INK, lw=2, zorder=4))
    ax.add_patch(Circle((gx, gy), 0.2 * r, fc=INK, ec=INK, zorder=4))
    ax.add_patch(Circle((gx + 0.06 * r, gy + 0.07 * r), 0.05 * r, fc=BLUE, ec=BLUE, zorder=5))


def cup(ax, x, y, w=1.0, h=1.1, color=INK, fill="white", z=3):
    ax.add_patch(Polygon([(x - w / 2, y), (x + w / 2, y), (x + 0.32 * w, y + h), (x - 0.32 * w, y + h)],
                         closed=True, fc=fill, ec=color, lw=2.4, zorder=z))


def person(ax, x, y, s=1.0, color=INK, lw=2.4, ls="-"):
    ax.add_patch(Circle((x, y + 1.75 * s), 0.28 * s, fc="white", ec=color, lw=lw, ls=ls, zorder=3))
    line(ax, [x, x], [y + 1.47 * s, y + 0.7 * s], color=color, lw=lw, ls=ls)
    line(ax, [x - 0.35 * s, x, x + 0.35 * s], [y, y + 0.7 * s, y], color=color, lw=lw, ls=ls)
    line(ax, [x - 0.4 * s, x, x + 0.4 * s], [y + 0.95 * s, y + 1.3 * s, y + 0.95 * s], color=color, lw=lw, ls=ls)


def save(fig, name):
    fig.savefig(OUT / name, dpi=80, facecolor="white")
    plt.close(fig)
    plt.rcdefaults()


# ---------------------------------------------------------------- 01 hero
def fig_hero():
    fig, ax = canvas()
    # base and gimbal stalks
    line(ax, [3.2, 12.8], [1.2, 1.2], lw=2.6)
    for x in (5.4, 10.6):
        line(ax, [x, x], [1.2, 3.4], lw=2.6)
        line(ax, [x - 1.5, x - 1.5, x + 1.5, x + 1.5], [5.0, 3.4, 3.4, 5.0], lw=2.4)
    eyeball(ax, 5.4, 5.0, gaze=(0.7, -0.35))
    eyeball(ax, 10.6, 5.0, gaze=(0.7, -0.35))
    # Xiaohei between the eyes, steering both with two strings
    xiaohei(ax, 8.0, 1.85, w=1.3, h=1.6, arms=[(6.45, 4.2), (9.55, 4.2)], look=(0.05, 0.03))
    line(ax, [6.45, 6.55], [4.2, 4.5], lw=1.6)
    line(ax, [9.55, 9.45], [4.2, 4.5], lw=1.6)
    arrow(ax, (4.0, 7.0), (6.8, 7.0), rad=-0.35)
    note(ax, 5.4, 7.9, "pan ±35°", ORANGE)
    arrow(ax, (12.4, 6.0), (12.4, 4.0), rad=-0.4)
    note(ax, 13.9, 5.0, "tilt ±25°", ORANGE)
    note(ax, 10.6, 7.6, "a camera in each pupil", BLUE, size=26)
    arrow(ax, (11.6, 7.25), (11.1, 5.4), color=BLUE, rad=0.2, lw=2)
    note(ax, 8.0, 0.45, "it keeps track of what it can't see", RED, size=30)
    save(fig, "01-hero.png")


# ---------------------------------------------------------------- 02 fovea
def fig_fovea():
    fig, ax = canvas()
    ax.add_patch(Rectangle((1.2, 1.6), 8.6, 5.6, fc="white", ec=INK, lw=2.4))
    for (cx, cy) in [(2.6, 2.6), (8.2, 6.2), (3.2, 6.0), (8.6, 2.4)]:
        cup(ax, cx, cy, w=0.7, h=0.75)
    cup(ax, 5.5, 3.9, w=0.8, h=0.9)
    ax.add_patch(Rectangle((4.5, 3.4), 2.0, 2.0, fc="none", ec=RED, lw=2.6, ls="--"))
    # Xiaohei walks off with the cut-out window like a picture frame
    ax.add_patch(Rectangle((11.4, 4.3), 2.0, 2.0, fc="white", ec=INK, lw=2.6, zorder=4))
    cup(ax, 12.4, 4.75, w=0.8, h=0.9, z=5)
    xiaohei(ax, 12.4, 2.0, w=1.2, h=1.5, arms=[(11.5, 4.4), (13.3, 4.4)], seed=2)
    arrow(ax, (6.8, 4.4), (11.0, 5.0), rad=-0.2)
    note(ax, 5.5, 7.75, "120° lens sees everything", INK, size=28)
    note(ax, 8.9, 4.0, "cut a narrow fovea", RED, size=28)
    note(ax, 12.4, 7.5, "the view width becomes", BLUE, size=26)
    note(ax, 12.4, 6.95, "an experiment knob", BLUE, size=26)
    save(fig, "02-fovea.png")


# ---------------------------------------------------------------- 03 cup memory
def fig_memory():
    fig, ax = canvas()
    xs = [3.0 + 1.9 * i for i in range(6)]
    # torch beam from Xiaohei covering the first three cups
    ax.add_patch(Polygon([(1.6, 5.6), (3.0 - 0.9, 2.1), (xs[2] + 0.9, 2.1)], closed=True,
                         fc="#fff3d6", ec="none", zorder=1))
    for i, x in enumerate(xs):
        cup(ax, x, 2.1)
        if i >= 3:
            note(ax, x, 3.85, "?", BLUE, size=40)
    line(ax, [1.6, 15.4], [2.1, 2.1], lw=2.4)
    xiaohei(ax, 1.3, 5.9, w=1.1, h=1.4, arms=[(1.75, 5.7), (0.6, 6.6)], seed=3, look=(0.06, -0.04))
    ax.add_patch(Rectangle((1.6, 5.45), 0.5, 0.35, angle=-25, fc=INK, ec=INK, zorder=6))
    # notebook of possibilities in the other hand
    ax.add_patch(Rectangle((0.15, 6.4), 0.8, 1.0, fc="white", ec=INK, lw=2, zorder=6))
    for k in range(3):
        line(ax, [0.3, 0.8], [7.15 - 0.22 * k, 7.15 - 0.22 * k], lw=1.4, zorder=7)
    arrow(ax, (xs[3], 1.4), (xs[5], 1.4), rad=0.35)
    arrow(ax, (xs[5], 1.0), (xs[3], 1.0), rad=0.35)
    note(ax, 5.0, 6.9, "only 3 cups in view", RED)
    note(ax, 11.8, 6.4, "2 balls hide in 15 possible ways", BLUE, size=27)
    note(ax, 11.8, 5.7, "it keeps all 15 in mind", BLUE, size=27)
    note(ax, 13.9, 0.45, "swaps happen out of sight", ORANGE, size=26)
    save(fig, "03-memory.png")


# ---------------------------------------------------------------- 04 gaze per second
def fig_gaze():
    fig, ax = canvas()
    # seesaw: Xiaohei is the pivot, holding the plank level
    line(ax, [3.0, 13.0], [4.3, 5.1], lw=3)
    xiaohei(ax, 8.0, 2.35, w=1.4, h=1.7, arms=[(7.2, 4.6), (8.8, 4.75)], seed=4)
    line(ax, [6.0, 10.0], [1.75, 1.75], lw=2.4)
    # left: many bits learned (stack of little eyes), right: seconds of turning (clock)
    for k in range(4):
        ax.add_patch(Ellipse((3.8 + 0.25 * (k % 2), 4.75 + 0.45 * k), 0.8, 0.42, fc="white", ec=INK, lw=2))
        ax.add_patch(Circle((3.8 + 0.25 * (k % 2), 4.75 + 0.45 * k), 0.1, fc=INK))
    ax.add_patch(Circle((12.2, 5.75), 0.6, fc="white", ec=INK, lw=2.4))
    line(ax, [12.2, 12.2, 12.55], [6.1, 5.75, 5.6], lw=2)
    note(ax, 4.0, 7.2, "bits learned", INK)
    note(ax, 12.2, 7.0, "seconds to turn", INK)
    note(ax, 8.0, 8.1, "look where you learn the most per second", RED, size=31)
    note(ax, 8.0, 0.75, "a far cup has to be worth the trip", BLUE, size=26)
    save(fig, "04-gaze.png")


# ---------------------------------------------------------------- 05 person follow
def fig_follow():
    fig, ax = canvas()
    for x, s in [(5.6, 1.0), (7.0, 0.95), (13.6, 1.0), (14.8, 0.9)]:
        person(ax, x, 1.4, s)
    person(ax, 11.9, 1.4, 1.0, color=INK)            # look-alike
    note(ax, 11.9, 4.2, "look-alike: no", RED, size=26)
    ax.add_patch(Rectangle((8.4, 1.2), 2.2, 3.6, fc="white", ec=INK, lw=2.6, zorder=2))
    person(ax, 9.5, 1.4, 1.0, color=BLUE, lw=2, ls="--")  # the target, hidden behind the box
    # Xiaohei holds a red string to the target, through the box
    xiaohei(ax, 2.0, 1.5, w=1.2, h=1.5, arms=[(2.9, 2.6)], seed=5, look=(0.06, 0))
    xs = np.linspace(2.9, 9.4, 30)
    ax.plot(xs, 2.6 + 0.35 * np.sin((xs - 2.9) / 6.5 * np.pi), color=RED, lw=2.4)
    arrow(ax, (9.0, 5.4), (10.6, 5.4), color=BLUE, rad=0.0, lw=2)
    note(ax, 9.6, 6.1, "hidden, still followed", BLUE, size=28)
    note(ax, 3.6, 4.6, "the one", RED)
    note(ax, 8.0, 7.6, "motion + appearance, not appearance alone", INK, size=28)
    save(fig, "05-follow.png")


# ---------------------------------------------------------------- charts (plain)
def chart_setup(w, h):
    plt.rcdefaults()
    plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 13, "axes.edgecolor": "#999999",
                         "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#191919"})
    return plt.subplots(figsize=(w, h), dpi=110)


def chart_cupgame():
    """20,000 games per cell (seed 1), 95% CI ±0.7 points; brief values from EGO brief v3."""
    strategies = ["Scan side to side", "Fixed gaze", "Follow probable cups",
                  "Info gain, no prediction", "Info gain + prediction (EGO)"]
    ours = {"3 in view, no prediction": [19.5, 23.1, 27.2, 29.5, 29.5],
            "3 in view, 70% prediction": [39.8, 43.0, 55.2, 55.0, 55.3],
            "2 in view, 70% prediction": [24.7, 27.5, 36.7, 37.2, 37.0]}
    brief = {"3 in view, no prediction": [19.5, 23.8, 27.9, 28.6, 28.6],
             "3 in view, 70% prediction": [52.1, 53.6, 61.6, 61.6, 63.2],
             "2 in view, 70% prediction": [41.6, 42.0, 48.2, 48.0, 52.5]}
    plt.rcdefaults()
    plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 12})
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), dpi=110, sharey=True)
    y = np.arange(len(strategies))
    for ax, (cond, vals) in zip(axes, ours.items()):
        ax.barh(y, vals, height=0.56, color="#257de0", zorder=2)
        ax.scatter(brief[cond], y, marker="D", s=46, color="#191919", zorder=3,
                   edgecolor="white", linewidth=1.5)
        for yi, v in zip(y, vals):
            ax.text(v - 3.0, yi - 0.02, f"{v:.1f}", va="center", ha="right", fontsize=11, color="white")
        ax.set_title(cond, fontsize=13, color="#191919", loc="left")
        ax.set_xlim(0, 70)
        ax.xaxis.grid(True, color="#e6e6e6", zorder=0)
        ax.set_xlabel("games won (%)", color="#666666")
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(left=False)
    axes[0].set_yticks(y, strategies, color="#191919")
    handles = [plt.Rectangle((0, 0), 1, 1, color="#257de0"),
               plt.Line2D([], [], marker="D", ls="", color="#191919", markersize=7)]
    fig.legend(handles, ["this repo (20,000 games per bar, ±0.7)", "brief's table"],
               loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.6, -0.01))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(OUT / "06-cupgame.png", facecolor="white")
    plt.close(fig)


def chart_prediction():
    labels = ["Chance (1 of 5 partners)", "World model A\n(constant velocity)", "World model B (GRU)"]
    vals = [20.0, 50.1, 86.0]
    plt.rcdefaults()
    plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 12})
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=110)
    y = np.arange(3)
    ax.barh(y, vals, height=0.56, color="#257de0", zorder=2)
    for yi, v in zip(y, vals):
        ax.text(v + 1.5, yi, f"{v:.1f}%", va="center", fontsize=12, color="#191919")
    ax.axvline(70, color="#666666", lw=1.2, ls="--", zorder=1)
    ax.text(70.8, 2.42, "brief assumes 70%", fontsize=10.5, color="#666666")
    ax.set_yticks(y, labels, color="#191919")
    ax.set_xlim(0, 100)
    ax.set_xlabel("swap partner predicted correctly, from the first 30% of the motion (synthetic)",
                  color="#666666", fontsize=10.5)
    ax.xaxis.grid(True, color="#e6e6e6", zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(left=False)
    fig.tight_layout()
    fig.savefig(OUT / "07-prediction.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig_hero()
    fig_fovea()
    fig_memory()
    fig_gaze()
    fig_follow()
    chart_cupgame()
    chart_prediction()
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))
