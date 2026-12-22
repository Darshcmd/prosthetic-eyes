"""Both eye cameras.

  ros2 launch eyes_camera cameras.launch.py                     # OV9281 USB (UVC MJPEG), mono8
  ros2 launch eyes_camera cameras.launch.py source:=argus encoding:=bgr8 fps:=60   # Plan B CSI IMX219
  ros2 launch eyes_camera cameras.launch.py source:=file left_file:=/path/l.mp4 right_file:=/path/r.mp4
Devices default to the udev names /dev/left_eye_cam and /dev/right_eye_cam.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration as LC
from launch_ros.actions import Node


def generate_launch_description():
    cfg = os.path.join(get_package_share_directory('eyes_camera'), 'config')
    args = [DeclareLaunchArgument('source', default_value='uvc'),
            DeclareLaunchArgument('fps', default_value='120'),
            DeclareLaunchArgument('encoding', default_value='mono8'),
            DeclareLaunchArgument('jetson', default_value='true')]
    nodes = []
    for side, sensor in (('left', 0), ('right', 1)):
        args += [DeclareLaunchArgument(f'{side}_device', default_value=f'/dev/{side}_eye_cam'),
                 DeclareLaunchArgument(f'{side}_file', default_value=''),
                 DeclareLaunchArgument(f'{side}_sensor_id', default_value=str(sensor))]
        nodes.append(Node(
            package='eyes_camera', executable='eye_camera', name=f'{side}_eye_camera',
            namespace=f'{side}_eye',
            parameters=[{
                'source': LC('source'), 'sensor_id': LC(f'{side}_sensor_id'),
                'device': LC(f'{side}_device'), 'file': LC(f'{side}_file'),
                'fps': LC('fps'), 'encoding': LC('encoding'), 'jetson': LC('jetson'),
                'frame_id': f'{side}_camera_optical_frame',
                'camera_info': os.path.join(cfg, f'{side}_eye.yaml'),
            }]))
    return LaunchDescription(args + nodes)
