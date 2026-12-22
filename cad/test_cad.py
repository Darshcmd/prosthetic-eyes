"""CAD tests. Run from cad/: ../.venv/bin/python -m pytest -q test_cad.py"""
import math
from pathlib import Path

import pytest
import trimesh

import eyes

OUT = Path(__file__).parent / "out"


@pytest.fixture(scope="session", autouse=True)
def exported():
    eyes.main()


@pytest.mark.parametrize("name", list(eyes.PRINTED))
def test_stl_is_printable_solid(name):
    m = trimesh.load(OUT / f"{name}.stl", force="mesh")
    assert m.is_watertight, f"{name} not watertight"
    assert m.volume > 0


def test_camera_board_corners_inside_shell():
    # farthest board corner from the lens axis must clear the inner wall at the board plane
    corner = math.hypot(eyes.CAM_W / 2, max(eyes.CAM_TOP, -eyes.CAM_BOT))
    r_inner = math.sqrt((eyes.R - eyes.WALL) ** 2 - eyes.CAM_BOARD_FRONT_Y ** 2)
    assert corner + 0.5 < r_inner


def test_pupil_covers_fov():
    r = eyes.pupil_radius_on_surface()
    y_surface = math.sqrt(eyes.R ** 2 - r ** 2)
    half = math.degrees(math.atan((r - eyes.LENS_APERTURE_R) / (y_surface - eyes.CAM_BOARD_FRONT_Y - eyes.LENS_H)))
    assert half >= eyes.FOV_HALF_DIAG


def test_neighbour_forks_clear_at_full_pan():
    # inner idler arm corner sweep radius must leave a gap to the other eye's sweep
    x = eyes.IDLER_ARM_X0 + eyes.IDLER_ARM_T
    r = math.hypot(x, eyes.IDLER_ARM_HW)
    assert 2 * r + 1.0 < eyes.IPD


def test_no_interference_at_extreme_poses():
    import subprocess, sys
    res = subprocess.run([sys.executable, str(Path(__file__).parent / "check.py")], capture_output=True, text=True,
                         cwd=Path(__file__).parent)
    assert res.returncode == 0, res.stdout[-2000:]
