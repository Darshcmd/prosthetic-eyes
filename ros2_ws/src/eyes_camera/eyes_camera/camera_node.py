"""One eye camera -> image_raw (mono8 by default) + camera_info.

source:
  uvc   (default) OV9281 USB camera, MJPEG via GStreamer (Jetson HW decode, or jpegdec
        with jetson:=false); falls back to plain OpenCV CAP_V4L2 + MJPG if GStreamer fails.
  argus Plan B CSI camera (IMX219) via nvarguscamerasrc.
  file  video file, looped, for offline work.
Use the stable udev names /dev/left_eye_cam and /dev/right_eye_cam (eyes_bringup/udev).

camera_info, first file found (adapted to the stream width x height):
  1. param calibration_file, default ~/.ros/camera_info/<camera_name>.yaml (calibrate_eye output)
  2. param camera_info (per-eye yaml, launch passes config/<side>_eye.yaml)
  3. config/ov9281_nominal.yaml (datasheet equidistant model)
camera_name defaults to the namespace (left_eye / right_eye).
"""
import os

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image

from .calibrate import default_output, resolve_camera_info
from .pipelines import argus_pipeline, uvc_mjpeg_pipeline


def nominal_yaml():
    try:
        from ament_index_python.packages import get_package_share_directory
        return os.path.join(get_package_share_directory('eyes_camera'), 'config',
                            'ov9281_nominal.yaml')
    except Exception:  # noqa: BLE001  (not installed: source tree)
        return os.path.join(os.path.dirname(__file__), '..', 'config', 'ov9281_nominal.yaml')


def open_uvc_fallback(device, width, height, fps):
    cap = cv2.VideoCapture(device, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, fps)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


class EyeCamera(Node):
    def __init__(self):
        super().__init__('eye_camera')
        p = self.declare_parameter
        p('source', 'uvc')
        p('device', '/dev/left_eye_cam')
        p('jetson', True)
        p('sensor_id', 0)
        p('file', '')
        p('width', 1280)
        p('height', 720)
        p('fps', 120)
        p('flip', 0)
        p('encoding', 'mono8')  # mono8 (OV9281) or bgr8
        p('frame_id', 'left_camera_optical_frame')
        p('camera_info', '')
        p('camera_name', '')
        p('calibration_file', '')
        g = lambda n: self.get_parameter(n).value  # noqa: E731

        src = g('source')
        self.mono = g('encoding') == 'mono8'
        w, h, fps = g('width'), g('height'), g('fps')
        if src in ('uvc', 'v4l2'):
            self.cap = cv2.VideoCapture(
                uvc_mjpeg_pipeline(g('device'), w, h, fps, g('jetson'), self.mono),
                cv2.CAP_GSTREAMER)
            if not self.cap.isOpened():
                self.get_logger().warn('GStreamer pipeline failed; using OpenCV V4L2 MJPG')
                self.cap = open_uvc_fallback(g('device'), w, h, fps)
        elif src == 'argus':
            self.cap = cv2.VideoCapture(argus_pipeline(g('sensor_id'), w, h, fps, g('flip'),
                                                       self.mono), cv2.CAP_GSTREAMER)
        elif src == 'file':
            self.cap = cv2.VideoCapture(g('file'))
        else:
            raise ValueError(f'unknown source {src}')
        if not self.cap.isOpened():
            raise RuntimeError(f'cannot open camera source {src}')

        self.frame_id = g('frame_id')
        self.info = CameraInfo()
        name = g('camera_name') or self.get_namespace().strip('/').split('/')[-1] or 'eye'
        calib = g('calibration_file') or default_output(name)
        ci, path, note = resolve_camera_info([calib, g('camera_info'), nominal_yaml()], w, h)
        if ci is None:
            self.get_logger().warn('no camera_info yaml found; publishing empty camera_info')
        else:
            self.info.width, self.info.height = ci['width'], ci['height']
            self.info.distortion_model = ci['distortion_model']
            self.info.d, self.info.k, self.info.r, self.info.p = ci['d'], ci['k'], ci['r'], ci['p']
            kind = ('CALIBRATED' if path == calib else
                    'per-eye file' if path == g('camera_info') else 'NOMINAL (uncalibrated)')
            self.get_logger().info(f'camera_info {kind} from {path} ({ci["distortion_model"]})'
                                   + (f'; {note}' if note else ''))
            if path != calib:
                self.get_logger().warn(f'no calibration at {calib}: run '
                                       f'`ros2 run eyes_camera calibrate_eye --side ...`')
        self.loop_file = src == 'file'
        self.bridge = CvBridge()
        self.pub_img = self.create_publisher(Image, 'image_raw', 5)
        self.pub_info = self.create_publisher(CameraInfo, 'camera_info', 5)
        self.create_timer(1.0 / fps, self.grab)

    def grab(self):
        ok, frame = self.cap.read()
        if not ok:
            if self.loop_file:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            return
        if self.mono and frame.ndim == 3:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        elif not self.mono and frame.ndim == 2:
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        img = self.bridge.cv2_to_imgmsg(frame, 'mono8' if self.mono else 'bgr8')
        img.header.stamp = self.get_clock().now().to_msg()
        img.header.frame_id = self.frame_id
        self.info.header = img.header
        self.pub_img.publish(img)
        self.pub_info.publish(self.info)


def main(args=None):
    rclpy.init(args=args)
    node = EyeCamera()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.cap.release()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
