# Prosthetic Eyes

![Two camera eyeballs on servo gimbals, steered by Xiaohei](docs/figures/01-hero.png)

Two robotic eyeballs. Each has a camera in its pupil and its own 2-axis servo gimbal. Both run on an NVIDIA Jetson AGX Orin with ROS 2.
This is the hardware platform for **EGO: a robotic eye that remembers and predicts what it cannot see**. The brief is [docs/EGO_Project_Brief_v3.pdf](docs/EGO_Project_Brief_v3.pdf).

The research question, from the brief: when an eye cannot see the whole scene, how much does a small world model improve
(a) its memory of hidden objects and (b) its choice of where to look?

| Status | |
|---|---|
| CAD | done; 13/13 tests for each camera profile, no collisions at 9 extreme poses; measure 2 dimensions on real parts before printing |
| ROS 2 software | done; builds and passes 83 tests in ROS 2 Humble **and** Jazzy containers; simulator launch test passes; GitHub Actions CI on every push |
| Tests | `scripts/test_all.sh` all pass; GitHub Actions (CAD + Python, colcon Humble, colcon Jazzy) passing; two independent reviews, 11 defects fixed |
| Hardware | not built yet; parts list ≈ ₹17,000 (US$185) without printing |
| Research result so far | memory gain reproduces in simulation; the gaze gain does **not** (see [Results](#results)) |

**Final state:** everything that can be done without the parts is done and tested: CAD, the full ROS 2 stack (servo driver, cameras with fisheye calibration, YOLO and cup tracker, EGO memory and gaze, person follow with OSNet re-ID, simulator), CI and docs. The one step left is to [measure two dimensions on the real parts](#last-step-measure-the-real-parts-then-print), then print. Full summary: [docs/REPORT.md](docs/REPORT.md).

## How it works

<table>
<tr>
<td width="50%"><img src="docs/figures/02-fovea.png" alt="Xiaohei carries a narrow fovea cut from the wide camera image"></td>
<td width="50%"><img src="docs/figures/03-memory.png" alt="Xiaohei lights only 3 of 6 cups and keeps all 15 ball placements in mind"></td>
</tr>
<tr>
<td><b>Narrow view, on purpose.</b> The 120° camera sees everything, so the software cuts a narrow fovea (40° by default). The view width becomes a knob for the experiment.</td>
<td><b>Memory of hidden cups.</b> Two balls under six cups can sit in 15 ways. The eye keeps a probability for all 15 and updates it on every seen, half-seen or unseen swap.</td>
</tr>
<tr>
<td><img src="docs/figures/04-gaze.png" alt="Xiaohei holds a seesaw: bits learned against seconds to turn"></td>
<td><img src="docs/figures/05-follow.png" alt="Xiaohei holds a string to one person walking behind a wall in a crowd"></td>
</tr>
<tr>
<td><b>Where to look.</b> The gaze planner picks the view that gives the most information per second of eye travel, not the most information.</td>
<td><b>Person follow.</b> It locks onto one person and keeps following them behind occluders and past look-alikes. It matches on motion plus appearance.</td>
</tr>
</table>

| Piece | What it does | Code |
|---|---|---|
| Servo driver | 4 Feetech SCS0009 bus servos at 50 Hz, with a mock mode; `scs_tool` sets IDs | `ros2_ws/src/eyes_driver` |
| Cameras | OV9281 USB (default), Argus CSI (Plan B), or video file; `calibrate_eye` fisheye calibration | `ros2_ws/src/eyes_camera` |
| Perception | fisheye-to-pinhole fovea, YOLO (yolo11n) or blob detection of cups, balls and people, pixel to table projection, cup tracker | `ros2_ws/src/eyes_perception` |
| EGO | 15-state joint belief, world model A (constant velocity, IMM) and B (GRU), gaze planner, person follow with OSNet re-ID, simulator | `ros2_ws/src/eyes_ego` |
| Bringup | `sim.launch.py` (no hardware), `robot.launch.py`, URDF, udev rules | `ros2_ws/src/eyes_bringup`, `eyes_description` |

## Results

These come from simulation, not hardware. Six cups, two balls, 10 steps per game with a 50% chance of a swap at each step, 20,000 games per bar (95% CI ±0.7).

![Cup-game accuracy by gaze strategy, this repo against the brief's table](docs/figures/06-cupgame.png)

| Strategy | 3 in view, no prediction | 3 in view, 70% prediction | 2 in view, 70% prediction |
|---|---:|---:|---:|
| Scan side to side | 19.5 (brief 19.5) | 39.8 (52.1) | 24.7 (41.6) |
| Fixed gaze | 23.1 (23.8) | 43.0 (53.6) | 27.5 (42.0) |
| Follow probable cups | 27.2 (27.9) | 55.2 (61.6) | 36.7 (48.2) |
| Info gain, no prediction | 29.5 (28.6) | 55.0 (61.6) | 37.2 (48.0) |
| **Info gain + prediction (EGO)** | **29.5** (28.6) | **55.3** (63.2) | **37.0** (52.5) |

What the table shows:
- **The no-prediction column reproduces the brief.**
- **Memory gain: confirmed.** Prediction lifts accuracy from 29.5% to 55.3%.
- **Gaze gain: not confirmed.** With prediction, EGO ties with "follow probable cups". That meets the brief's own stop condition.
- **The brief's prediction columns come out 6–15 points lower here.** Check how the original script models "70% prediction" before quoting them.

![Swap-partner prediction accuracy: chance 20%, world model A 50.1%, GRU 86.0%](docs/figures/07-prediction.png)

| Other checks (synthetic) | Result |
|---|---|
| Swap-partner prediction from the first 30% of the motion | chance 20%, world model A 50.1%, GRU 86.0%; the brief assumes 70% |
| Person follow through a crossing, an occluder and a look-alike (5 seeds) | motion + appearance: 0 wrong matches; appearance alone: 14 |
| Two independent eyes on the 6-cup row | 99.5%: two eyes cover every cup, so use one eye for the research test |
| OSNet re-ID on grey crops (6 people, jittered views) | at the 0.35 cosine gate: 100% of same-person pairs kept, 91% of different people rejected; colour histogram on grey: no usable threshold |
| YOLO on grey vs colour (179 COCO images, yolo11n) | grey keeps 85-94% of cup boxes and 90-94% of person boxes |
| Fisheye calibration (synthetic boards, 0.15 px noise) | fx 552.3 vs 552 true, cx 646.0 vs 646, RMS 0.21 px; bad boards rejected |

## Hardware

| Part | Choice | Why |
|---|---|---|
| Eyeball | 46 mm, 64 mm apart; 11 printed pieces in all (8 part types) | fits the camera board; pan ±35°, tilt ±25° checked for collisions |
| Servos | 4x Feetech SCS0009 bus servo (+1 spare) | SG90 size with 10-bit position feedback, so the servo reads the gaze angle. MG996R is too big and has no feedback |
| Cameras | 2x Waveshare OV9281 1MP mono USB, global shutter | the AGX Orin has no Pi camera port; 25x25 mm board, thin cable through the gimbal. Pi Camera v2 is Plan B with its own CAD profile |
| Compute | Jetson AGX Orin (already owned), JetPack 6 + ROS 2 Humble | the code also builds and passes the tests on ROS 2 Jazzy (container; JetPack 7.2 itself not yet tried) |
| Servo link | Waveshare Bus Servo Adapter (A), 5 V 5 A supply with a fuse | one USB port drives all 4 servos |

| Cost (2026-12-22, India) | ₹ |
|---|---:|
| 2 cameras | 6,600 |
| 5 servos | 5,133 |
| Overhead ground-truth webcam | 2,195 |
| Adapter, supply, fuse, cables, fasteners | 3,075 |
| **Total (printing not included)** | **17,003 ≈ US$185** |

Full list with links: [docs/hardware/BOM.md](docs/hardware/BOM.md).

## Quick start

```bash
# Python environment (Mac or Linux)
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python build123d trimesh networkx shapely rtree scipy matplotlib numpy pytest opencv-python-headless pyyaml

# Every test: CAD (both camera profiles) + ROS pure-Python; --docker adds colcon build/test in ROS 2 Humble
scripts/test_all.sh
scripts/test_all.sh --docker

# Regenerate the printable files (cad/out/<camera>/*.stl, *.step)
cd cad && ../.venv/bin/python eyes.py
```

For ROS 2 on the Jetson, see [ros2_ws/README.md](ros2_ws/README.md) and [docs/hardware/JETSON_SETUP.md](docs/hardware/JETSON_SETUP.md).
To run the whole EGO loop without hardware: `ros2 launch eyes_bringup sim.launch.py`.

## What is here

| Path | What |
|---|---|
| [DESIGN.md](DESIGN.md) | Single source of truth: geometry, servo IDs, frames, topics, sign conventions |
| [cad/](cad/) | Parametric CAD (build123d), STEP + STL for printing, interference check, tests |
| [ros2_ws/](ros2_ws/) | ROS 2 workspace: servo driver, cameras, perception, EGO memory / world model / gaze planner, simulator |
| [docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md) | Step-by-step build, from ordering parts to the first experiment |
| [docs/hardware/](docs/hardware/) | BOM with prices, camera and servo decisions, wiring, Jetson setup, camera calibration, detector, reference projects |
| [docs/research/](docs/research/) | Research map: brief's 10 papers verified, 17 more, novelty check, ranked experiments; pretrained models |
| [docs/CONCEPT_REVIEW.md](docs/CONCEPT_REVIEW.md) | Review of the concept, logic and learning parts, with must-fix items |
| [docs/REPORT.md](docs/REPORT.md) | Report: what was done, verified, and still open |
| [docs/figures/](docs/figures/) | README figures; `make_figures.py` redraws them |

## Last step: measure the real parts, then print

Everything else is done and tested. These two items need the parts in hand:


| Measure on the real part | CAD parameter | Why it matters |
|---|---|---|
| Horn stack height | `HORN_STACK` | estimate; sets the eye-to-arm gap |
| OV9281 back-side parts and lens holder | `CAMERAS["ov9281_usb"]` | estimate; the cradle posts clear them by 0.2 mm |

Then run `scripts/test_all.sh` and send `cad/out/ov9281_usb/*.stl` to the print service.

## Credits

- Illustrations are drawn in the style of [Ian Xiaohei Illustrations](https://github.com/helloianneo/ian-xiaohei-illustrations) by Ian (MIT). The black character Xiaohei (小黑) is part of Ian's visual language. The figures here were redrawn with matplotlib for this project by `docs/figures/make_figures.py`.
- The mechanism is inspired by the Ikkalebob / Will Cogley "Simplified 3D Printed Animatronic Dual Eye Mechanism" (Instructables, 2019). The CAD is an original parametric design; no files were copied.
- The SCS0009 envelope follows the Feetech SCS0009 spec sheet drawing, cross-checked against `scs0009.stl` in [pollen-robotics/AmazingHand](https://github.com/pollen-robotics/AmazingHand) (Apache-2.0).
- Pretrained models usable before the hardware arrives: [docs/research/PRETRAINED_MODELS.md](docs/research/PRETRAINED_MODELS.md).
