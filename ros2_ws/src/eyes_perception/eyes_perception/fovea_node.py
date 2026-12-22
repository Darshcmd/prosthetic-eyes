"""fovea_node: <eye>/image_raw + camera_info -> <eye>/fovea/image_raw + fovea/camera_info.

Param fov_deg (default 40, horizontal) is an experiment variable: it sets how much
of the scene the "narrow eye" sees. Set it to 120 for the whole OV9281 view.
"""
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image

from .fovea import crop, crop_intrinsics, fovea_roi


class FoveaNode(Node):
    def __init__(self):
        super().__init__('fovea')
        self.declare_parameter('fov_deg', 40.0)
        self.bridge = CvBridge()
        self.info = None
        self.pub_img = self.create_publisher(Image, 'fovea/image_raw', 5)
        self.pub_info = self.create_publisher(CameraInfo, 'fovea/camera_info', 5)
        self.create_subscription(CameraInfo, 'camera_info', self.on_info, 5)
        self.create_subscription(Image, 'image_raw', self.on_image, 2)

    def on_info(self, msg):
        self.info = msg

    def on_image(self, msg):
        if self.info is None or not any(self.info.k):
            return
        img = self.bridge.imgmsg_to_cv2(msg, 'passthrough')
        h, w = img.shape[:2]
        roi = fovea_roi(w, h, self.info.k, self.get_parameter('fov_deg').value)
        out = self.bridge.cv2_to_imgmsg(crop(img, roi).copy(), msg.encoding)
        out.header = msg.header
        info = CameraInfo(header=msg.header, distortion_model=self.info.distortion_model)
        info.width, info.height = roi[2], roi[3]
        info.d, info.r = self.info.d, self.info.r
        info.k, info.p = crop_intrinsics(self.info.k, self.info.p, roi[0], roi[1])
        self.pub_img.publish(out)
        self.pub_info.publish(info)


def main(args=None):
    rclpy.init(args=args)
    node = FoveaNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
