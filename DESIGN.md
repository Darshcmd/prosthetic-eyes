# Prosthetic Eyes — shared design decisions (v0.2, 2026-12-22)

Source of truth for CAD, ROS 2, BOM and docs. Change numbers here first.

## Concept
Two robotic eyeballs, each with a camera inside, each on its own 2-axis direct-drive gimbal.
Research platform for EGO (see `docs/EGO_Project_Brief_v3.pdf` summary below): an active eye with a
narrow view that must choose where to look, remember hidden objects, and predict their motion with a
small world model. Extra demo modes: track one chosen person through a crowd (re-identification +
occlusion memory), linked stereo gaze (vergence), independent gaze per eye.

## Mechanism (my own parametric design, inspired by Will Cogley / Ikkalebob dual eye mechanism)
- Per eye: pan servo fixed in base, shaft vertical, axis through eye center. It drives a U-fork.
  Tilt servo rides on the fork's outer arm, shaft horizontal, axis through eye center, drives eyeball
  through its horn. Opposite fork arm carries an M3 idler pin.
- Direct drive: servo angle = gaze angle (servo feedback reads gaze directly, no linkage calibration).
- No eyelids in v1 (lids would block the camera). Optional cosmetic lid later.
- Eyeball diameter: 46 mm, wall 2 mm, split into front shell (iris + pupil hole) and rear shell (camera
  mount + FFC exit slot).
- Interpupillary distance (IPD): 64 mm (center to center).
- Ranges: pan ±35°, tilt ±25° (mechanical limits; software limits ±30° / ±20°).
- Frame: one base plate holding both eyes, 4x M3 mounting holes, cable channels.
- Printing: FDM service, PLA or PETG, 0.2 mm layers, 0.2 mm clearance on sliding fits.

## Actuators
- 4x Feetech SCS0009 serial bus servo (6 V, 2.3 kg·cm stall, 10-bit position feedback, TTL half-duplex
  bus, ~USD 9–16 each). Same size class as SG90. MG996R rejected: too big/heavy, no feedback.
- Bus IDs: 1 = left_eye_pan, 2 = left_eye_tilt, 3 = right_eye_pan, 4 = right_eye_tilt.
- Bus adapter: USB-to-TTL bus servo adapter (Feetech URT-1 or Waveshare Bus Servo Adapter (A)) on
  Jetson USB, /dev/ttyUSB0 (udev symlink /dev/eye_servos), 1,000,000 baud default (verify in docs).
- Separate 5 V 5 A servo supply through a 5 A slow-blow fuse (see docs/hardware/WIRING.md), common ground with the adapter.
- Measured SCS0009 geometry (from pollen-robotics/AmazingHand scs0009.stl, mm, shaft axis origin):
  body 12.1 wide x 23.2 long x 21.44 tall; shaft 6.0 mm from one body end; round gear boss Ø12 x 3.8
  on top; spline Ø4 x 3.2 above boss, Ø2.5 horn screw; mounting tab 1.6 thick, top of tab 3.04 below
  body top face, tab length 32.5, tab holes Ø2.0 at 28.5 mm spacing.

## Cameras
- Compute: NVIDIA Jetson AGX Orin dev kit, JetPack 6.x (Ubuntu 22.04, L4T 36.x).
- ROS: ROS 2 Humble (ROS 1 Noetic is end-of-life since May 2025 and needs Ubuntu 20.04).
- Decision (v0.2, see docs/hardware/CAMERA_DECISION.md): **Waveshare OV9281 1MP Mono USB Camera (A)**
  (SKU 31671). Global shutter, 25 x 25 mm board, Ø2 holes on a 21 x 21 mm square, M7 lens 120°,
  1280x720 @ up to 120 fps MJPEG over USB 2.0 (UVC, no driver). The cable is the SH1.0 4-pin lead
  (5V, D-, D+, GND), which flexes better than an FFC. Narrow view = software fovea (centre crop); the
  crop FOV becomes an experiment variable. CAD profile `ov9281_usb` (default).
- Why not a Pi camera by default: the AGX Orin dev kit has no Pi 15/22-pin CSI port. The only adapter
  found is sold inside the Arducam B0472 kit (USD 179, 6x IMX219). Plan B, if colour or hardware stereo
  sync is needed: B0472 on JetPack 6.2 / L4T 36.4.3, using its IMX219 (Pi Camera v2 class) modules,
  CAD profile `pi_cam_v2`.
- Stream: /{left,right}_eye/image_raw at 1280x720, 60–120 fps. The crop is done in the perception node.

## ROS 2 interface (Humble, Python first, C++ later only if needed)
- Frames: base_link -> {left,right}_eye_pan_link -> {left,right}_eye_tilt_link -> {left,right}_camera_optical_frame
- Joints: left_eye_pan, left_eye_tilt, right_eye_pan, right_eye_tilt (radians, 0 = straight ahead,
  REP-103: x forward, y left, z up. pan = rotation about z, + = look left. tilt = rotation about y,
  + = look down (positive pitch). Keep this sign convention everywhere.
- Eye centers: left at y=+0.032, right at y=-0.032, x=0, z=0.06 above base_link (base plate top).
- Topics: /{left,right}_eye/image_raw, /{left,right}_eye/camera_info, /joint_states,
  /gaze/command (custom msg or sensor_msgs/JointState), /detections (vision_msgs/Detection2DArray),
  /belief (custom), /gaze/target.
- Nodes: camera (per eye), servo_driver (bus servos, publishes joint_states, accepts commands),
  detector (YOLO, TensorRT on Jetson; ultralytics fallback), tracker/memory (belief over object
  positions, container links), world_model (A: constant-velocity + containment physics; B: small GRU),
  gaze_planner (expected information gain), person_follow (re-ID mode), sim (fake eyes + cup game).

## EGO brief summary (from Darsh Soni, VIT Chennai, v3, 15 Dec 2026)
Research question: when an eye cannot see the whole scene, how much does a small world model improve
(a) memory of hidden objects and (b) choice of where to look? Pipeline: Eye -> Detector -> Memory ->
World model -> Gaze planner -> Eye. Test tasks: L1 3 cups 1 ball; L2 6 cups 2 balls half in view;
L3 ball rolls behind screen. Toy sim: info-gain + prediction 63.2% vs fixed 53.6% (3 in view, 70% pred).
Hardware per brief: narrow global-shutter camera, 2 servos with feedback, Jetson, microcontroller for
servos with separate supply, fixed overhead camera for ground truth.

## Folder layout
- `cad/` parametric build123d source + `cad/out/` STEP/STL + renders (owner: main session)
- `ros2_ws/` ROS 2 Humble workspace (owner: ROS agent)
- `docs/research/` research map (owner: research agent)
- `docs/hardware/` BOM, wiring, Jetson setup (owner: hardware agent)
- `docs/BUILD_GUIDE.md` final step-by-step guide (owner: main session, written last)
