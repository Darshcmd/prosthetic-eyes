#!/bin/bash
# Run every test in the repo.
#   scripts/test_all.sh           CAD tests (both camera profiles) + ROS pure-Python tests
#   scripts/test_all.sh --docker  also colcon build + colcon test in ros:humble-ros-base
# Venv: uv venv -p 3.11 .venv && uv pip install --python .venv/bin/python build123d trimesh networkx shapely rtree scipy matplotlib pytest numpy opencv-python-headless pyyaml
# ROS pure-Python tests need: numpy, pytest, opencv-python-headless, pyyaml (no ROS install).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PY:-$ROOT/.venv/bin/python}"
fail=0
export EYE_OUT="$(mktemp -d)"   # CAD test exports go here, so cad/out/ (committed) is not rewritten
trap 'rm -rf "$EYE_OUT"' EXIT

echo "== CAD"
for cam in ov9281_usb pi_cam_v2; do
  (cd "$ROOT/cad" && EYE_CAMERA=$cam "$PY" eyes.py >/dev/null &&
   EYE_CAMERA=$cam "$PY" -m pytest -q -p no:cacheprovider test_cad.py | tail -1 | sed "s/^/$cam: /") || fail=1
done

echo "== ROS packages (pure Python)"
SRC="$ROOT/ros2_ws/src"
for pkg in eyes_driver eyes_camera eyes_perception eyes_ego; do
  (cd "$SRC/$pkg" && PYTHONPATH=".:$SRC/eyes_ego" "$PY" -m pytest -q -p no:cacheprovider test | tail -1 | sed "s/^/$pkg: /") || fail=1
done

if [[ "${1:-}" == "--docker" ]]; then
  echo "== colcon (ros:humble-ros-base)"
  docker run --rm -v "$ROOT/ros2_ws:/src_ro:ro" ros:humble-ros-base bash -c '
    set -eo pipefail; source /opt/ros/humble/setup.bash
    apt-get update -qq >/dev/null; mkdir -p /ws && cp -r /src_ro/src /ws/src && cd /ws
    rosdep update -q >/dev/null 2>&1 || true
    rosdep install --from-paths src --ignore-src -y -q --skip-keys "rviz2 joint_state_publisher_gui" >/dev/null 2>&1
    colcon build --event-handlers console_cohesion- 2>&1 | grep Summary
    colcon test --event-handlers console_direct- >/dev/null 2>&1 || true
    colcon test-result --all | tail -1
    colcon test-result --all >/dev/null' || fail=1
fi

find "$ROOT/cad" "$ROOT/ros2_ws" -name __pycache__ -prune -exec rm -rf {} +
[[ $fail == 0 ]] && echo "ALL PASSED" || { echo "FAILURES"; exit 1; }
