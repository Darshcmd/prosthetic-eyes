"""memory_node: exact joint belief over where the hidden balls are.

Inputs
  /objects       eyes_interfaces/ObjectStateArray, one message per world step:
                 - class 'ball' visible with slot  -> balls revealed: reset belief
                 - class 'cup' prev_slot=i, slot=j -> swap i<->j seen
                 - class 'cup' prev_slot=i, slot=-1, velocity v -> cup left the view;
                   world model A extrapolates v to predict the partner (v = 0: no prediction)
                 - nothing                         -> unseen motion spreads the belief
  /joint_states  current gaze (which slots are in view) and gaze speed (blur weight)
Output
  /belief        eyes_interfaces/Belief (joint vector + per-slot ball occupancy)
"""
import math

import numpy as np
import rclpy
from eyes_interfaces.msg import Belief, ObjectBelief, ObjectStateArray
from geometry_msgs.msg import Point
from rclpy.node import Node
from sensor_msgs.msg import JointState

from . import gaze_planner as gp
from .belief import JointSpace, blur_weight, entropy
from .world_config import from_node


class MemoryNode(Node):
    def __init__(self):
        super().__init__('memory_node')
        self.world = from_node(self)
        self.declare_parameter('blur_threshold', 1.5)  # rad/s, tune on hardware
        self.declare_parameter('step_period', 1.5)
        self.space = JointSpace(self.world.n_slots, self.world.n_balls)
        self.b = np.full(len(self.space.states), 1.0 / len(self.space.states))
        self.joints = {}
        self.gaze_speed = 0.0
        self.pub = self.create_publisher(Belief, 'belief', 10)
        self.create_subscription(JointState, 'joint_states', self.on_joints, 20)
        self.create_subscription(ObjectStateArray, 'objects', self.on_objects, 10)

    def on_joints(self, msg):
        self.joints = dict(zip(msg.name, msg.position))
        if msg.velocity:
            self.gaze_speed = math.sqrt(sum(v * v for v in msg.velocity))

    def to_observation(self, msg):
        w = self.world
        for o in msg.objects:
            if o.class_name == 'cup' and o.prev_slot >= 0 and o.slot >= 0 and o.slot != o.prev_slot:
                return ('full', min(o.prev_slot, o.slot), max(o.prev_slot, o.slot))
        for o in msg.objects:
            if o.class_name == 'cup' and o.prev_slot >= 0 and o.slot < 0:
                v = np.array([o.velocity.x, o.velocity.y])
                if np.linalg.norm(v) < 1e-6:
                    return ('partial', o.prev_slot, None)
                # world model A: constant velocity over one step period
                start = w.slots()[o.prev_slot, :2]
                end = start + v * self.get_parameter('step_period').value
                return ('partial', o.prev_slot, w.nearest_slot(end))
        return ('none',)

    def on_objects(self, msg):
        w = self.world
        balls = [o.slot for o in msg.objects if o.class_name == 'ball' and o.visible and o.slot >= 0]
        view = w.slots_in_view(self.joints)
        weight = blur_weight(self.gaze_speed, self.get_parameter('blur_threshold').value)
        if len(balls) == w.n_balls:
            self.b = self.space.delta(balls)
        else:
            obs = self.to_observation(msg)
            args = (view, w.n_slots, w.p_swap, self.space.apply_swap, w.reliability, w.hint_model)
            post = gp.update(self.b, obs, *args)
            if obs[0] != 'none' and weight < 1.0:
                # blurred frame: trust the event only partly
                post = weight * post + (1 - weight) * gp.update(self.b, ('none',), *args)
            self.b = post
        self.publish(view, weight, msg.header)

    def publish(self, view, weight, header):
        w = self.world
        out = Belief(header=header)
        out.header.frame_id = 'base_link'
        out.slots = [Point(x=float(p[0]), y=float(p[1]), z=float(p[2])) for p in w.slots()]
        ob = ObjectBelief(object_id='balls')
        ob.probabilities = [float(x) for x in self.space.marginals(self.b)]
        ob.entropy_bits = float(entropy(self.b))
        out.objects = [ob]
        out.slots_in_view = [k in view for k in range(w.n_slots)]
        out.observation_weight = float(weight)
        out.n_hidden = w.n_balls
        out.joint = [float(x) for x in self.b]
        self.pub.publish(out)


def main(args=None):
    rclpy.init(args=args)
    node = MemoryNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
