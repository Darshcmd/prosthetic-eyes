#!/usr/bin/env bash
# Export a YOLO .pt to a TensorRT FP16 engine. Run ON THE JETSON: an engine is tied
# to the GPU, TensorRT version and JetPack release, so rebuild after any of them change.
#
#   scripts/export_yolo_trt.sh [model.pt] [imgsz] [engine|onnx]
#   scripts/export_yolo_trt.sh yolo11n.pt 640            # -> yolo11n.engine
#   scripts/export_yolo_trt.sh yolo11n.pt 640 onnx       # -> yolo11n.onnx (portable)
#
# The engine has a fixed input size: inference always runs at the export imgsz.
# Then: ros2 launch eyes_bringup robot.launch.py yolo_model:=$PWD/yolo11n.engine
# half=True is the older spelling of quantize=16; new Ultralytics maps it with a warning.
set -euo pipefail
MODEL=${1:-yolo11n.pt}
IMGSZ=${2:-640}
FORMAT=${3:-engine}
command -v yolo >/dev/null || { echo "pip install ultralytics first (see docs/hardware/DETECTOR.md)"; exit 1; }
if [ "$FORMAT" = engine ]; then
    yolo export model="$MODEL" format=engine half=True imgsz="$IMGSZ" device=0
else
    yolo export model="$MODEL" format=onnx imgsz="$IMGSZ" simplify=True
fi
ENGINE="${MODEL%.pt}.$FORMAT"
yolo predict model="$ENGINE" source=https://ultralytics.com/images/bus.jpg imgsz="$IMGSZ" save=False
