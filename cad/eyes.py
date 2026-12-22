"""Prosthetic Eyes - parametric CAD (build123d).

Run:  ../.venv/bin/python eyes.py        -> writes out/*.step, out/*.stl, out/assembly.step
Coordinates (mm): x right, y forward (gaze), z up. Eye center = local origin.
Right eye: tilt servo on +x (outer side), idler on -x (inner side). Left eye = mirror in x.
All numbers that matter live in the PARAMETERS block. See ../DESIGN.md.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

from build123d import (
    Axis, Box, Cone, Cylinder, Location, Plane, Pos, Rot, Sphere, Compound,
    export_step, export_stl, Polyline, make_face, revolve, Part,
)

OUT = Path(os.environ.get("EYE_OUT") or Path(__file__).parent / "out") / os.environ.get("EYE_CAMERA", "ov9281_usb")

# ---------------------------------------------------------------- PARAMETERS
R = 23.0              # eyeball outer radius (46 mm eye)
WALL = 2.0            # shell wall
SPLIT_Y = 9.5         # front cap / rear shell split plane
CLR = 0.2             # sliding / fit clearance for FDM print service
IPD = 64.0            # eye center to eye center

# Camera profiles. Select with env var EYE_CAMERA (default ov9281_usb). All (x, z) are relative to the lens axis.
CAMERAS = {
    # Waveshare OV9281 1MP Mono USB Camera (A), SKU 31671. Waveshare outline drawing:
    # board 25x25, Ø2 holes on 21x21 square, PCB 1.6, lens tip 5.5 from PCB back (3.9 above front),
    # 11.6 total (back parts 6.1 deep), lens Ø6.95 front, M7 mount, 120 deg. SH1.0 4-pin at front bottom.
    "ov9281_usb": dict(
        W=25.0, TOP=12.5, BOT=-12.5, T=1.6, FRONT_Y=7.3, LENS_SQ=13.5, LENS_H=3.9,
        HOLES=[(-10.5, 10.5), (10.5, 10.5), (-10.5, -10.5), (10.5, -10.5)], HOLE_POST_R=1.9,
        BACK=dict(hx=8.4, z0=-10.0, z1=10.0, depth=6.1),   # back-side parts envelope: estimate, measure
        CONN=None,
        FOV_HALF=40.0,        # pupil sized for a software-fovea crop up to 80 deg diagonal, not the full 120
        APERTURE_R=3.5,
        CRADLE_Y=(-2.6, -0.6), WIN=(8.6, -16.0, 8.6),
    ),
    # Raspberry Pi Camera Module v2 (RPI-CAM-V2_1 drawing), FFC connector down.
    "pi_cam_v2": dict(
        W=25.0, TOP=14.4, BOT=-9.462, T=1.0, FRONT_Y=6.5, LENS_SQ=8.5, LENS_H=5.5,   # LENS_H estimate
        HOLES=[(-10.5, 12.4), (10.5, 12.4), (-10.5, -0.1), (10.5, -0.1)], HOLE_POST_R=2.25,
        BACK=dict(hx=10.4, z0=-9.462, z1=-9.462 + 5.5, depth=3.0),  # 15-pin FFC connector (depth estimate)
        CONN=(10.4, 5.5),
        FOV_HALF=37.05,       # IMX219 v2 lens: 62.2 x 48.8 deg
        APERTURE_R=2.0,
        CRADLE_Y=(2.5, 4.5), WIN=(8.0, -15.0, 10.0),
    ),
}
CAMERA = os.environ.get("EYE_CAMERA", "ov9281_usb")
CAM = CAMERAS[CAMERA]
CAM_W, CAM_TOP, CAM_BOT, CAM_T = CAM["W"], CAM["TOP"], CAM["BOT"], CAM["T"]
CAM_BOARD_FRONT_Y, LENS_SQ, LENS_H = CAM["FRONT_Y"], CAM["LENS_SQ"], CAM["LENS_H"]
CAM_HOLES = CAM["HOLES"]
FOV_HALF_DIAG, FOV_MARGIN, LENS_APERTURE_R = CAM["FOV_HALF"], 3.0, CAM["APERTURE_R"]
CRADLE_Y0, CRADLE_Y1 = CAM["CRADLE_Y"]
CRADLE_WIN = CAM["WIN"]

# Tilt axis bosses on the eyeball (axis = x)
BOSS_R = 7.0
BOSS_IN = 17.0                # inner end of boss (|x|)
BOSS_FACE = R + 1.5           # horn / idler face (|x|)
HORN_HUB_D, HORN_HUB_DEPTH = 7.5, 1.0
HORN_SCREW_ACCESS_D = 6.0     # through hole: horn screw head + screwdriver
IDLER_BORE_D = 5.2            # idler bushing bore

# Servo: Feetech SCS0009. Feetech spec sheet p.6 drawing; AmazingHand scs0009.stl agrees within 0.15 mm
SV_W = 12.1                   # body width
SV_FRONT, SV_BACK = 5.95, 17.35 # body length either side of shaft axis
SV_H = 21.44                  # body height (top face to bottom)
SV_BOSS_D, SV_BOSS_H = 12.0, 3.81
SV_SPLINE_D, SV_SPLINE_H = 4.0, 3.2
SV_TAB_BELOW_TOP, SV_TAB_T = 3.04, 1.6
SV_TAB_FRONT, SV_TAB_BACK = 10.55, 21.95
SV_TAB_HOLES = (8.55, -19.95) # along length axis, + = shaft end
SV_PILOT_D = 1.7              # M2 self-tapping pilot
HORN_STACK = 7.5              # servo body top face -> horn face (measure your horn, adjust)

# Fork (pan yoke)
ARM_GAP_IDLER = 1.0
IDLER_ARM_T, IDLER_ARM_HW = 4.0, 8.0
TILT_ARM_HW = 9.0
ARM_TOP = 12.5
XBAR_T, XBAR_GAP = 4.0, 2.0
PAN_RANGE, TILT_RANGE = 35.0, 25.0   # mechanical design range, deg

# Base
BASE_T = 3.0
BASE_HALF_X, BASE_Y0, BASE_Y1 = 64.0, -42.0, 22.0
FOOT_R, FOOT_H = 5.0, 8.0
M3_CLEAR = 3.4
M3_TAP_D = 2.5                # printed pilot, the M3 screw cuts its own thread
M3_CSK_D, M3_CSK_K = 6.0, 1.7  # DIN 7991 countersunk head: diameter, height
IDLER_SCREW_L = 10.0           # M3x10 countersunk; head sits flush in the inner arm face

# ---------------------------------------------------------------- derived
XBAR_TOP = -R - XBAR_GAP
XBAR_BOT = XBAR_TOP - XBAR_T
TILT_SV_TOP_X = BOSS_FACE + HORN_STACK          # servo body top face (x)
TILT_TAB_X = TILT_SV_TOP_X + SV_TAB_BELOW_TOP   # arm outer face where tabs rest
TILT_ARM_X0 = BOSS_FACE + 4.5                   # arm inner face, leaves room for horn
IDLER_ARM_X0 = BOSS_FACE + ARM_GAP_IDLER
PAN_SV_TOP_Z = XBAR_BOT - HORN_STACK
TOWER_TOP = PAN_SV_TOP_Z - SV_TAB_BELOW_TOP - SV_TAB_T
BASE_TOP = -60.0
assert TOWER_TOP > BASE_TOP + 10, "tower too short"
EYE_CENTER_ABOVE_BASE = -BASE_TOP


def box(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cyl_x(r, x0, x1, y=0.0, z=0.0) -> Part:
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def cyl_y(r, y0, y1, x=0.0, z=0.0) -> Part:
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def cyl_z(r, z0, z1, x=0.0, y=0.0) -> Part:
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))


def ring_y(profile_rz: list[tuple[float, float]]) -> Part:
    """Revolve a closed (r, y) profile about the y axis."""
    pts = [(r, y, 0) for r, y in profile_rz]
    face = make_face(Polyline(*pts, close=True))
    return revolve(face, Axis.Y)


# ---------------------------------------------------------------- eyeball
def sph(r) -> Part:
    # poles on the x axis: they end up inside the tilt bosses, which avoids pole tessellation gaps in STL
    return Rot(0, 90, 0) * Sphere(r)


def shell() -> Part:
    return sph(R) - sph(R - WALL)


def pupil_cone() -> Part:
    half = math.radians(FOV_HALF_DIAG + FOV_MARGIN)
    y0 = CAM_BOARD_FRONT_Y + LENS_H
    h = R + 3 - y0
    c = Cone(LENS_APERTURE_R, LENS_APERTURE_R + h * math.tan(half), h)
    return Pos(0, y0 + h / 2, 0) * Rot(-90, 0, 0) * c


def pupil_radius_on_surface() -> float:
    half = math.radians(FOV_HALF_DIAG + FOV_MARGIN)
    y0 = CAM_BOARD_FRONT_Y + LENS_H
    lo, hi = y0, R
    for _ in range(60):  # bisection: cone radius meets sphere
        y = (lo + hi) / 2
        r = LENS_APERTURE_R + (y - y0) * math.tan(half)
        lo, hi = (y, hi) if r * r + y * y < R * R else (lo, y)
    return LENS_APERTURE_R + (lo - y0) * math.tan(half)


def front_cap() -> Part:
    cap = shell() & box(-R, R, SPLIT_Y, R + 1, -R, R)
    r_in = math.sqrt((R - WALL) ** 2 - SPLIT_Y ** 2)
    spigot = cyl_y(r_in - CLR, SPLIT_Y - 2.0, SPLIT_Y) - cyl_y(r_in - CLR - 1.2, SPLIT_Y - 2.1, SPLIT_Y + 0.1)
    cap = cap + spigot
    iris_r = pupil_radius_on_surface() + 4.5
    iris = (sph(R + 1) - sph(R - 0.6)) & cyl_y(iris_r, 0, R + 2)
    return cap - iris - pupil_cone()


def rear_shell() -> Part:
    """Right-eye rear shell. Tilt horn side = +x, idler side = -x."""
    body = shell() & box(-R - 1, R + 1, -R - 1, SPLIT_Y, -R - 1, R + 1)
    # tilt bosses
    body = body + cyl_x(BOSS_R, BOSS_IN, BOSS_FACE) + cyl_x(BOSS_R, -BOSS_FACE, -BOSS_IN)
    # cradle ledge: flat face at y=CRADLE_Y0, 45-ish chamfer underneath (print pole-down)
    ledge = ring_y([(R - WALL + 0.3, CRADLE_Y0 - 2.6), (R - WALL + 0.3, CRADLE_Y0), (R - WALL - 1.6, CRADLE_Y0)])
    body = body + (ledge & sph(R - 0.5))
    # horn side: hub recess + access hole; idler side: bushing bore
    body = body - cyl_x(HORN_SCREW_ACCESS_D / 2, BOSS_IN - 1, BOSS_FACE + 1)
    body = body - cyl_x(HORN_HUB_D / 2, BOSS_FACE - HORN_HUB_DEPTH, BOSS_FACE + 1)
    body = body - cyl_x(IDLER_BORE_D / 2, -BOSS_FACE - 1, -BOSS_IN + 1)
    # FFC exit slot at the back, slightly below center
    body = body - box(-9.5, 9.5, -R - 2, -R + 8, -10.0, -6.0)
    return body


def camera_cradle() -> Part:
    r = math.sqrt((R - WALL) ** 2 - max(abs(CRADLE_Y0), abs(CRADLE_Y1)) ** 2) - CLR
    c = cyl_y(r, CRADLE_Y0, CRADLE_Y1)
    c = c - box(BOSS_IN - 0.5, 50, -10, 10, -50, 50) - box(-50, -BOSS_IN + 0.5, -10, 10, -50, 50)  # flats key rotation
    hx, z0, z1 = CRADLE_WIN
    c = c - box(-hx, hx, CRADLE_Y0 - 1, CRADLE_Y1 + 1, z0, z1)
    if CAM["CONN"]:
        hw, h = CAM["CONN"]
        c = c - box(-hw - 0.6, hw + 0.6, CRADLE_Y0 - 1, CRADLE_Y1 + 1, z0, CAM_BOT + h + 0.5)  # FFC connector
    for x, z in CAM_HOLES:
        c = c + cyl_y(CAM["HOLE_POST_R"], CRADLE_Y1 - 0.5, CAM_BOARD_FRONT_Y - CAM_T, x=x, z=z)
        c = c - cyl_y(SV_PILOT_D / 2 + 0.05, CRADLE_Y0 - 1, CAM_BOARD_FRONT_Y, x=x, z=z)
    return c


def idler_bushing() -> Part:
    """Printed bushing: screwed to the fork arm, turns inside the eye idler bore.

    The M3 screw self-taps into the 2.5 mm pilot, so no nut is needed inside the eye."""
    L = BOSS_FACE - BOSS_IN - 0.5                     # sleeve inside the boss bore
    b = cyl_x(IDLER_BORE_D / 2 - CLR / 2, 0, L)
    b = b + cyl_x(4.0, L, L + ARM_GAP_IDLER)          # shoulder = spacer between boss and arm
    return b - cyl_x(M3_TAP_D / 2, -1, 50)


# ---------------------------------------------------------------- fork
def fork() -> Part:
    """Right-eye pan fork. Horn of pan servo screws to the crossbar underside at (0, 0)."""
    x_idl0, x_idl1 = -IDLER_ARM_X0 - IDLER_ARM_T, -IDLER_ARM_X0
    x_t0, x_t1 = TILT_ARM_X0, TILT_TAB_X
    xbar = box(x_idl0, x_t1, -IDLER_ARM_HW, IDLER_ARM_HW, XBAR_BOT, XBAR_TOP)
    idl = box(x_idl0, x_idl1, -IDLER_ARM_HW, IDLER_ARM_HW, XBAR_BOT, 8.0)
    idl = idl + cyl_x(IDLER_ARM_HW, x_idl0, x_idl1, z=8.0 - IDLER_ARM_HW) & box(x_idl0, x_idl1, -20, 20, XBAR_BOT, 8.0)
    tilt = box(x_t0, x_t1, -TILT_ARM_HW, TILT_ARM_HW, XBAR_BOT, ARM_TOP)
    f = xbar + idl + tilt
    # tilt servo window and tab pilots
    f = f - box(x_t0 - 1, x_t1 + 1, -SV_W / 2 - CLR, SV_W / 2 + CLR, -SV_BACK - CLR, SV_FRONT + CLR)
    for zt in SV_TAB_HOLES:
        f = f - cyl_x(SV_PILOT_D / 2, x_t1 - 7, x_t1 + 1, z=zt if zt > 0 else zt)
    # servo boss clearance between arm and eye (horn swings here)
    # idler screw hole
    f = f - cyl_x(M3_CLEAR / 2, x_idl0 - 1, x_idl1 + 1)
    # 90 deg countersink so the head stays flush: the two inner arms are only 5 mm apart
    csk_r = M3_CSK_D / 2 + 0.1
    f = f - Pos(x_idl0 - 0.5 + csk_r / 2, 0, 0) * Rot(0, 90, 0) * Cone(csk_r + 0.5, 0.5, csk_r)
    # pan horn interface on crossbar underside
    f = f - cyl_z(HORN_HUB_D / 2, XBAR_BOT - 1, XBAR_BOT + HORN_HUB_DEPTH)
    f = f - cyl_z(HORN_SCREW_ACCESS_D / 2 - 0.5, XBAR_BOT - 1, XBAR_TOP + 1)
    return f


# ---------------------------------------------------------------- base
def tower(x: float) -> Part:
    t = box(x - 9, x + 9, -SV_BACK - 7.3, SV_FRONT + 7.5, BASE_TOP, TOWER_TOP)
    t = t - box(x - SV_W / 2 - CLR, x + SV_W / 2 + CLR, -SV_BACK - CLR, SV_FRONT + CLR, BASE_TOP - BASE_T - 1, TOWER_TOP + 1)
    for yt in SV_TAB_HOLES:
        t = t - cyl_z(SV_PILOT_D / 2, TOWER_TOP - 8, TOWER_TOP + 1, x=x, y=yt)
    return t


def base() -> Part:
    b = box(-BASE_HALF_X, BASE_HALF_X, BASE_Y0, BASE_Y1, BASE_TOP - BASE_T, BASE_TOP)
    b = b + tower(IPD / 2) + tower(-IPD / 2)
    for sx in (-1, 1):
        x = sx * IPD / 2
        b = b - box(x - SV_W / 2 - CLR, x + SV_W / 2 + CLR, -SV_BACK - CLR, SV_FRONT + CLR, BASE_TOP - BASE_T - 1, BASE_TOP + 1)
        b = b - box(x - 12, x + 12, -36.0, -28.0, BASE_TOP - BASE_T - 1, BASE_TOP + 1)  # camera FFC slot
    for fx in (-BASE_HALF_X + 7, BASE_HALF_X - 7):
        for fy in (BASE_Y0 + 7, BASE_Y1 - 7):
            b = b + cyl_z(FOOT_R, BASE_TOP - BASE_T - FOOT_H, BASE_TOP - BASE_T, x=fx, y=fy)
            b = b - cyl_z(M3_CLEAR / 2, BASE_TOP - BASE_T - FOOT_H - 1, BASE_TOP + 1, x=fx, y=fy)
    return b


# ---------------------------------------------------------------- reference (non-printed) parts
def servo_dummy() -> Part:
    """SCS0009 envelope, shaft along +z, shaft axis at origin, body top face at z=0, body toward -y."""
    s = box(-SV_W / 2, SV_W / 2, -SV_BACK, SV_FRONT, -SV_H, 0)
    s = s + cyl_z(SV_BOSS_D / 2, 0, SV_BOSS_H) + cyl_z(SV_SPLINE_D / 2, SV_BOSS_H, SV_BOSS_H + SV_SPLINE_H)
    zt = -SV_TAB_BELOW_TOP
    s = s + box(-SV_W / 2, SV_W / 2, -SV_TAB_BACK, SV_TAB_FRONT, zt - SV_TAB_T, zt)
    return s


def horn_dummy() -> Part:
    """Generic horn envelope: hub + disc. Replace with your measured horn."""
    hub = cyl_z(3.5, SV_BOSS_H, HORN_STACK) - cyl_z(SV_SPLINE_D / 2, SV_BOSS_H - 1, SV_BOSS_H + SV_SPLINE_H)
    return hub + cyl_z(10.0, HORN_STACK - 1.8, HORN_STACK)


def camera_dummy() -> Part:
    y1 = CAM_BOARD_FRONT_Y
    c = box(-CAM_W / 2, CAM_W / 2, y1 - CAM_T, y1, CAM_BOT, CAM_TOP)
    c = c + box(-LENS_SQ / 2, LENS_SQ / 2, y1, y1 + LENS_H, -LENS_SQ / 2, LENS_SQ / 2)
    b = CAM["BACK"]
    c = c + box(-b["hx"], b["hx"], y1 - CAM_T - b["depth"], y1 - CAM_T, b["z0"], b["z1"])
    return c


# ---------------------------------------------------------------- assembly
def eye_parts(pan_deg=0.0, tilt_deg=0.0) -> dict[str, Part]:
    """Right-eye moving parts at given pose, local eye frame."""
    tilt = Rot(tilt_deg, 0, 0)   # about x; + = look up in this CAD frame (ROS tilt sign is opposite)
    pan = Rot(0, 0, pan_deg)     # about z; + = look left (same as ROS pan)
    eye = {
        "rear_shell": rear_shell(),
        "front_cap": front_cap(),
        "camera_cradle": camera_cradle(),
        "camera": camera_dummy(),
    }
    eye = {k: pan * tilt * v for k, v in eye.items()}
    tilt_servo = Pos(TILT_SV_TOP_X, 0, 0) * Rot(0, -90, 0) * Rot(0, 0, -90) * servo_dummy()
    tilt_horn = Pos(TILT_SV_TOP_X, 0, 0) * Rot(0, -90, 0) * horn_dummy()
    moving = {"fork": fork(), "tilt_servo": tilt_servo, "tilt_horn": tilt_horn}
    moving = {k: pan * v for k, v in moving.items()}
    pan_servo = Pos(0, 0, PAN_SV_TOP_Z) * servo_dummy()
    pan_horn = Pos(0, 0, PAN_SV_TOP_Z) * horn_dummy()
    return {**eye, **moving, "pan_servo": pan_servo, "pan_horn": pan_horn}


def place(parts: dict[str, Part], side: str) -> dict[str, Part]:
    x = IPD / 2 if side == "R" else -IPD / 2
    out = {}
    for k, v in parts.items():
        v = v if side == "R" else v.mirror(Plane.YZ)
        out[f"{side}_{k}"] = Pos(x, 0, 0) * v
    return out


def assembly(r_pan=0.0, r_tilt=0.0, l_pan=0.0, l_tilt=0.0) -> dict[str, Part]:
    a = {"base": base()}
    a.update(place(eye_parts(r_pan, r_tilt), "R"))
    a.update(place(eye_parts(-l_pan, l_tilt), "L"))  # mirrored, so negate pan to keep world sign
    return a


PRINTED = {
    "eye_front_cap_x2": lambda: front_cap(),
    "eye_rear_shell_R": lambda: rear_shell(),
    "eye_rear_shell_L": lambda: rear_shell().mirror(Plane.YZ),
    "camera_cradle_x2": lambda: camera_cradle(),
    "fork_R": lambda: fork(),
    "fork_L": lambda: fork().mirror(Plane.YZ),
    "idler_bushing_x2": lambda: idler_bushing(),
    "base": lambda: base(),
}


def main():
    OUT.mkdir(exist_ok=True)
    for name, fn in PRINTED.items():
        p = fn()
        export_step(p, str(OUT / f"{name}.step"))
        export_stl(p, str(OUT / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.1)
        bb = p.bounding_box()
        print(f"{name:22s} vol={p.volume/1000:7.2f} cm3  size={bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f}")
    a = assembly()
    export_step(Compound(children=list(a.values())), str(OUT / "assembly.step"))
    print(f"pupil hole dia on surface = {2*pupil_radius_on_surface():.1f} mm")
    print(f"camera profile = {CAMERA}")
    print(f"eye center above base top = {EYE_CENTER_ABOVE_BASE:.1f} mm, tower top z = {TOWER_TOP:.2f}")


if __name__ == "__main__":
    main()
