# Detector (YOLO) — Prosthetic Eyes

Checked 2026-12-22 with Ultralytics 8.4.253 on a Mac CPU (Python 3.11). Nothing on this page has run on the Jetson yet.

## What runs

`eyes_perception/detector_node.py` runs Ultralytics YOLO when the `model` parameter is set. With no model, or without `ultralytics` installed, it falls back to grey/colour blobs. It keeps COCO classes `person`, `cup` and `sports ball`. The OV9281 gives mono8 frames. `yolo_backend.to_bgr` copies the grey channel into three channels, because the COCO models expect 3-channel input.

## Pick and export the model

- Use **yolo11n.pt**. On the tests below it beat yolov8n.pt on recall and on how well grey matched colour. It cost about 35 % more CPU time.
- Export on the Jetson AGX Orin itself. A TensorRT engine is tied to the GPU, TensorRT version and JetPack release.

```bash
pip install ultralytics                 # on JetPack 6/7 keep TensorRT 10.x, not 11
scripts/export_yolo_trt.sh yolo11n.pt 640        # -> yolo11n.engine (FP16)
scripts/export_yolo_trt.sh yolo11n.pt 640 onnx   # -> yolo11n.onnx (portable fallback)
ros2 launch eyes_bringup robot.launch.py yolo_model:=$PWD/yolo11n.engine
```

The engine has a fixed input size, so inference always runs at the export `imgsz`. With the nominal OV9281 fisheye intrinsics (f = 550 px at 1280x720) the 40° fovea is 384 x 216 px after `fovea_node` remaps it to a pinhole view (f ≈ 527 px). Exporting at `imgsz=320` should be faster with little loss, but this is not measured yet.

## Measured: does grey (mono) input hurt?

Images: Ultralytics `bus.jpg` and `zidane.jpg`, and 179 COCO val2017 images. COCO has no ground truth loaded here, so **colour detections are the reference**. "Grey keeps" is the share of colour boxes (IoU > 0.5) that grey also finds at the same threshold. The images were used only locally and are not in the repo.

| Model | Class | Colour boxes ≥ 0.25 / 0.4 / 0.5 | Grey boxes ≥ 0.25 / 0.4 / 0.5 | Grey keeps at 0.25 / 0.4 / 0.5 | Mean score colour → grey |
|---|---|---|---|---|---|
| yolov8n | person | 378 / 290 / 251 | 338 / 273 / 231 | 84 / 90 / 88 % | 0.62 → 0.56 |
| yolov8n | cup | 31 / 25 / 18 | 32 / 22 / 17 | 87 / 80 / 78 % | 0.57 → 0.56 |
| yolo11n | person | 354 / 295 / 247 | 338 / 278 / 252 | 90 / 91 / 94 % | 0.64 → 0.60 |
| yolo11n | cup | 34 / 26 / 21 | 38 / 28 / 22 | 94 / 85 / 90 % | 0.59 → 0.59 |

`sports ball` appeared only 2–5 times in total, which is too few to judge.

Sample images (yolo11n, scores ≥ 0.1):

| Image | Colour | Grey | Grey + fovea crop (40° of an assumed 120° view) |
|---|---|---|---|
| bus.jpg | person 0.89 0.88 0.86 0.62 | person 0.89 0.88 0.85 0.47 | person 0.60 (1 person in crop) |
| zidane.jpg | person 0.84 0.78 | person 0.86 0.57 | person 0.45 0.24 |

Scenes with several cups (yolo11n, cups ≥ 0.25):

| COCO image | Colour | Grey |
|---|---|---|
| 000000012576 | 0.90 0.80 0.59 0.48 0.37 | 0.90 0.90 0.80 0.41 0.35 |
| 000000017899 | 0.91 0.84 0.55 0.40 | 0.89 0.81 0.65 0.51 0.29 |
| 000000002431 | 0.65 0.54 0.44 | 0.65 0.62 0.53 |

**The fovea aimed at a cup.** Each colour-detected cup was cropped so the crop is 5.5 cup widths across, the size of an 8 cm cup at 0.6 m in a 40° fovea. The crop was then resized to 269 x 168, the fovea size under the earlier pinhole guess (f = 369.5); today's fovea is 384 x 216, so these crop numbers are on the pessimistic side. yolo11n on 10 cups scored 0.64 on the full colour image, 0.49 on the colour crop and 0.43 on the grey crop. At 0.25 the crop found 80 % (colour) and 70 % (grey). yolov8n on 12 cups found 42 % at 0.25 in both colour and grey.

CPU time (Mac, median over 179 images, letterboxed to 640): yolov8n 36 ms, yolo11n 49 ms per frame. Grey and fovea inputs cost the same as colour.

## Conclusions

- Grey costs little. Person scores drop about 0.04. Cup scores barely change, and grey finds as many cups as colour.
- The small fovea crop costs more than grey does. It lowers scores and loses context. This is mostly crop size, not colour.
- **Default `conf` = 0.25.** At 0.4, grey would lose 10–20 % of cups and about half of the fovea cups. The cup tracker accumulates hits over frames, which filters one-frame false positives. False positives were not measured here, because there was no ground truth. Raise `conf` if real frames show junk boxes.
- Still to check on the robot: the real OV9281 image (IR-sensitive, fisheye, small cups on a table), TensorRT FP16 accuracy and ms on the AGX Orin, and `imgsz` 320 against 640.

## Licence

Ultralytics (code and the YOLOv8/YOLO11 weights) is **AGPL-3.0**. Shipping it in a product or network service means releasing the whole source under AGPL, or buying an Ultralytics Enterprise licence. For a non-commercial research project with public code, AGPL is fine. The blob fallback has no such licence.
