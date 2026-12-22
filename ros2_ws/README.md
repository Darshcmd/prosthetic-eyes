# Prosthetic Eyes: ROS 2 Humble workspace

Two camera eyeballs on 2-axis bus-servo gimbals, Jetson AGX Orin, ROS 2 Humble.
`../DESIGN.md` (v0.2) holds the numbers: joints, IDs, frames, signs, geometry and the camera. This workspace follows it.

| Package | Type | What it does |
|---|---|---|
| `eyes_interfaces` | ament_cmake | `GazeCommand`, `Belief`, `ObjectBelief`, `ObjectState`, `ObjectStateArray` |
| `eyes_description` | ament_python | URDF/xacro: 46 mm eyes, IPD 64 mm, z 0.06 m, pan ±0.61, tilt ±0.44 rad, camera optical frames **10 mm** in front of the rotation centre (lens tip at 11.2 mm); `view.launch.py` (RViz + sliders) |
| `eyes_driver` | ament_python | Feetech SCS0009 protocol written in pure Python (`scs_protocol.py`), calibration (`servo_model.py`), `servo_driver` node with a `mock` mode |
| `eyes_camera` | ament_python | `eye_camera` node. Default: **Waveshare OV9281 1MP Mono USB Camera (A)**, UVC MJPEG 1280x720 up to 120 fps, published as **mono8**. Plan B: CSI IMX219 via `nvarguscamerasrc`. Also a video-file source |
| `eyes_perception` | ament_python | `fovea` node: a software fovea, the centre crop for `fov_deg` (default 40° horizontal), publishing `/{side}_eye/fovea/image_raw` + `fovea/camera_info`. `detector` node: YOLO if a model is given, otherwise grey-level blobs (mono) or colour blobs (bgr). `projection.py`: pixel + joints to a bearing, table point or stereo point. `cup_tracker` node: detections to `/objects` slot events on hardware |
| `eyes_ego` | ament_python | Research core. Pure numpy library: belief, world models A/B, IMM baseline, gaze planner, cup-game simulator, person follow. Nodes: `memory_node`, `gaze_planner_node`, `sim_node`, `person_follow_node` |
| `eyes_bringup` | ament_python | `sim.launch.py`, `robot.launch.py`, `config/world.yaml` (shared world and swap prior), `udev/99-eye-servos.rules`, `udev/99-eye-cameras.rules` |

Conventions (REP-103): x forward, y left, z up. Pan is about z, and + looks left. Tilt is about y, and + looks down.
Joints are `left_eye_pan`, `left_eye_tilt`, `right_eye_pan` and `right_eye_tilt`, with bus IDs 1-4. Angles are in radians and 0 is straight ahead.

## Build on the Jetson (JetPack 6.x = Ubuntu 22.04)

```bash
sudo apt update && sudo apt install -y software-properties-common curl
sudo add-apt-repository universe
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu jammy main" | sudo tee /etc/apt/sources.list.d/ros2.list
sudo apt update && sudo apt install -y ros-humble-ros-base ros-humble-rviz2 ros-humble-xacro \
  ros-humble-robot-state-publisher ros-humble-joint-state-publisher-gui ros-humble-vision-msgs \
  ros-humble-cv-bridge ros-humble-camera-calibration python3-colcon-common-extensions \
  python3-rosdep python3-serial v4l-utils
sudo rosdep init; rosdep update

cd ~/prosthetic-eyes/ros2_ws
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install
source install/setup.bash
colcon test && colcon test-result --verbose
```

Notes:
- `eye_camera` uses OpenCV with GStreamer. The JetPack apt OpenCV has it; `pip install opencv-python` does not and would shadow it.
  If the GStreamer pipeline fails, the node falls back to plain OpenCV `CAP_V4L2` with the MJPG FOURCC. That path decodes on the CPU and is slower at 120 fps.
- Check the camera modes with `v4l2-ctl -d /dev/left_eye_cam --list-formats-ext`. Expect MJPG 1280x720 at 120 fps.
- YOLO: `pip install ultralytics`, then `scripts/export_yolo_trt.sh yolo11n.pt` on the Orin. Pass `yolo_model:=yolo11n.engine`.
  Mono frames are copied to 3 channels. Measured on 179 COCO images: grey keeps 85-94% of yolo11n cup boxes and costs about 0.04 in person score. See [docs/hardware/DETECTOR.md](../docs/hardware/DETECTOR.md).
- Person re-ID (follow mode): OSNet x0_25 (MIT, Hugging Face `kaiyangzhou/osnet`). Export it once with `python -m eyes_ego.reid export osnet.pth osnet.onnx`, then pass `reid_embed:=onnx reid_weights:=osnet.onnx` (onnxruntime picks TensorRT, CUDA or CPU).
- PyTorch is only needed for world model B. Use NVIDIA's JetPack wheel.

## Cameras (DESIGN.md v0.2)

- **Default: OV9281 USB (UVC), global shutter, mono, 120° lens.**
  The Jetson pipeline is `v4l2src device=/dev/left_eye_cam ! image/jpeg,1280x720,120fps ! nvv4l2decoder mjpeg=1 ! nvvidconv ! GRAY8 ! appsink`.
  Use `jetson:=false` for `jpegdec` on a PC.
- **Stable device names.** Both cameras report identical IDs, so `udev/99-eye-cameras.rules` maps them by **USB port path** to `/dev/left_eye_cam` and `/dev/right_eye_cam`.
  Fill in the two `KERNELS` values as the rule file explains. Without udev, pass `/dev/v4l/by-path/...-video-index0` as `left_device`/`right_device`.
- **Software fovea = the brief's narrow view.** With a fisheye (`equidistant`) camera_info, `fovea` remaps the centre `fov_deg` (default 40°) to a true pinhole image and publishes zero distortion, so downstream nodes use plain K. With a pinhole camera_info it crops the centre and shifts the intrinsics. `fov_deg` is an experiment variable.
  The detectors run on the fovea. `world.yaml` `view_hfov` (0.698 rad = 40°) must equal `fov_deg`, so that the simulation's view matches the real one.
  At 40° with cups 0.60 m ahead and 0.12 m apart, about 3 of 6 cups are in view.
- **Plan B:** `camera_source:=argus camera_encoding:=bgr8` uses the IMX219 on CSI via `nvarguscamerasrc` (Arducam B0472 adapter).
- **Intrinsics.** Until you calibrate, `eye_camera` publishes the nominal fisheye model from the datasheet (f = 1.65 mm / 3 µm = 550 px, k = 0; `config/ov9281_nominal.yaml`).
  It uses the first file it finds: `~/.ros/camera_info/<side>_eye.yaml` (written by `calibrate_eye`), then `config/<side>_eye.yaml`, then the nominal file.

## Run

```bash
# Everything mocked (no hardware): mock servos + fake cup game + memory + planner
ros2 launch eyes_bringup sim.launch.py strategy:=ego gaze_mode:=linked rviz:=true
#   strategy: ego | ig_no_pred | follow | scan | fixed
#   gaze_mode: linked | independent | single ; the brief's one narrow eye: gaze_mode:=single eyes:=left
#   sim_node logs "game N: truth .. guess .. accuracy X%"

ros2 launch eyes_description view.launch.py          # URDF with joint sliders
ros2 run eyes_driver servo_driver --mock             # mock servos only

# Hardware
sudo cp src/eyes_bringup/udev/*.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger
ros2 launch eyes_bringup robot.launch.py                        # servos + OV9281 + fovea + detectors + cup tracker + memory + planner
ros2 launch eyes_bringup robot.launch.py fov_deg:=25            # narrower fovea (also set view_hfov in world.yaml)
ros2 launch eyes_bringup robot.launch.py follow_person:=true yolo_model:=yolo11n.engine reid_embed:=onnx reid_weights:=osnet.onnx
ros2 launch eyes_camera cameras.launch.py source:=file left_file:=l.mp4 right_file:=r.mp4   # offline

# Manual gaze: both eyes verge on a point 0.5 m ahead, 0.1 m left
ros2 topic pub --once /gaze/command eyes_interfaces/msg/GazeCommand \
  "{header: {frame_id: base_link}, mode: 0, use_fixation_point: true, fixation_point: {x: 0.5, y: 0.1, z: 0.06}}"

# Research scripts (no ROS needed)
python3 -m eyes_ego.cupgame --games 2000 --hint oracle    # strategy table
python3 -m eyes_ego.world_model_gru --epochs 15           # world model A vs B partner accuracy
```

## Calibration (do this before trusting any angle)

1. Power the servos from their own 5 V 5 A supply through a 5 A fuse. Join its ground to the adapter ground. Plug the adapter into the Orin.
2. Check the protocol on one servo at a time. `ScsBus('/dev/eye_servos').ping(1)` must return True.
   Next, `read_word(1, 0x38)` at a known horn angle must give a plausible value near 511 at the centre.
   A byte-swapped value means the endianness is wrong. If so, set `big_endian: false`.
   SCS is big-endian and STS is little-endian, but this is **unverified**.
3. Set the IDs. New servos come with ID 1. Connect **one servo at a time**, then run:
   `ros2 run eyes_driver scs_tool --port /dev/eye_servos set-id 1 <new>`.
   Use 1 = left pan, 2 = left tilt, 3 = right pan, 4 = right tilt. The tool unlocks the EPROM (register 48), writes the ID to register 5, then locks it again.
   `scs_tool scan` lists the IDs on the bus. `scs_tool center <id>` moves a servo to 511 before you fit its horn.
4. Start `servo_driver` with `config/calibration.yaml`. Send 0 to every joint.
   For each joint, set `offset` (in ticks) until the eye looks straight ahead. Use the image centre on a far target.
5. Send +0.3 rad to each pan joint. The eye must turn **left**; if it does not, set `direction: -1`.
   Send +0.3 rad to each tilt joint. The eye must turn **down**.
6. Measure the real limits by hand before setting `lower` and `upper`. The software defaults are ±0.52 / ±0.35 rad. The mechanical limits are ±0.61 / ±0.44 rad.
7. Calibrate the cameras (stop `eye_camera` first): `ros2 run eyes_camera calibrate_eye --side left`, then `--side right`.
   It fits the fisheye model, rejects a bad result and writes `~/.ros/camera_info/<side>_eye.yaml`. Board and steps: [docs/hardware/CALIBRATION.md](../docs/hardware/CALIBRATION.md).

## EGO design (what the code does)

- **Memory.** `belief.JointSpace` keeps an exact joint belief over the C(6,2)=15 placements of two identical balls.
  Marginals would lose the "not under the same cup" constraint and the correlations that partial swaps create.
  `SlotBelief` is the per-object version for distinguishable objects. It supports container links, seen swaps, unseen diffusion and tempered detection likelihoods.
- **Shared swap prior.** `p_swap`, the slot layout and the view live in one file, `eyes_bringup/config/world.yaml`. `sim_node`, `memory_node` and `gaze_planner_node` all read that file.
- **Observations per step.** There are three cases:
  - Both swapped cups are in view: the swap is seen exactly.
  - One cup is in view: it leaves, and world model A extrapolates its velocity to the partner slot.
  - Neither cup is in view: the belief spreads over the unseen pairs.
  For blurred frames (gaze speed above `blur_threshold`), the event posterior is mixed with the "nothing seen" posterior, using weight `blur_weight`.
- **Gaze planner.** It picks the view with the largest expected entropy reduction.
  The nodes rank by **gain per unit time**: the gain over looking at nothing, divided by (saccade + dwell).
  The baselines are fixed, scan and follow-most-probable.
- **World model A:** constant velocity, no interpenetration and containment (`world_model.py`).
  **World model B:** a GRU that predicts a cup's destination from the first 30% of the swap (`world_model_gru.py`, optional torch).
  **IMM baseline:** `IMMTracker`, a constant-velocity filter and a constant-position filter, mixed.
- **Cup tracker (hardware `/objects`).** `eyes_perception/cup_tracker.py` (pure Python) and `cup_tracker_node.py` replace `sim_node` on the robot.
  - Each cup or ball detection's bottom-centre pixel is projected onto the table (z = `slot_z`) with `projection.point_on_plane`.
  - Cups are identical, so there is no re-ID. Tracks use constant velocity, greedy nearest-neighbour matching inside a gate and an alpha-beta filter.
  - Frame reliability is `blur_weight(servo speed)`. Saccade frames (weight < 1) correct tracks with reduced gain, never start tracks and never count balls.
  - Every `step_period` it publishes one `/objects` message with sim_node's fields:
    - a track that rested at slot i and now rests at slot j gives `prev_slot=i, slot=j` (seen swap);
    - a moving track that leaves the view or stays occluded gives `prev_slot=i, slot=-1`, with `velocity` set so that memory_node's extrapolation lands on world model A's predicted partner;
    - a ball seen at a slot in 2 or more steady frames gives a `ball` object.
  - `confidence` of a cup event is the observed fraction of its path (1.0 for a seen swap). This is the variable that should explain the prediction gain (CONCEPT_REVIEW §2). The node logs it for each partial swap.
- **Person follow.** It combines appearance (OSNet re-ID embedding with cosine distance, or a colour histogram fallback) with a constant-velocity gate that coasts through occlusion.

## Results obtained on a Mac (real runs)

**Cup-game table.** 6 cups, 2 balls, 10 steps, 50% swap per step, uniform over 15 pairs. A game counts as correct when the MAP equals the truth.
The brief does not define its "70% prediction", so I ran two readings:
- *oracle*: with probability 0.7 the partner is known exactly; otherwise nothing is known.
- *noisy*: a guess is always given, and it is right 70% of the time.

20,000 games per cell, oracle, seed 1 (95% CI ±0.7). Brief values in brackets.

| Strategy | 3 view, no pred | 3 view, 70% | 2 view, 70% |
|---|---|---|---|
| Fixed gaze | 23.1 (23.8) | 43.0 (53.6) | 27.5 (42.0) |
| Scan | 19.5 (19.5) | 39.8 (52.1) | 24.7 (41.6) |
| Follow probable cups | 27.2 (27.9) | 55.2 (61.6) | 36.7 (48.2) |
| Info gain, no prediction | 29.5 (28.6) | 55.0 (61.6) | 37.2 (48.0) |
| Info gain + prediction (EGO) | 29.5 (28.6) | 55.3 (63.2) | 37.0 (52.5) |
| All visible | 100 | 100 | 100 |

The 2,000-game noisy-hint run is lower again: EGO scores 45.2 and 29.5 in the two 70% columns.

What this shows:
- **The no-prediction column reproduces the brief.**
- **The prediction columns do not reproduce it.** They come out 6-15 points lower under both readings, so the brief's simulation must use a different prediction model. Check the original script before quoting 63.2%.
- The memory gain from prediction holds: 29.5% becomes 55.3%.
- **The gaze gain from prediction does not appear here.** EGO equals info gain without prediction, and "follow probable cups" is within 0.1 points.
  That meets the brief's own stop condition ("report the memory result only") unless a better prediction model changes it.

**Measured prediction reliability** (instead of the assumed 70%). Synthetic minimum-jerk half-ellipse swaps; the predictor sees the first 30% of the motion.
- Model A (constant velocity): **50.1%** partner accuracy.
- Model B (GRU): **86.0%**.
- Chance is 20%.
These must be measured again on recorded real swaps.

**Full ROS node logic.** I ran sim_node, memory_node and gaze_planner_node on the Mac with stubbed rclpy, without servo dynamics. 400 games, oracle 0.7, 40° view, about 3 cups:
- Linked: fixed 41.5%, scan 37.2%, follow 56.0%, ig_no_pred 51.5%, EGO 52.0%.
- Single left eye: fixed 41.5%, follow 56.0%, EGO 53.5%.
- **Independent eyes: EGO 99.5%.** Two eyes on different slots see the whole row.
  Independent gaze therefore defeats the narrow-view premise. Use `single`/`eyes:=left` for the research test.

**Person follow** (synthetic: crossing person, look-alike, occluder, 5 seeds). Motion gate + appearance gives 0 wrong matches and re-acquires the target. Appearance alone gives 14 wrong matches.

## Verified vs unverified

Verified on the Mac (Python 3.11 venv, no ROS):
- pytest: eyes_driver 9, eyes_camera 12, eyes_perception 17, eyes_ego 41 (+3 that need the OSNet weights; they pass with them), all pass. Includes regression tests for the 4 code bugs found by the independent review (docs/REPORT.md §3).
- SCS packet encode/decode, checksum and sync write; calibration; mock servo dynamics.
- Belief, planner, gain-per-time, cup-game simulator, world model A, GRU training, IMM, kinematics/projection, fovea crop + intrinsics, mono/colour blobs, and person follow.
- xacro expands.
- Every `.py` file compiles and passes pyflakes.
- Node logic for sim, memory and planner runs with stubbed rclpy.

**Verified in a ROS 2 Humble container (ros:humble-ros-base, arm64, 2026-12-22):**
- rosdep install, `colcon build` (7/7), `colcon test` (83 tests, 0 failures, 3 skipped: they need the OSNet weights)
- `test_sim_launch.py` (launch_testing): 5 nodes up, `/joint_states` ≥ 40 Hz, a game completes (about 19 s)
- `fovea` node with a fisheye camera_info and `fov_deg:=25` from a launch file: publishes a 240x135 pinhole fovea, f = 541.3 px
- message generation, and the URDF via `check_urdf`
- `robot.launch.py` parses with the cup tracker; `cup_tracker` starts and publishes an empty `/objects` every `step_period` (no cameras)
- `sim.launch.py`: 5 nodes up, `/joint_states` at about 50 Hz, a simulated game completes

**Also verified in ros:jazzy-ros-base (2026-12-22):** the same build, 83 tests and the launch test, with no code changes.

**CI:** `.github/workflows/ci.yml` runs the pure-Python and CAD tests, plus `colcon build` + `colcon test` in Humble and Jazzy containers, on every push.

**Not run anywhere yet:**
- RViz.
- SCS0009 on real servos:
  - endianness;
  - the 0-1023 / 300° scale;
  - registers 0x28/0x2A/0x2E/0x38;
  - 1 Mbaud;
  - whether the adapter echoes TX;
  - the goal-speed unit.
- The udev IDs for the servo adapter (assumed CH340 1a86:7523 / CH343 1a86:55d3) and the camera port paths (placeholders).
- The OV9281 itself:
  - the MJPEG 1280x720@120 mode;
  - whether `nvv4l2decoder mjpeg=1 ! nvvidconv` can output GRAY8;
  - the real fisheye calibration (the tool is tested on synthetic boards only);
  - the 10 mm camera offset, which must match the CAD.
- YOLO TensorRT export and speed on the Orin; YOLO on real OV9281 frames (tested on grey-converted COCO photos only).
- OSNet on real video (tested on jittered crops of 6 people in 2 photos) and its TensorRT speed; person_follow_node on real video.
- The cup tracker on real cameras. Its logic is tested only on synthetic table points. Unverified:
  - table points from the bottom edge of a box at a grazing angle: the eyes are 0.06 m above the table, so a 1-pixel error moves the point by centimetres;
  - the gate (0.06 m), slot radius (0.04 m), filter gains, `swap_duration` (1.0 s) and `max_missed`;
  - whether the blob or YOLO detector finds cups and balls on mono images;
  - joint/image time alignment: the node uses the latest `/joint_states`, not the angles at exposure time;
  - lifted cups, hands over the cups, and swaps that span a step boundary (these are reported one step late).
- The blur threshold, swap timing and servo speed values are guesses. The tracker and memory_node share `blur_threshold`.

## Assumptions

- AGX Orin + JetPack 6 + Humble. ROS 1 is not supported.
- The camera optical centre is 10 mm ahead of the eye rotation centre, on the gaze axis.
- The table is at base_link z=0. Six cup slots are 0.60 m ahead, 0.12 m apart.
- Swaps are uniform over all pairs, with at most one per step. `hint_model: oracle` is the default reading of "70% prediction".
