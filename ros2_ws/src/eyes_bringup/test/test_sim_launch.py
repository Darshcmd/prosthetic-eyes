"""Launch test for sim.launch.py: the whole mocked loop comes up and plays a cup game.

Checks: the 5 nodes start, /joint_states (mock servo driver) arrives at >= 40 Hz, and
sim_node logs a finished game ("game 1: truth ... accuracy ...") in bounded time.
A game is 1 reveal + `steps` (10) steps of `step_period` (1.5 s), so ~16.5 s.
"""
import os
import time
import unittest

import launch
import launch_testing.actions
import launch_testing.asserts
import launch_testing.markers
import pytest
import rclpy
from ament_index_python.packages import get_package_share_directory
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from sensor_msgs.msg import JointState

NODES = {'robot_state_publisher', 'servo_driver', 'sim_node', 'memory_node', 'gaze_planner'}
GAME_TIMEOUT = 40.0  # s; first game ends ~16.5 s after sim_node starts


@pytest.mark.launch_test
@launch_testing.markers.keep_alive
def generate_test_description():
    sim = os.path.join(get_package_share_directory('eyes_bringup'), 'launch', 'sim.launch.py')
    return launch.LaunchDescription([
        SetEnvironmentVariable('PYTHONUNBUFFERED', '1'),
        SetEnvironmentVariable('RCUTILS_LOGGING_BUFFERED_STREAM', '0'),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(sim),
                                 launch_arguments={'rviz': 'false'}.items()),
        launch_testing.actions.ReadyToTest(),
    ])


class TestSim(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        rclpy.init()
        cls.node = rclpy.create_node('test_sim_launch')

    @classmethod
    def tearDownClass(cls):
        cls.node.destroy_node()
        rclpy.shutdown()

    def spin_for(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(self.node, timeout_sec=0.05)

    def test_1_nodes_start(self):
        end = time.monotonic() + 20.0
        names = set()
        while time.monotonic() < end:
            rclpy.spin_once(self.node, timeout_sec=0.2)
            names = set(self.node.get_node_names())
            if NODES <= names:
                break
        self.assertTrue(NODES <= names, f'missing nodes: {sorted(NODES - names)}')

    def test_2_joint_states_rate(self):
        stamps = []
        sub = self.node.create_subscription(
            JointState, 'joint_states', lambda m: stamps.append(time.monotonic()), 50)
        try:
            end = time.monotonic() + 15.0
            while not stamps and time.monotonic() < end:
                rclpy.spin_once(self.node, timeout_sec=0.1)
            self.assertTrue(stamps, 'no /joint_states received')
            stamps.clear()
            self.spin_for(3.0)
            hz = len(stamps) / 3.0
            self.assertGreaterEqual(hz, 40.0, f'/joint_states at {hz:.1f} Hz')
        finally:
            self.node.destroy_subscription(sub)

    def test_3_game_completes(self, proc_output):
        proc_output.assertWaitFor(expected_output='game 1: truth', timeout=GAME_TIMEOUT)


@launch_testing.post_shutdown_test()
class TestShutdown(unittest.TestCase):

    def test_exit_codes(self, proc_info):
        # SIGINT on shutdown: rclpy nodes exit 0, robot_state_publisher may give -2.
        launch_testing.asserts.assertExitCodes(proc_info, allowable_exit_codes=[0, -2, -15])
