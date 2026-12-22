# Eye camera calibration (OV9281 fisheye)

Each OV9281 eye has a ~120 deg M7 lens. A pinhole model is wrong for it, so we calibrate the
OpenCV fisheye model. ROS calls it `equidistant` (k1..k4). Until you calibrate, `eye_camera`
publishes the nominal model: f = 1.65 mm / 3 um = 550 px, centred, k = 0
(`eyes_camera/config/ov9281_nominal.yaml`).

## 1. Board

- OpenCV checkerboard with **9 x 6 inner corners** (10 x 7 squares) and **25.0 mm squares**.
  The board is 250 x 175 mm, so it fits on A4 or Letter in landscape.
- Make one with OpenCV `doc/pattern_tools/gen_pattern.py -o board.svg --rows 7 --columns 10 --type checkerboard --square_size 25 --units mm`, or with any checkerboard generator using the same numbers.
- Print at **100 % scale** (no "fit to page"). Measure a square with a ruler. If it is not 25.0 mm, pass the real size with `--square 0.0248`.
- Glue it flat to rigid board (foam board, acrylic). A bent board gives a bad calibration.
- Keep a white margin of at least one square around the pattern.

## 2. Run (one command per eye)

Stop `eye_camera` first, because it holds the device. Then run:

```
ros2 run eyes_camera calibrate_eye --side left
ros2 run eyes_camera calibrate_eye --side right
```

- The tool opens `/dev/<side>_eye_cam` at 1280x720 and auto-captures 30 views. It takes a view only when the board is found and has moved from every earlier view.
- Move the board slowly, 0.2-0.5 m from the lens. Cover the centre, all four corners and all edges, near and far. Tilt the board 30-45 deg in different directions.
- Corners near the image edges set the fisheye distortion, so take many views there.
- Good light and short exposure: blurred corners raise the error.
- Views are saved to `~/.ros/camera_info/<side>_eye_views/`. To re-run without capturing:
  `calibrate_eye --side left --images '~/.ros/camera_info/left_eye_views/*.png'`.
- No display (SSH): add `--no-gui`.
- If you change the `eye_camera` resolution, calibrate at the same `--width/--height`.

## 3. Result and checks

On success, the tool writes `~/.ros/camera_info/<side>_eye.yaml`. This is the
camera_info_manager default location, and `eye_camera` loads it in preference to the nominal
model (log line `camera_info CALIBRATED from ...`).

It rejects the calibration (writes nothing, exit code 1) when any of these is true:

| Check | Limit |
|---|---|
| usable views | fewer than 15 |
| RMS reprojection error | more than 0.5 px |
| image coverage (8 x 5 cells holding a corner) | less than 70 % |
| largest board tilt | less than 20 deg |
| fx, fy | outside 0.7-1.4 x nominal (550 px at 1280 wide) |
| principal point | more than 10 % of the image size from the centre |

The printout tells you what to fix. Expected for a good run: RMS 0.1-0.4 px, fx and fy within
a few percent of 550, and cx, cy within a few tens of pixels of (640, 360).

Check the result by eye:

- Open `~/.ros/camera_info/<side>_eye_undistorted.png`: the board lines must be straight up to the edges.
- Run the stack and check that `ros2 topic echo /left_eye/camera_info --once` shows `distortion_model: equidistant` and your numbers.

`--force` writes a rejected calibration anyway. Use it only for debugging.

## Plan B (Pi Camera v2 / IMX219 over Argus)

This tool and the per-eye yaml files assume the OV9281 fisheye lens (`equidistant` model). The IMX219 v2 lens is a normal 62° lens, so `fovea_node` must not remap it as a fisheye. For Plan B, calibrate with the standard ROS pinhole tool (`ros2 run camera_calibration cameracalibrator`, `plumb_bob` model) and pass that file to `eye_camera` with the `calibration_file` parameter.
