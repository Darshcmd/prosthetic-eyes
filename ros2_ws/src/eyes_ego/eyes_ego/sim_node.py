"""sim_node: fake cup-game world for the full ROS loop without cameras.

Every `step_period` s it runs one cup-game step (cupgame.sample_step) using the
slots currently in view of the eyes (from /joint_states, i.e. from the mock
servo driver), and publishes what the eyes saw on /objects. A game is `steps`
steps; at the start the balls are shown (all cups lifted), at the end the
memory's MAP guess (/belief) is scored and the running accuracy logged.
Fast eye motion (> blur_threshold rad/s) hides events with prob. blur_miss.
"""
import math

import numpy as np
import rclpy
from eyes_interfaces.msg import Belief, ObjectState, ObjectStateArray
from rclpy.node import Node
from sensor_msgs.msg import JointState

from .belief import JointSpace
from .cupgame import sample_step
from .world_config import from_node


class SimNode(Node):
    def __init__(self):
        super().__init__('sim_node')
        self.world = from_node(self)
        p = self.declare_parameter
        p('step_period', 1.5)
        p('steps', 10)
        p('seed', 0)
        p('blur_threshold', 1.5)
        p('blur_miss', 0.5)
        self.rng = np.random.default_rng(self.get_parameter('seed').value)
        self.space = JointSpace(self.world.n_slots, self.world.n_balls)
        self.joints = {}
        self.gaze_speed = 0.0
        self.belief = None
        self.t = 0
        self.games = self.wins = 0
        self.truth = None
        self.pub = self.create_publisher(ObjectStateArray, 'objects', 10)
        self.create_subscription(JointState, 'joint_states', self.on_joints, 20)
        self.create_subscription(Belief, 'belief', self.on_belief, 10)
        self.create_timer(self.get_parameter('step_period').value, self.tick)

    def on_joints(self, msg):
        self.joints = dict(zip(msg.name, msg.position))
        if msg.velocity:
            self.gaze_speed = math.sqrt(sum(v * v for v in msg.velocity))

    def on_belief(self, msg):
        if msg.joint:
            self.belief = np.asarray(msg.joint)

    def cup(self, slot, prev, vel=(0.0, 0.0)):
        p = self.world.slots()[slot if slot >= 0 else prev]
        o = ObjectState(id=f'cup{prev}', class_name='cup', slot=int(slot), prev_slot=int(prev),
                        visible=True, moving=True, confidence=1.0)
        o.position.x, o.position.y, o.position.z = (float(x) for x in p)
        o.velocity.x, o.velocity.y = float(vel[0]), float(vel[1])
        return o

    def tick(self):
        w = self.world
        msg = ObjectStateArray()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_link'
        if self.truth is None or self.t >= self.get_parameter('steps').value:
            if self.truth is not None and self.belief is not None:
                guess = list(self.space.states[int(np.argmax(self.belief))])
                self.games += 1
                self.wins += int(guess == self.truth)
                self.get_logger().info(
                    f'game {self.games}: truth {self.truth} guess {guess}  '
                    f'accuracy {100.0 * self.wins / self.games:.1f}%')
            self.truth = sorted(self.rng.choice(w.n_slots, w.n_balls, replace=False).tolist())
            self.t = 0
            for s in self.truth:  # reveal: all cups lifted
                msg.objects.append(ObjectState(id=f'ball{s}', class_name='ball', slot=int(s),
                                               prev_slot=-1, visible=True, confidence=1.0))
            self.pub.publish(msg)
            return
        view = w.slots_in_view(self.joints)
        self.truth, obs = sample_step(self.rng, self.truth, view, w.n_slots, w.p_swap,
                                      w.reliability, w.hint_model)
        self.t += 1
        if obs[0] != 'none' and self.gaze_speed > self.get_parameter('blur_threshold').value \
                and self.rng.random() < self.get_parameter('blur_miss').value:
            obs = ('none',)  # motion blur: the event is missed
        period = self.get_parameter('step_period').value
        S = w.slots()
        if obs[0] == 'full':
            i, j = obs[1], obs[2]
            msg.objects += [self.cup(j, i), self.cup(i, j)]
        elif obs[0] == 'partial':
            i, h = obs[1], obs[2]
            vel = (0.0, 0.0) if h is None else tuple((S[h, :2] - S[i, :2]) / period)
            msg.objects.append(self.cup(-1, i, vel))
        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = SimNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
