# Build guide: Prosthetic Eyes

Order of work, from parts to the first EGO experiment. Each step names the file with the details.
The stages follow the brief's plan (weeks 1–12). Hardware work runs in parallel with the software
stages that do not need it.

## Phase 0: decide and order (day 1)

1. Read [DESIGN.md](../DESIGN.md) and [hardware/CAMERA_DECISION.md](hardware/CAMERA_DECISION.md).
   - **Camera choice.** The default is the Waveshare OV9281 USB: global shutter, no driver. If you need colour Pi cameras, Plan B is the Arducam B0472 kit. It is the only way found to connect a Pi Camera v2 / IMX219 to the AGX Orin dev kit.
2. Order everything in [hardware/BOM.md](hardware/BOM.md). The recommended build costs about ₹17,000 (US$185), excluding printing. Buy 1 spare servo.
3. Check which JetPack is flashed (`cat /etc/nv_tegra_release`). See [hardware/JETSON_SETUP.md](hardware/JETSON_SETUP.md) §0–1. Stay on JetPack 6.x + ROS 2 Humble unless you need Ubuntu 24.04. ROS 2 Humble support ends in May 2027; Jazzy on JetPack 7.2 is the later path.

## Phase 1: measure, then print (days 2–7)

1. When the parts arrive, measure the items marked **measure** / **estimate** in [cad/README.md](../cad/README.md):
   - the horn stack height
   - the OV9281 back-side parts envelope and lens holder size
2. Set the measured values in the PARAMETERS block of `cad/eyes.py`, then regenerate and re-test:
   ```bash
   cd cad
   EYE_CAMERA=ov9281_usb ../.venv/bin/python eyes.py
   EYE_CAMERA=ov9281_usb ../.venv/bin/python -m pytest -q test_cad.py
   ```
3. Send `cad/out/ov9281_usb/*.stl` to the print service. Quantities and orientations are in the table in
   `cad/README.md`. The `_x2` files are printed twice. Ask for PLA or PETG, 0.2 mm layers, 3 walls, and supports on the rear shells only.
4. **Optional, recommended:** print one rear shell, one cradle and one cap first. Check the camera fit and the cap spigot before ordering the rest. If the fits are tight, raise `CLR` from 0.2 to 0.3.

## Phase 2: bench-test electronics (parallel with printing)

Follow [hardware/WIRING.md](hardware/WIRING.md) and [hardware/JETSON_SETUP.md](hardware/JETSON_SETUP.md) §4–5.

1. **Servos, one at a time.** Each SCS0009 ships with ID 1.
   - Connect one servo, ping it, set its ID (1 = left pan, 2 = left tilt, 3 = right pan, 4 = right tilt), and label it.
   - Use the SCServo SDK example or the `eyes_driver` scripts. See [ros2_ws/README.md](../ros2_ws/README.md).
   - Confirm the byte order. The SCS series is big-endian; check by reading the present position and comparing it to the horn angle.
2. Chain all 4 servos and sync-read their positions at 1 Mbps.
3. **Cameras.** Plug both OV9281s into separate USB ports and check `v4l2-ctl --list-formats-ext` shows MJPG 1280x720 @ 120. Create the udev symlinks for each camera by USB port path.
4. Power: a 5 V 5 A supply through a 5 A fuse to the adapter, with common ground. Never power the servos from the Jetson.

## Phase 3: software without hardware (brief stages 1–2, weeks 1–5)

1. Install ROS 2 Humble on the Jetson and build `ros2_ws` (see `ros2_ws/README.md`).
2. Run the simulator launch. The full loop runs with mock servos and a fake world: memory, world model, gaze planner.
3. Run the cup-game strategy table and compare it with the brief's toy-simulation numbers.
4. **Brief stage 1:** fixed webcam (the overhead C270), detect cups, track the ball with 3 cups. Fix tracking with all cups visible before going further (the brief's stop condition).
5. **Brief stage 2:** record swaps with the overhead camera. Train and evaluate world model A (physics), the IMM baseline and B (GRU). Fix these before running experiments:
   - the 5 must-fix items in [CONCEPT_REVIEW.md](CONCEPT_REVIEW.md) §2–5
   - the stop condition "not better than IMM", replacing "not better than chance"

## Phase 4: assemble the eyes (after printing)

Follow the assembly order in `cad/README.md`. Summary per eye:

1. Set the servos to centre (position 511, `scs_tool center <id>`) **before** fixing any horn.
2. Fix the tilt horn to the boss of the **empty** rear shell (centre recess, mark, drill 1.5 mm, M2x5 screws).
3. Hold the empty shell in the fork. Push the tilt servo in through the arm window onto the horn, then screw its tabs. Fit the horn screw with a precision screwdriver through the idler bore, across the empty shell.
4. Fit the idler bushing and the M3x10 countersunk screw; it self-taps into the bushing.
5. Camera onto the cradle, cable out of the rear slot, cradle down onto its ledge, cap pressed on. The camera goes in last because its back-side parts block the horn screw.
6. Fix the pan horn under the crossbar. Mount the pan servo in its base tower, then press the fork onto the spline.
7. Cable: rear slot, then down behind the crossbar, then through the base slot. Leave 60–80 mm of free length, and zip-tie it at the base.
8. Move each joint by hand through its full range with power off. Nothing should touch. `check.py` already verifies this in CAD for pan ±35° and tilt ±25°.

## Phase 5: calibrate (brief stage 3 start, week 6)

1. **Servo zero and direction.** Command 0 rad and adjust the per-joint offset and direction in `eyes_driver/config/calibration.yaml` until each eye looks straight ahead. Sign convention: pan + = left, tilt + = down.
2. **Camera intrinsics** for each eye: print the 9x6, 25 mm checkerboard and run `ros2 run eyes_camera calibrate_eye --side left` (then `right`). It fits the fisheye model, rejects a bad result and writes `~/.ros/camera_info/<side>_eye.yaml`, which `eye_camera` loads automatically. See [hardware/CALIBRATION.md](hardware/CALIBRATION.md).
3. **Eye extrinsics.** Check the URDF camera offset (optical centre about 10 mm in front of the rotation centre). Fixate a board corner at several servo poses and check that the reprojection error stays small.
4. **Software fovea.** Set the crop FOV (default 40° horizontal). This is the "narrow view" variable for experiments.

## Phase 6: demos and experiments (brief stages 3–4, weeks 6–12)

The ranked experiment list, with setup, metric and baseline for each, is in [research/RESEARCH_MAP.md](research/RESEARCH_MAP.md) §4:

1. L1 simple cup game demo (3 cups, 1 ball).
2. **L2 hard cup game: the core claim.** 6 cups, 2 balls, 2 cups in view. Compare every gaze strategy with no world model, physics, IMM and GRU, about 1,000 games per condition.
3. Person following through a crowd: re-ID + occlusion memory + prediction (your requested mode).
4. Independent eyes vs linked stereo vs single eye.
5. L3: ball behind a screen, predict time to emerge.
6. Saccade-blur down-weighting ablation (servo velocity flags unreliable frames).

Log everything with `ros2 bag record`. Put ArUco tags on cup tops for overhead ground truth.

## Where things can go wrong

| Risk | Sign | Fix |
|---|---|---|
| Horn stack height differs from 7.5 mm | eyeball rubs the fork arm, or the horn doesn't reach the boss | measure, set `HORN_STACK`, reprint the fork |
| Camera cable fatigue | dropouts at extreme pan | longer service loop, silicone wire, strain relief |
| Servo jitter or wrong positions | position readback jumps | wrong byte order (SCS = big-endian) or a power dip: add the capacitor, check the supply |
| USB bandwidth | one camera drops to low fps | put each camera on its own USB root port, or lower the fps |
| Gaze gain is within noise | EGO ≈ "follow probable cups" | narrower view (smaller crop), more trials; report the memory result as the main claim (the brief's own plan) |
