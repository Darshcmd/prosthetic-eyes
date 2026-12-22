"""Detector node: image -> vision_msgs/Detection2DArray.

Uses ultralytics YOLO if installed and `model` is set (on Jetson export to TensorRT
for speed), else a blob detector: grey-level blobs for mono8 images (OV9281),
colour blobs for bgr8. Subscribes `image` (launch remaps it to <eye>/fovea/image_raw
or <eye>/image_raw), publishes `detections` in that image's pixel coordinates.
"""
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

from . import yolo_backend
from .color_blob import detect_color_blobs, detect_gray_blobs


class Detector(Node):
    def __init__(self):
        super().__init__('detector')
        self.declare_parameter('model', '')          # e.g. yolo11n.pt or yolo11n.engine
        self.declare_parameter('conf', 0.25)         # see docs/hardware/DETECTOR.md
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

    def on_image(self, msg):
        img = self.bridge.imgmsg_to_cv2(msg, 'passthrough')
        if self.yolo:
            dets = yolo_backend.run(self.yolo, img, self.get_parameter('conf').value,
                                    self.get_parameter('classes').value)
        else:
            dets = detect_gray_blobs(img) if img.ndim == 2 else detect_color_blobs(img)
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
