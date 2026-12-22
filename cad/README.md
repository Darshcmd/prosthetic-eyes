# CAD: Prosthetic Eyes v1

Parametric source: `eyes.py` (build123d, Python). Every dimension is in the PARAMETERS block at the top.
Change a number, re-run, and new STEP/STL files appear in `out/<camera>/`.

Two camera profiles are supported. Only the eyeball parts differ: the rear shell, cradle and front cap.

- `ov9281_usb` (default, recommended): Waveshare OV9281 USB global-shutter camera
- `pi_cam_v2`: Raspberry Pi Camera Module v2 / IMX219 (Plan B, via the Arducam B0472 kit)

```bash
cd cad
EYE_CAMERA=ov9281_usb ../.venv/bin/python eyes.py   # export all parts to out/ov9281_usb/
EYE_CAMERA=pi_cam_v2  ../.venv/bin/python eyes.py   # export all parts to out/pi_cam_v2/
../.venv/bin/python check.py                        # interference check at 9 extreme poses (exit 0 = clean)
../.venv/bin/python -m pytest -q test_cad.py        # 13 tests per profile: watertight STL, fit, FOV, sweep, interference
../.venv/bin/python render.py                       # preview PNGs (slow, about 10 min, matplotlib)
```

Setup (once): `uv venv --python 3.11 .venv && uv pip install --python .venv/bin/python build123d trimesh networkx shapely matplotlib numpy`.
Do not install `cadquery` in the same venv; its OCP version conflicts with build123d.

## Design

Each eye has its own 2-axis direct-drive gimbal.

- **Pan:** a Feetech SCS0009 servo stands upright in a tower on the base. Its horn is screwed under the fork crossbar.
- **Tilt:** a second SCS0009 sits in a window in the fork's outer arm. Its horn is screwed to a boss on the eyeball.
- **Idler:** on the inner side, an M3 screw goes through a printed bushing into the eyeball's idler bore.
- **Why direct drive:** the servo's position feedback is the gaze angle. There is no linkage to calibrate.
- **Camera:** the camera board sits on a printed cradle inside the eyeball, with 4 corner posts. The front cap carries the iris and a pupil hole sized to the field of view. The camera cable leaves through a slot at the back of the eyeball, then through a slot in the base.
  - OV9281: the SH1.0 4-wire lead runs round the bottom board edge.
  - Pi Camera: the 15-pin FFC runs through the cradle window.

Key numbers: eyeball 46 mm, IPD 64 mm, eye center 60 mm above the base top, pan ±35° and tilt ±25° checked free of collisions. The pupil hole is 23.2 mm for OV9281 (sized for crops up to 80° diagonal) and 19.0 mm for Pi Camera v2.

## Printed parts (`out/`)

| File | Qty | Print orientation | Notes |
|---|---|---|---|
| eye_front_cap_x2 | 2 | rim (spigot) down | no supports; white PLA; paint the iris ring (0.6 mm recess) |
| eye_rear_shell_R / _L | 1 each | pole down | needs supports (dome + ledge); PLA/PETG |
| camera_cradle_x2 | 2 | flat | M2x4 self-tap screws hold the camera board |
| fork_R / fork_L | 1 each | crossbar flat on bed | no supports |
| idler_bushing_x2 | 2 | standing on shoulder | 100% infill |
| base | 1 | flat | no supports |

Suggested print-service settings: 0.2 mm layers, 3 walls, 25% infill (forks 40%), PLA or PETG.
Fits use 0.2 mm clearance (`CLR`). If the shop's printer runs tight, raise `CLR` to 0.3 and re-export.

## Hardware per robot

- 4x SCS0009 servos with their stock horns and horn screws
- 2x Waveshare OV9281 USB Camera (A) with their SH1.0 4-pin cables (or 2x IMX219 Pi Camera v2 class modules, Plan B)
- 8x M2x8 self-tap screws (camera; OV9281 posts are 7 mm tall, Pi Camera posts are short, so use M2x4 there)
- 8x M2x6 self-tap screws (servo tabs)
- About 8x M2x5 screws for the horns: drill on assembly, see below
- 2x M3x10 countersunk screws, DIN 7991 (idlers; they self-tap into the printed bushing, no nut)
- 4x M3 screws to mount the base

## Assembly order (per eye)

The eyeball is fitted to its fork **empty**: the tilt horn screw is driven along the tilt axis, through the idler bore and across the shell, and the camera's back-side parts would block that path. The camera goes in last.

1. **Tilt horn:** center the horn hub in the 7.5 mm recess on the horn-side boss of the empty rear shell. Mark the horn holes, drill 1.5 mm, then screw the horn on.
2. Center the tilt servo at position 511. Hold the rear shell in the fork. Push the tilt servo in through the arm window from outside so its spline enters the horn. Screw the tabs in (M2x6).
3. Fit the horn screw: pass a precision screwdriver (shaft under 5 mm) through the idler bore, across the empty shell, to the horn access hole.
4. **Idler:** slide the bushing into the idler bore, shoulder outwards. Drive the M3x10 countersunk screw through the inner arm into the bushing; it cuts its own thread in the 2.5 mm pilot. The head sits flush in the countersink, because the two inner arms are only 5 mm apart. Check that the eye tilts freely.
5. Screw the camera to the cradle posts with the lens forward. Plug in the cable: SH1.0 for OV9281 (header at the bottom), FFC for the Pi Camera (connector down). Feed the cable out through the rear slot, then lower the cradle onto the ledge from the front; the flats key it against the bosses. Glue it with a drop of CA if loose.
6. Press the front cap spigot into the rear shell.
7. **Pan horn:** screw it under the crossbar the same way as the tilt horn (recess, mark, drill). Center both servos at position 511 before you fix the horns. Press the fork onto the pan servo spline and fit the horn screw through the crossbar access hole.

## Verification status of dimensions

| Dimension | Value | Source | Status |
|---|---|---|---|
| SCS0009 body 23.3 x 12.1 x 25.25 (incl. boss) | 23.3 / 12.1 / 21.44+3.81 | Feetech SCS0009 spec sheet p.6 drawing; Seeed page and AmazingHand `scs0009.stl` (Apache-2.0) within 0.1 | verified from the drawing |
| SCS0009 tab holes 2-Ø2 at 28.5 mm (8.55 / 19.95 from shaft), shaft 5.95 mm from end, tabs 32.5 x 11 x 1.6 | as given | Feetech SCS0009 spec sheet p.6 drawing | verified from the drawing |
| Pi Camera v2 board 25 x 23.862, holes Ø2.2 on 21 x 12.5, lens center 9.462 from connector edge | as given | Raspberry Pi drawing RPI-CAM-V2_1 | verified from the drawing |
| Lens housing 8.5 mm square | 8.5 | same drawing | verified |
| Lens housing height 5.5, connector depth 3.0 | estimates | total thickness "around 9 mm" (RPi docs) | **estimate: measure, then adjust `LENS_H`, `CONN_BACK`** |
| Horn stack (servo top face to horn face) 7.5 | estimate | none | **estimate: measure your horn and set `HORN_STACK`** |
| FOV 62.2° x 48.8° | 37.05° half diagonal | RPi docs | verified |
| OV9281 USB board 25 x 25, holes Ø2 on 21 x 21, PCB 1.6, lens tip 3.9 above PCB, 11.6 total | as given | Waveshare outline drawing (OV9281-1MP-USB-Camera-A-details-size.jpg) | verified from the drawing |
| OV9281 back-side parts envelope ±8.4 x ±10, 6.1 deep | estimate | depth from the drawing; footprint not drawn | **estimate: measure** |
| OV9281 lens holder block 13.5 mm | estimate | scaled from the drawing's front view | **estimate: measure** |

Before printing, measure the 4 items marked **measure** or **estimate** with calipers. Update the parameters, then run `eyes.py` and `check.py` again.

## Known limits

- The horn mounting holes are drilled on assembly, because no horn drawing for the SCS0009 was found.
- The rear shell needs supports. A rim-down print would turn the cradle ledge into an overhang.
- There are no eyelids in v1, because lids would block the camera. A cosmetic lid can be added later. A "glasses" front frame like reference image 1 is not compatible with ±35° pan: the fork arms sweep a 36 mm radius.
- The renders come from matplotlib (no shading). Open `out/assembly.step` in Fusion 360 or FreeCAD for a real view.
