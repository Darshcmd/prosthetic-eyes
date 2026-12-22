"""Everything mocked: mock servos + URDF + fake cup-game world + memory + planner.

  ros2 launch eyes_bringup sim.launch.py strategy:=ego gaze_mode:=linked rviz:=true
strategy: ego | ig_no_pred | follow | scan | fixed
gaze_mode: linked | independent | single. For the brief's one-narrow-eye setting use
  gaze_mode:=single eyes:=left (only the left camera counts as seeing).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import Command, LaunchConfiguration as LC
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    world = os.path.join(get_package_share_directory('eyes_bringup'), 'config', 'world.yaml')
    xacro_file = os.path.join(get_package_share_directory('eyes_description'), 'urdf',
                              'eyes.urdf.xacro')
    desc = ParameterValue(Command(['xacro ', xacro_file]), value_type=str)
    return LaunchDescription([
        DeclareLaunchArgument('strategy', default_value='ego'),
        DeclareLaunchArgument('gaze_mode', default_value='linked'),
        DeclareLaunchArgument('seed', default_value='0'),
        DeclareLaunchArgument('rviz', default_value='false'),
        DeclareLaunchArgument('eyes', default_value='both'),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': desc}]),
        Node(package='eyes_driver', executable='servo_driver', parameters=[{'mock': True}]),
        Node(package='eyes_ego', executable='sim_node',
             parameters=[world, {'seed': LC('seed'), 'eyes': LC('eyes')}]),
        Node(package='eyes_ego', executable='memory_node', parameters=[world, {'eyes': LC('eyes')}]),
        Node(package='eyes_ego', executable='gaze_planner_node',
             parameters=[world, {'strategy': LC('strategy'), 'gaze_mode': LC('gaze_mode'),
                                 'seed': LC('seed'), 'eyes': LC('eyes')}]),
        Node(package='rviz2', executable='rviz2', condition=IfCondition(LC('rviz'))),
    ])
