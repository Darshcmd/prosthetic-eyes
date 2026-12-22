"""Render assembly previews to out/render_*.png (matplotlib, no GPU). Run: ../.venv/bin/python render.py"""
import subprocess, sys, tempfile
from pathlib import Path
from build123d import export_stl
import eyes

POSES = {"neutral": (0, 0, 0, 0), "look_left_up": (30, 20, 30, 20), "converge": (-25, 0, 25, 0)}
here = Path(__file__).parent
for name, pose in POSES.items():
    a = eyes.assembly(*pose)
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for k, v in a.items():
            p = Path(d) / f"{k}.stl"; export_stl(v, str(p), tolerance=0.1, angular_tolerance=0.3); paths.append(str(p))
        subprocess.run([sys.executable, str(here / "tools/render_stl.py"), *paths, str(here / f"out/render_{name}.png")], check=True)
    print("rendered", name)
