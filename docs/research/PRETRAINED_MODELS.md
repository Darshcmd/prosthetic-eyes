# Pretrained models and official drawings

Checked 2026-12-22. Goal: things usable before the hardware arrives.

## Models

| Need | Pick | Source | License | Status |
|---|---|---|---|---|
| Detect cup, ball, person | Any COCO-trained detector. COCO class ids: 0 `person`, 32 `sports ball`, 41 `cup` | Ultralytics YOLO (`ultralytics/cfg/datasets/coco.yaml`) | AGPL-3.0 (the code and the weights) | Class ids read from the repo. Fine for a private or research build; for anything you ship closed, use a permissively licensed detector or buy the Ultralytics license |
| Run the detector fast on the Orin | Export to TensorRT (`.engine`) | Seeed wiki guide (tested on AGX Orin, JetPack 5.1.1); NVIDIA jetson-ai-lab | n/a | Guides exist. Not run here: needs the Jetson |
| Person re-ID (follow mode) | OSNet `osnet_x0_25` or `osnet_x1_0`, MSMT17 weights | Hugging Face `kaiyangzhou/osnet`; code: `KaiyangZhou/deep-person-reid` (Torchreid) | MIT (repo and HF card) | Files listed on HF. MSMT17 is a research dataset, so check its terms before any commercial use |
| Fine-tune on real cups | Roboflow Universe cup datasets (for example "cups detection", 1113 images, YOLOv8 format) | universe.roboflow.com | Per dataset, shown on each page | Found. Check each dataset's license before use |

Kaggle: no Kaggle Models entry was found for OSNet, a cup detector or the cup game. That is a search result, not proof that none exist.

In the code: the `detector` node runs any COCO YOLO model (`yolo_model:=yolo11n.engine`); measurements are in [../hardware/DETECTOR.md](../hardware/DETECTOR.md). The ball under a cup is handled by the belief in `eyes_ego`, not by the detector. `person_follow_node` uses OSNet through `eyes_ego/reid.py` (`reid_embed:=onnx`); on grey crops of 6 people the 0.35 cosine gate kept every same-person view and rejected 91% of different people.

## Official drawings

| Part | Drawing | Result |
|---|---|---|
| Feetech SCS0009 | Feetech SCS0009 spec sheet, p.6 | Body 23.3 x 12.1, height 21.45, boss top 25.25, spline 3.2 tall (20T, OD 3.95, M2 horn screw). Tabs 32.5 x 11 x 1.6, top 3.05 below the top face. Holes 2-Ø2 at 28.5 mm, 8.55 in front of the shaft. Shaft 5.95 from the front end. CAD updated to match |
| Waveshare OV9281 USB Camera (A) | `OV9281-1MP-USB-Camera-A-details-size.jpg` on the product page | Board 25 x 25 ±0.2, holes Ø2 on 21 x 21, PCB 1.6, 11.6 total, lens holder Ø9.1 / Ø8, lens Ø6.95, 120°. Matches the CAD. The product text says 105°, but the drawing and wiki say 120°; the CAD uses 120° |

Still not found, so still measure: the SCS0009 horn (`HORN_STACK`), the OV9281 back-side parts footprint, and the OV9281 lens holder block.
