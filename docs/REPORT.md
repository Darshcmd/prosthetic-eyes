# Report: Prosthetic Eyes, 2026-12-22

Repository: private GitHub repo `Darshcmd/prosthetic-eyes` (branch `master`).

## Final summary

**State: everything that can be done without the parts is done and tested. The one step left is to measure two dimensions on the real parts, then print.**

| Area | Final state | Evidence |
|---|---|---|
| CAD | 11 printed pieces (8 part types), two camera profiles, servo envelope matched to the Feetech SCS0009 drawing, camera matched to the Waveshare OV9281 drawing | 13/13 tests per profile; no collisions at 9 extreme poses |
| ROS 2 software | 7 packages: servo driver, cameras with fisheye calibration, perception (fisheye fovea, YOLO, cup tracker), EGO (belief, world models A/B, gaze planner, person follow with OSNet re-ID, simulator) | 83 colcon tests, 0 failures (3 need the OSNet weights and pass with them); simulator launch test passes |
| Testing | `scripts/test_all.sh` locally; Humble and Jazzy containers; GitHub Actions on every push | first CI run on `42a6d14`: CAD + pure-Python, colcon Humble, colcon Jazzy all passed |
| Reviews | two independent code reviews | 11 defects found, all fixed (the first 6 with regression tests) |
| Research | memory gain reproduces (29.5% to 55.3%); the gaze gain does not (ties "follow probable cups" within 0.1-0.6 points) | 20,000 simulated games per setting, two seeds (§5) |
| Models | YOLO (COCO cup / sports ball / person) and OSNet re-ID, both measured on grey images | §4, [hardware/DETECTOR.md](hardware/DETECTOR.md) |
| Docs | build guide, BOM (≈ ₹17,000 / US$185 without printing), wiring, Jetson setup, calibration, detector, research map, this report | [README](../README.md) |

Not verified, because it needs the hardware: the servos on the bus, the cameras at 120 fps on the Jetson, a real lens calibration, YOLO and OSNet speed on the Orin, and the cup tracker on a real table (§6).

## 1. What was asked, and what was done

| Ask | Result | Where |
|---|---|---|
| Find the two reference projects | Image 2 = Ikkalebob / Will Cogley "Simplified 3D Printed Animatronic Dual Eye Mechanism" (Instructables 2019, 6x SG90). Image 1 **not found** after two search passes (one by agent, one visual check); low-confidence leads listed | [hardware/REFERENCE_PROJECTS.md](hardware/REFERENCE_PROJECTS.md) |
| CAD to print, with tweaks | New **parametric** design: neither reference fits a camera, and image 1's glasses frame collides with a ±35° pan. 8 printed parts, STEP + STL, two camera profiles | [cad/](../cad/) |
| Cameras in the eyeballs, Jetson AGX Orin | Camera chosen: Waveshare OV9281 USB (global shutter, 25x25 mm). Pi Camera v2 kept as Plan B with its own CAD profile | [hardware/CAMERA_DECISION.md](hardware/CAMERA_DECISION.md) |
| ROS 1 or 2 | **ROS 2 Humble**. ROS 1 Noetic ended in May 2025 and does not run on JetPack 6 | [ros2_ws/](../ros2_ws/) |
| Study the brief in depth | Concept, logic and learning review: 5 must-fix items, all implemented | [CONCEPT_REVIEW.md](CONCEPT_REVIEW.md) |
| Person-tracking mode | Implemented: OSNet re-ID (ONNX/torch, colour-histogram fallback) + motion gate + occlusion memory; tested on synthetic crossings and real person crops | `ros2_ws/src/eyes_ego` |
| Servos (SG90 / MG996R / similar budget) | **Feetech SCS0009** bus servo (₹1,027): 10-bit position feedback, SG90 size. MG996R rejected: too big, no feedback | [hardware/SERVO_DECISION.md](hardware/SERVO_DECISION.md) |
| Testing | CAD 13 tests x 2 profiles; ROS 83 tests (3 need OSNet weights); simulator launch test; Humble and Jazzy containers; GitHub Actions CI; two independent code reviews (see §3) | below |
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
| ROS pure-Python tests | driver 9, camera 12, perception 17, ego 41 (+3 skipped without OSNet weights): all pass |
| One-command runner | `scripts/test_all.sh` (CAD both profiles + ROS pure-Python): all pass; `--docker` adds colcon in Humble. Writes CAD exports to a temp dir, so `cad/out/` is never rewritten |
| ROS 2 Jazzy container (same checks) | **passed**: `colcon build` 7/7, `colcon test` 83 tests, 0 failures, 3 skipped; launch test passes in 19 s |
| ROS 2 Humble container: rosdep, colcon build, colcon test, launch sim | **passed**: rosdep install OK; `colcon build` 7/7 packages; `colcon test` 83 tests, 0 failures, 3 skipped (was 47 before the last round); URDF parses (base_link, then 2x pan, tilt, camera_optical); `sim.launch.py` starts all 5 nodes, `/joint_states` at 49.8 Hz, the first simulated game completes with no errors in the log |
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
| Second independent review (last round, read-only) | fisheye math checked numerically (remap vs `cv2.fisheye.projectPoints` < 1e-4 px); 5 defects found, all fixed: |
| — CI | PyYAML missing from the pip list, so `eyes_camera` tests would fail on a clean runner. Fix: add `pyyaml` |
| — `calibrate_eye` | views from an earlier run were mixed into a new calibration. Fix: clear old views when capture starts |
| — `fov_deg:=25` launch example | the string became an integer parameter and would crash `fovea`. Fix: `ParameterValue(..., value_type=float)`; checked in rclpy: 240x135 fovea, f = 541.3 px |
| — `test_all.sh --docker` | a colcon failure could still print ALL PASSED (no pipefail). Fix: `set -o pipefail` and a test-result exit check |
| — docs | DETECTOR.md quoted the old 269x168 fovea; today it is 384x216 |

## 4. Last round: software that needed no hardware

| Piece | What was done | Measured |
|---|---|---|
| Official drawings | SCS0009 CAD matched to the Feetech spec sheet drawing (0.05-0.15 mm changes); OV9281 drawing already matched | tab holes 28.5 mm, Ø2, confirmed |
| Person re-ID | `eyes_ego/reid.py`: OSNet x0_25 (MIT weights from Hugging Face `kaiyangzhou/osnet`) via torch or ONNX, cosine distance, gate 0.35 | grey crops: 100% same-person kept, 91% different people rejected; colour histogram on grey has no usable threshold; ONNX = torch to 1.8e-6; 3.2 ms/crop ONNX on Mac CPU |
| Detector | `yolo_backend.py`, `conf` 0.25, `scripts/export_yolo_trt.sh` | 179 COCO images: grey keeps 85-94% of yolo11n cup boxes; the small fovea costs more than grey |
| Fisheye calibration | `calibrate_eye` (cv2.fisheye, quality gates), nominal intrinsics from the datasheet, camera_info loading | synthetic boards: fx 552.3 vs 552, RMS 0.21 px; rendered boards found and solved end to end |
| Fisheye fovea | `fovea` remaps the fisheye centre to a pinhole image | table point 27° off-axis: 2.6 cm error without the model, about 1e-6 m with it |
| CI | `.github/workflows/ci.yml`: Python + CAD job, colcon Humble + Jazzy jobs; `test_sim_launch.py` | launch test 19 s in both containers |

Write-ups: [research/PRETRAINED_MODELS.md](research/PRETRAINED_MODELS.md), [hardware/DETECTOR.md](hardware/DETECTOR.md), [hardware/CALIBRATION.md](hardware/CALIBRATION.md).

## 5. Findings that matter for the research

- **Memory claim holds in simulation.** Prediction raises accuracy from 29.5% to 55.3% (3 in view; 20,000 games, seed 1).
- **The gaze claim does not reproduce.** With prediction, information gain ties with "follow probable cups" (within 0.6 points on seed 0, 0.1 on seed 1). That hits the brief's own stop condition. The brief's prediction columns (53.6–63.2%) come out 6–15 points lower here under both readings of "70% prediction". Re-run after the review fixes with a second seed (20,000 games, ±0.7): EGO 29.5 / 55.3 / 37.0, follow probable cups 27.2 / 55.2 / 36.7, info gain without prediction 29.5 / 55.0 / 37.2, so the tie is stable. **Action:** check the original toy-simulation script and how it defines prediction before quoting 63.2%.
- **Measured prediction reliability** replaces the assumed 70%. On synthetic swaps, seeing 30% of the motion: world model A 50.1%, GRU 86.0%, chance 20%. Re-measure on real swaps.
- **Independent eyes break the narrow-view premise.** Two eyes on different cups see the whole 6-cup row (99.5%). For the research test, use a single eye, or narrow each eye's fovea until two eyes still cannot cover the row.
- **The novelty gap is narrow.** Three close 2026 papers: CST-WM, TrackWAM and BAMOS. Two physical shell-game papers the brief should cite: Chameleon and Reins. Reframe the contribution as the **separate measurement** of the memory effect vs the gaze effect.

## 6. Open items, in order

Everything that can be done without the parts is done. What is left needs the hardware:

1. **Hardware not verified:**
   - SCS0009 byte order, 300° scale and the adapter echo
   - adapter USB IDs for udev, and the camera USB port paths
   - OV9281 at 120 fps on the Jetson; run `calibrate_eye` for each eye
   - YOLO TensorRT export and OSNet speed on the Orin; both on real OV9281 frames
2. **Cup tracker on hardware:** written (`eyes_perception/cup_tracker*`, same `/objects` format as the simulator) and tested on synthetic detections only. Gates, slot radius and swap timing are guesses; the projection is sensitive because the eyes sit 6 cm above the table.
3. **Image 1 source:** not found. A reverse image search (Google Lens) on your photo is the quickest way. Not needed for the build.
4. **Jetson inference details to check on first run:** onnxruntime's TensorRT provider may take minutes to build the OSNet engine on first use (enable its engine cache); a YOLO engine exported at one `imgsz` must be run at that size.
5. **ROS 2 Humble ends in May 2027.** Jazzy on JetPack 7.2 is the later path. **Tested in `ros:jazzy-ros-base`: builds unchanged, 83 tests pass, the launch test passes.** The JetPack 7.2 camera and driver stack is still untested.
6. **Last step: measure the real parts**, then set the CAD parameters, run `scripts/test_all.sh` and print:
   - horn stack height (`HORN_STACK`)
   - OV9281 back-side parts envelope and lens holder size (`CAMERAS["ov9281_usb"]`)
