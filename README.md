# Prosthetic Eyes

Two robotic eyeballs. Each has a camera inside and its own 2-axis servo gimbal, and both run on an
NVIDIA Jetson AGX Orin with ROS 2 Humble. Hardware platform for **EGO: a robotic eye that remembers
and predicts what it cannot see** (brief: [docs/EGO_Project_Brief_v3.pdf](docs/EGO_Project_Brief_v3.pdf)).

Research question (from the brief): when an eye cannot see the whole scene, how much does a small
world model improve (a) its memory of hidden objects and (b) its choice of where to look?

## What is here

| Path | What |
|---|---|
| [DESIGN.md](DESIGN.md) | Single source of truth: geometry, servo IDs, frames, topics, sign conventions |
| [cad/](cad/) | Parametric CAD (build123d), STEP + STL for printing, interference check, tests |
| [ros2_ws/](ros2_ws/) | ROS 2 Humble workspace: servo driver, cameras, perception, EGO memory / world model / gaze planner, simulator |
| [docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md) | Step-by-step build, from ordering parts to the first experiment |
| [docs/hardware/](docs/hardware/) | BOM with prices, camera and servo decisions, wiring, Jetson setup, reference projects |
| [docs/research/](docs/research/) | Research map: brief's 10 papers verified, 17 more, novelty check, ranked experiments |
| [docs/CONCEPT_REVIEW.md](docs/CONCEPT_REVIEW.md) | Review of the concept, logic and learning parts, with must-fix items |
| [docs/REPORT.md](docs/REPORT.md) | Overnight report: what was done, verified, and still open |

## Hardware summary

- **Eyeballs:** 46 mm, 64 mm apart, direct-drive pan/tilt per eye. Collision-checked over pan ±35° and tilt ±25°.
- **Servos:** 4x Feetech SCS0009 serial bus servos with 10-bit position feedback, so the servo reads the gaze angle directly.
- **Cameras:** Raspberry Pi Camera Module v2 (IMX219), one per eyeball, connected to the AGX Orin via a CSI adapter. See [docs/hardware/CAMERA_DECISION.md](docs/hardware/CAMERA_DECISION.md).
- **Modes:** linked stereo (vergence), independent gaze per eye, single eye (the brief's condition), and person-following through a crowd.

## Quick start

```bash
# CAD (Mac/Linux)
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python build123d trimesh networkx shapely rtree scipy matplotlib numpy pytest opencv-python-headless
cd cad && ../.venv/bin/python eyes.py && ../.venv/bin/python -m pytest -q test_cad.py

# Every test: CAD (both camera profiles) + ROS pure-Python; --docker adds colcon build/test in ROS 2 Humble
scripts/test_all.sh
scripts/test_all.sh --docker
```

For ROS 2 on the Jetson, see [ros2_ws/README.md](ros2_ws/README.md) and [docs/hardware/JETSON_SETUP.md](docs/hardware/JETSON_SETUP.md).

## Credits and inspiration

- The mechanism is inspired by the Ikkalebob / Will Cogley "Simplified 3D Printed Animatronic Dual Eye Mechanism" (Instructables, 2019). The CAD here is an original parametric design; no files were copied.
- The SCS0009 envelope was measured from `scs0009.stl` in [pollen-robotics/AmazingHand](https://github.com/pollen-robotics/AmazingHand) (Apache-2.0).
