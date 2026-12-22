"""Detector node: image -> vision_msgs/Detection2DArray.

Uses ultralytics YOLO if installed and `model` is set (on Jetson export to TensorRT
for speed), else a blob detector: grey-level blobs for mono8 images (OV9281),
colour blobs for bgr8. Subscribes `image` (launch remaps it to <eye>/fovea/image_raw
or <eye>/image_raw), publishes `detections` in that image's pixel coordinates.
"""
import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

from .color_blob import detect_color_blobs, detect_gray_blobs


class Detector(Node):
    def __init__(self):
        super().__init__('detector')
        self.declare_parameter('model', '')          # e.g. yolov8n.pt or yolov8n.engine
        self.declare_parameter('conf', 0.4)
        self.declare_parameter('classes', ['person', 'cup', 'sports ball'])
        self.yolo = None
        model = self.get_parameter('model').value
        if model:
            try:
                from ultralytics import YOLO
                self.yolo = YOLO(model)
                self.get_logger().info(f'YOLO model {model}')
            except Exception as e:  # noqa: BLE001
                self.get_logger().warn(f'YOLO unavailable ({e}); using colour blobs')
        self.bridge = CvBridge()
        self.pub = self.create_publisher(Detection2DArray, 'detections', 10)
        self.create_subscription(Image, 'image', self.on_image, 2)

    def run_yolo(self, bgr):
        keep = set(self.get_parameter('classes').value)
        res = self.yolo(bgr, conf=self.get_parameter('conf').value, verbose=False)[0]
        out = []
        for b in res.boxes:
            name = res.names[int(b.cls)]
            if keep and name not in keep:
                continue
            cx, cy, w, h = (float(x) for x in b.xywh[0])
            out.append((name, float(b.conf), cx, cy, w, h))
        return out

    def on_image(self, msg):
        img = self.bridge.imgmsg_to_cv2(msg, 'passthrough')
        mono = img.ndim == 2
        if self.yolo:
            dets = self.run_yolo(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if mono else img)
        else:
            dets = detect_gray_blobs(img) if mono else detect_color_blobs(img)
        arr = Detection2DArray(header=msg.header)
        for name, score, cx, cy, w, h in dets:
            d = Detection2D(header=msg.header)
            d.bbox.center.position.x, d.bbox.center.position.y = cx, cy
            d.bbox.size_x, d.bbox.size_y = w, h
            hyp = ObjectHypothesisWithPose()
            hyp.hypothesis.class_id, hyp.hypothesis.score = name, score
            d.results.append(hyp)
            arr.detections.append(d)
        self.pub.publish(arr)


def main(args=None):
    rclpy.init(args=args)
    node = Detector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
