# Overnight report: Prosthetic Eyes, 2026-12-22

Repository: private GitHub repo `Darshcmd/prosthetic-eyes` (branch `master`).

## 1. What was asked, and what was done

| Ask | Result | Where |
|---|---|---|
| Find the two reference projects | Image 2 = Ikkalebob / Will Cogley "Simplified 3D Printed Animatronic Dual Eye Mechanism" (Instructables 2019, 6x SG90). Image 1 **not found** after two search passes (one by agent, one visual check); low-confidence leads listed | [hardware/REFERENCE_PROJECTS.md](hardware/REFERENCE_PROJECTS.md) |
| CAD to print, with tweaks | New **parametric** design: neither reference fits a camera, and image 1's glasses frame collides with a ±35° pan. 8 printed parts, STEP + STL, two camera profiles | [cad/](../cad/) |
| Cameras in the eyeballs, Jetson AGX Orin | Camera chosen: Waveshare OV9281 USB (global shutter, 25x25 mm). Pi Camera v2 kept as Plan B with its own CAD profile | [hardware/CAMERA_DECISION.md](hardware/CAMERA_DECISION.md) |
| ROS 1 or 2 | **ROS 2 Humble**. ROS 1 Noetic ended in May 2025 and does not run on JetPack 6 | [ros2_ws/](../ros2_ws/) |
| Study the brief in depth | Concept, logic and learning review: 5 must-fix items, all implemented | [CONCEPT_REVIEW.md](CONCEPT_REVIEW.md) |
| Person-tracking mode | Implemented (re-ID + motion gate + occlusion memory), tested on synthetic crossings | `ros2_ws/src/eyes_ego` |
| Servos (SG90 / MG996R / similar budget) | **Feetech SCS0009** bus servo (₹1,027): 10-bit position feedback, SG90 size. MG996R rejected: too big, no feedback | [hardware/SERVO_DECISION.md](hardware/SERVO_DECISION.md) |
| Testing | CAD 13 tests x 2 profiles; ROS 47 tests; colcon build + launch in a ROS 2 Humble container; independent code review (see §3) | below |
| Re-verify dimensions | Every CAD dimension traced to a source or marked **measure** | [cad/README.md](../cad/README.md) |
| Guide, BOM, README | Step-by-step guide; BOM ≈ ₹17,000 (US$185) excluding printing | [BUILD_GUIDE.md](BUILD_GUIDE.md), [hardware/BOM.md](hardware/BOM.md), [README](../README.md) |
| Research map | 10/10 brief papers verified, 17 more found, novelty check, 7 ranked experiments | [research/RESEARCH_MAP.md](research/RESEARCH_MAP.md) |

## 2. Key decisions (please check)

1. **Camera: OV9281 USB, not a Raspberry Pi camera.** The AGX Orin dev kit has no Pi 15/22-pin CSI port. The only adapter found ships inside the Arducam B0472 kit (US$179, 6x IMX219). The OV9281 USB gives:
   - a global shutter, as the brief asks;
   - a 25x25 mm board that fits a 46 mm eye;
   - a thin 4-wire cable that flexes through the gimbal;
   - no kernel driver.

   The costs: it is mono, and the 120° lens is wide. The narrow view becomes a **software fovea** (centre crop), so the view angle can be swept as an experiment variable. To use Pi cameras anyway, buy B0472 and print the `pi_cam_v2` CAD profile.
2. **Mechanism: own direct-drive design** (inspired by the Cogley design). Each servo's feedback is the gaze angle directly. Each eye has its own pan and tilt, so one design covers linked stereo, independent and single-eye modes.
3. **No eyelids in v1.** They would block the camera.

## 3. Verification

| Check | Result |
|---|---|
| CAD tests, `ov9281_usb` | 13 passed: watertight STL for every part, camera fits the shell, pupil covers the FOV, fork sweep clears the neighbour, no interference at 9 extreme poses, idler screw fits |
| CAD tests, `pi_cam_v2` | 13 passed |
| ROS pure-Python tests | driver 9, camera 4, perception 8, ego 26: all pass |
| One-command runner | `scripts/test_all.sh` (CAD both profiles + ROS pure-Python): all pass; `--docker` adds colcon in Humble. Writes CAD exports to a temp dir, so `cad/out/` is never rewritten |
| ROS 2 Jazzy container (same checks) | **passed**: `colcon build` 7/7, `colcon test` 47 tests, 0 failures, `sim.launch.py` 5 nodes, `/joint_states` 49.8 Hz |
| ROS 2 Humble container: rosdep, colcon build, colcon test, launch sim | **passed**: rosdep install OK; `colcon build` 7/7 packages; `colcon test` 47 tests, 0 failures; URDF parses (base_link, then 2x pan, tilt, camera_optical); `sim.launch.py` starts all 5 nodes, `/joint_states` at 49.8 Hz, the first simulated game completes with no errors in the log |
| Bug found in review and fixed | every `package.xml` had several dependencies in one `<exec_depend>` tag, so rosdep/colcon would misread them; split to one per tag |
| Bug found by tests and fixed | the rear-shell STL was not watertight (sphere pole tessellation); poles moved inside the bosses |
| Bug found in review and fixed | the render and check labels had converge/diverge swapped |
| Independent review (separate agent, read-only, each bug reproduced) | 6 defects found, all fixed with a regression test: |
| — person follow | the tracker ignored the eye's own rotation, so after one saccade the gate missed and the eye ran to the pan limit. Fix: shift the prediction by the gaze change (`compensate_ego_motion`) |
| — memory_node | a partial-swap hint equal to the departing slot, or inside the view, crashed the node (`KeyError`) or left belief mass < 1. Fix: drop such hints, exclude the departing slot. Cup-game numbers unchanged (same seed, identical output) |
| — servo driver | one corrupted status byte raised through the timer and killed the driver. Fix: drop the reply and count it |
| — servo driver | a silent servo stalled each tick by 60 ms (joint_states fell to 4 Hz). Fix: 5 ms reply timeout, poll silent servos 1 tick in 25 |
| — CAD idler | two M3 socket heads clashed in the 5 mm gap between the inner arms, and the nylock nut had no room inside the eye. Fix: M3x10 countersunk, flush, self-tapping into a 2.5 mm pilot in the bushing |
| — assembly order | the camera blocked the screwdriver path to the tilt horn screw. Fix: fit the empty eyeball first, camera last |

## 4. Findings that matter for the research

- **Memory claim holds in simulation.** Prediction raises accuracy from 29.5% to 55.3% (3 in view; 20,000 games, seed 1).
- **The gaze claim does not reproduce.** With prediction, information gain ties with "follow probable cups" (within 0.6 points on seed 0, 0.1 on seed 1). That hits the brief's own stop condition. The brief's prediction columns (53.6–63.2%) come out 6–15 points lower here under both readings of "70% prediction". Re-run after the review fixes with a second seed (20,000 games, ±0.7): EGO 29.5 / 55.3 / 37.0, follow probable cups 27.2 / 55.2 / 36.7, info gain without prediction 29.5 / 55.0 / 37.2, so the tie is stable. **Action:** check the original toy-simulation script and how it defines prediction before quoting 63.2%.
- **Measured prediction reliability** replaces the assumed 70%. On synthetic swaps, seeing 30% of the motion: world model A 50.1%, GRU 86.0%, chance 20%. Re-measure on real swaps.
- **Independent eyes break the narrow-view premise.** Two eyes on different cups see the whole 6-cup row (99.5%). For the research test, use a single eye, or narrow each eye's fovea until two eyes still cannot cover the row.
- **The novelty gap is narrow.** Three close 2026 papers: CST-WM, TrackWAM and BAMOS. Two physical shell-game papers the brief should cite: Chameleon and Reins. Reframe the contribution as the **separate measurement** of the memory effect vs the gaze effect.

## 5. Open items, in order

1. **Measure on arrival**, then set the CAD parameters and re-run the tests:
   - SCS0009 tab hole spacing and shaft offset
   - horn stack height
   - OV9281 back-side parts envelope and lens holder size
2. **Hardware not verified:**
   - SCS0009 byte order, 300° scale and the adapter echo
   - adapter USB IDs for udev, and the camera USB port paths
   - OV9281 at 120 fps on the Jetson, and its fisheye intrinsics
3. **Cup tracker on hardware:** written (`eyes_perception/cup_tracker*`, same `/objects` format as the simulator) and tested on synthetic detections only. Gates, slot radius and swap timing are guesses; the projection is sensitive because the eyes sit 6 cm above the table.
4. **Image 1 source:** not found. A reverse image search (Google Lens) on your photo is the quickest way. Not needed for the build.
5. **ROS 2 Humble ends in May 2027.** Jazzy on JetPack 7.2 is the later path. **Tested in `ros:jazzy-ros-base`: builds unchanged, 47 tests pass, the simulator launch runs.** The JetPack 7.2 camera and driver stack is still untested.
