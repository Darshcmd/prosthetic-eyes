"""gaze_planner_node: decide where the eyes look and send /joint_commands.

strategy (param): ego (information gain with prediction), ig_no_pred, follow, scan, fixed.
gaze_mode (param): linked (both eyes verge on one 3D point), independent (each eye
its own slot), single (left eye only).
use_rate (param): rank views by information gain per unit time (saccade + dwell).

A /gaze/command (eyes_interfaces/GazeCommand, e.g. from person_follow_node or a
human) overrides the planner for `override_timeout` seconds.
"""
import numpy as np
import rclpy
from eyes_interfaces.msg import Belief, GazeCommand
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from sensor_msgs.msg import JointState

from . import gaze_planner as gp
from . import kinematics as kin
from .belief import JointSpace, entropy
from .world_config import from_node, joints_for_views


class GazePlannerNode(Node):
    def __init__(self):
        super().__init__('gaze_planner')
        self.world = from_node(self)
        p = self.declare_parameter
        p('strategy', 'ego')
        p('gaze_mode', 'linked')
        p('use_rate', True)
        p('servo_speed', 6.0)        # rad/s effective saccade speed for move-time estimates
        p('dwell', 0.3)              # s spent looking per step
        p('override_timeout', 1.0)
        p('seed', 0)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.space = JointSpace(self.world.n_slots, self.world.n_balls)
        self.candidates = joints_for_views(self.world, g('gaze_mode'))
        self.rng = np.random.default_rng(g('seed'))
        self.step = 0
        self.joints = {n: 0.0 for n in kin.JOINTS}
        self.override = None
        self.pub_cmd = self.create_publisher(JointState, 'joint_commands', 10)
        self.pub_target = self.create_publisher(PointStamped, 'gaze/target', 10)
        self.create_subscription(Belief, 'belief', self.on_belief, 10)
        self.create_subscription(JointState, 'joint_states', self.on_joints, 20)
        self.create_subscription(GazeCommand, 'gaze/command', self.on_command, 10)
        self.create_timer(0.05, self.tick_override)

    def on_joints(self, msg):
        self.joints.update(zip(msg.name, msg.position))

    def send(self, joints):
        js = JointState()
        js.header.stamp = self.get_clock().now().to_msg()
        js.name = list(kin.JOINTS)
        js.position = [float(joints[n]) for n in kin.JOINTS]
        self.pub_cmd.publish(js)

    # --- manual / person-follow override -------------------------------------
    def on_command(self, msg):
        self.override = (self.get_clock().now(), msg)

    def tick_override(self):
        if self.override is None:
            return
        t, msg = self.override
        if (self.get_clock().now() - t).nanoseconds * 1e-9 > self.get_parameter(
                'override_timeout').value:
            self.override = None
            return
        if msg.use_fixation_point:
            p = [msg.fixation_point.x, msg.fixation_point.y, msg.fixation_point.z]
            j = kin.vergence(p)
            if msg.mode == GazeCommand.SINGLE:
                j['right_eye_pan'] = j['right_eye_tilt'] = 0.0
        else:
            j = {}
            j['left_eye_pan'], j['left_eye_tilt'] = kin.clamp_angles(msg.left_pan, msg.left_tilt)
            j['right_eye_pan'], j['right_eye_tilt'] = kin.clamp_angles(msg.right_pan,
                                                                       msg.right_tilt)
            if msg.mode == GazeCommand.LINKED_STEREO:
                j['right_eye_pan'], j['right_eye_tilt'] = j['left_eye_pan'], j['left_eye_tilt']
        self.send(j)

    # --- EGO planning ----------------------------------------------------------
    def on_belief(self, msg):
        if self.override is not None or not msg.joint:
            return
        w = self.world
        b = np.asarray(msg.joint, float)
        views = [v for _, v, _ in self.candidates]
        strategy = self.get_parameter('strategy').value
        rel = w.reliability if strategy == 'ego' else None
        if strategy == 'fixed':
            k = gp.choose_fixed(views)
        elif strategy == 'scan':
            k = gp.choose_scan(self.step, len(views))
        elif strategy == 'follow':
            k = gp.choose_follow(self.space.marginals(b), views, self.rng)
        elif self.get_parameter('use_rate').value:
            speed = self.get_parameter('servo_speed').value
            move = [max(abs(j[n] - self.joints.get(n, 0.0)) for n in kin.JOINTS) / speed
                    for j, _, _ in self.candidates]
            k = gp.choose_info_gain_rate(b, views, w.n_slots, w.p_swap, self.space.apply_swap,
                                         entropy, move, self.get_parameter('dwell').value, rel,
                                         self.rng, w.hint_model)
        else:
            k = gp.choose_info_gain(b, views, w.n_slots, w.p_swap, self.space.apply_swap,
                                    entropy, rel, self.rng, w.hint_model)
        self.step += 1
        joints, view, label = self.candidates[k]
        self.send(joints)
        tgt = PointStamped()
        tgt.header.stamp = self.get_clock().now().to_msg()
        tgt.header.frame_id = 'base_link'
        c = w.slots()[view].mean(axis=0)
        tgt.point.x, tgt.point.y, tgt.point.z = (float(x) for x in c)
        self.pub_target.publish(tgt)
        self.get_logger().debug(f'look {label} -> slots {view}')


def main(args=None):
    rclpy.init(args=args)
    node = GazePlannerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
