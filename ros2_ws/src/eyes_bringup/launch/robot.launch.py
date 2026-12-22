"""Hardware: bus servos, both cameras, detectors, cup tracker, memory, planner (+ optional person follow).

  ros2 launch eyes_bringup robot.launch.py
  ros2 launch eyes_bringup robot.launch.py follow_person:=true yolo_model:=yolo11n.engine \
      reid_embed:=onnx reid_weights:=osnet_x0_25_msmt17.onnx
  ros2 launch eyes_bringup robot.launch.py camera_source:=argus camera_encoding:=bgr8   # Plan B CSI
  ros2 launch eyes_bringup robot.launch.py fov_deg:=25      # narrower software fovea
Cameras: OV9281 USB (mono8) on /dev/left_eye_cam, /dev/right_eye_cam. Detectors and person
follow run on /{side}_eye/fovea/image_raw (fov_deg horizontal; a fisheye camera_info is remapped
to a pinhole fovea, otherwise a centre crop).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration as LC
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory
    world = os.path.join(share('eyes_bringup'), 'config', 'world.yaml')
    cal = os.path.join(share('eyes_driver'), 'config', 'calibration.yaml')
    xacro_file = os.path.join(share('eyes_description'), 'urdf', 'eyes.urdf.xacro')
    desc = ParameterValue(Command(['xacro ', xacro_file]), value_type=str)
    perception = []
    for s in ('left', 'right'):
        perception += [
            Node(package='eyes_perception', executable='fovea', name=f'{s}_fovea',
                 namespace=f'{s}_eye',
                 parameters=[{'fov_deg': ParameterValue(LC('fov_deg'), value_type=float)}]),
            Node(package='eyes_perception', executable='detector', name=f'{s}_detector',
                 namespace=f'{s}_eye', parameters=[{'model': LC('yolo_model')}],
                 remappings=[('image', 'fovea/image_raw')]),
        ]
    return LaunchDescription([
        DeclareLaunchArgument('port', default_value='/dev/eye_servos'),
        DeclareLaunchArgument('calibration', default_value=cal),
        DeclareLaunchArgument('camera_source', default_value='uvc'),
        DeclareLaunchArgument('camera_encoding', default_value='mono8'),
        DeclareLaunchArgument('fov_deg', default_value='40.0'),
        DeclareLaunchArgument('yolo_model', default_value=''),
        DeclareLaunchArgument('strategy', default_value='ego'),
        DeclareLaunchArgument('gaze_mode', default_value='linked'),
        DeclareLaunchArgument('follow_person', default_value='false'),
        DeclareLaunchArgument('reid_embed', default_value='color_hist'),   # color_hist | osnet | onnx
        DeclareLaunchArgument('reid_weights', default_value=''),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': desc}]),
        Node(package='eyes_driver', executable='servo_driver',
             parameters=[{'port': LC('port'), 'calibration': LC('calibration')}]),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share('eyes_camera'), 'launch',
                                                       'cameras.launch.py')),
            launch_arguments={'source': LC('camera_source'),
                              'encoding': LC('camera_encoding')}.items()),
        *perception,
        # Cup tracker: fovea detections -> /objects slot events (hardware twin of sim_node)
        Node(package='eyes_perception', executable='cup_tracker', parameters=[world]),
        Node(package='eyes_ego', executable='memory_node', parameters=[world]),
        Node(package='eyes_ego', executable='gaze_planner_node',
             parameters=[world, {'strategy': LC('strategy'), 'gaze_mode': LC('gaze_mode')}]),
        Node(package='eyes_ego', executable='person_follow_node',
             condition=IfCondition(LC('follow_person')),
             parameters=[{'embed': LC('reid_embed'), 'reid_weights': LC('reid_weights')}],
             remappings=[('image', '/left_eye/fovea/image_raw'),
                         ('camera_info', '/left_eye/fovea/camera_info'),
                         ('detections', '/left_eye/detections')]),
    ])
