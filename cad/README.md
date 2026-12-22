# CAD: Prosthetic Eyes v1

Parametric source: `eyes.py` (build123d, Python). Every dimension is in the PARAMETERS block at the top.
Change a number, re-run, and new STEP/STL files appear in `out/`.

```bash
cd cad
../.venv/bin/python eyes.py      # export all printed parts + out/assembly.step
../.venv/bin/python check.py     # interference check at 9 extreme poses (exit 0 = no overlaps)
../.venv/bin/python render.py    # preview PNGs (slow, about 10 min, matplotlib)
```

Setup (once): `uv venv --python 3.11 .venv && uv pip install --python .venv/bin/python build123d trimesh networkx shapely matplotlib numpy`.
Do not install `cadquery` in the same venv; its OCP version conflicts with build123d.

## Design

Each eye has its own 2-axis direct-drive gimbal.

- **Pan:** a Feetech SCS0009 servo stands upright in a tower on the base. Its horn is screwed under the fork crossbar.
- **Tilt:** a second SCS0009 sits in a window in the fork's outer arm. Its horn is screwed to a boss on the eyeball.
- **Idler:** on the inner side, an M3 screw goes through a printed bushing into the eyeball's idler bore.
- **Why direct drive:** the servo's position feedback is the gaze angle. There is no linkage to calibrate.
- **Camera:** a Raspberry Pi Camera Module v2 sits on a printed cradle inside the eyeball, connector down. The front cap carries the iris and a pupil hole sized to the lens field of view. The FFC cable leaves through a slot at the back of the eyeball, then through a slot in the base.

Key numbers: eyeball 46 mm, IPD 64 mm, eye center 60 mm above the base top, pupil hole 19 mm, pan ±35° and tilt ±25° checked free of collisions.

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
- 2x Pi Camera v2 with 15-pin FFC cables (length and type: see `docs/hardware/CAMERA_DECISION.md`)
- 8x M2x4 self-tap screws (camera)
- 8x M2x6 self-tap screws (servo tabs)
- About 8x M2x5 screws for the horns: drill on assembly, see below
- 2x M3x12 screws with nuts (idlers)
- 4x M3 screws to mount the base

## Assembly order (per eye)

1. Screw the camera to the cradle (lens forward, connector down) and plug in the FFC. Thread the FFC through the cradle window and the rear slot. Drop the cradle onto the ledge in the rear shell; the flats key it against the bosses. Glue it with a drop of CA if loose.
2. Press the front cap spigot into the rear shell.
3. **Tilt horn:** center the horn hub in the 7.5 mm recess on the horn-side boss. Mark the horn holes, drill 1.5 mm, then screw the horn on.
4. Hold the eyeball in the fork. Push the tilt servo in through the arm window from outside so its spline enters the horn. Screw the tabs in (M2x6).
5. Put the horn screw in by reaching through the idler bore and across the eye interior with a thin screwdriver. Then insert the idler bushing and the M3 screw from the arm side.
6. **Pan horn:** screw it under the crossbar the same way as the tilt horn (recess, mark, drill). Center both servos at position 511 before you fix the horns. Press the fork onto the pan servo spline and fit the horn screw through the crossbar access hole.

## Verification status of dimensions

| Dimension | Value | Source | Status |
|---|---|---|---|
| SCS0009 body 23.2 x 12.1 x 25.25 (incl. boss) | 23.2 / 12.1 / 21.44+3.81 | Seeed page + AmazingHand `scs0009.stl` (Apache-2.0) | verified: two sources agree |
| SCS0009 tab holes Ø2.0 at 28.5 mm, shaft 6.0 mm from end | as given | AmazingHand STL slices | from a CAD model, not a datasheet drawing: **measure a real servo** |
| Pi Camera v2 board 25 x 23.862, holes Ø2.2 on 21 x 12.5, lens center 9.462 from connector edge | as given | Raspberry Pi drawing RPI-CAM-V2_1 | verified from the drawing |
| Lens housing 8.5 mm square | 8.5 | same drawing | verified |
| Lens housing height 5.5, connector depth 3.0 | estimates | total thickness "around 9 mm" (RPi docs) | **estimate: measure, then adjust `LENS_H`, `CONN_BACK`** |
| Horn stack (servo top face to horn face) 7.5 | estimate | none | **estimate: measure your horn and set `HORN_STACK`** |
| FOV 62.2° x 48.8° | 37.05° half diagonal | RPi docs | verified |

Before printing, measure the 4 items marked **measure** or **estimate** with calipers. Update the parameters, then run `eyes.py` and `check.py` again.

## Known limits

- The horn mounting holes are drilled on assembly, because no horn drawing for the SCS0009 was found.
- The rear shell needs supports. A rim-down print would turn the cradle ledge into an overhang.
- There are no eyelids in v1, because lids would block the camera. A cosmetic lid can be added later. A "glasses" front frame like reference image 1 is not compatible with ±35° pan: the fork arms sweep a 36 mm radius.
- The renders come from matplotlib (no shading). Open `out/assembly.step` in Fusion 360 or FreeCAD for a real view.
