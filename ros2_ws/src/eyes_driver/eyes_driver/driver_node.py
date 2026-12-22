"""Feetech SCS bus servo driver node.

Subscribes /joint_commands (sensor_msgs/JointState, positions in rad).
Publishes /joint_states at `rate` Hz.
`mock:=true` (or --mock) replaces the serial bus with simulated servos.
"""
import sys

import rclpy
import yaml
from rclpy.node import Node
from sensor_msgs.msg import JointState

from . import scs_protocol as scs
from .servo_model import JointCal, MockBus, RAD_PER_TICK

DEFAULT_IDS = {'left_eye_pan': 1, 'left_eye_tilt': 2, 'right_eye_pan': 3, 'right_eye_tilt': 4}


class ServoDriver(Node):
    def __init__(self, mock=False):
        super().__init__('servo_driver')
        self.declare_parameter('port', '/dev/eye_servos')
        self.declare_parameter('baud', 1_000_000)
        self.declare_parameter('rate', 50.0)
        self.declare_parameter('mock', mock)
        self.declare_parameter('calibration', '')
        self.declare_parameter('big_endian', True)   # SCS series; STS is little-endian
        self.declare_parameter('goal_speed', 0)      # 0 = max speed (verify unit on hardware)
        self.declare_parameter('mock_sec_per_60deg', 0.1)
        self.declare_parameter('mock_tau', 0.03)
        self.declare_parameter('reply_timeout', 0.005)  # s per read; silent servos are polled 1 tick in 25
        g = lambda n: self.get_parameter(n).value  # noqa: E731

        self.cal = self._load_cal(g('calibration'))
        ids = [c.id for c in self.cal.values()]
        self.dt = 1.0 / g('rate')
        self.mock = bool(g('mock'))
        if self.mock:
            self.bus = MockBus(ids, g('mock_tau'), g('mock_sec_per_60deg'))
            self.get_logger().info('mock servo bus')
        else:
            self.bus = scs.ScsBus(g('port'), g('baud'), timeout=g('reply_timeout'),
                                  big_endian=g('big_endian'))
            for name, c in self.cal.items():
                if not self.bus.ping(c.id):
                    self.get_logger().error(f'servo {c.id} ({name}) does not answer ping')
                self.bus.write_byte(c.id, scs.ADDR_TORQUE_ENABLE, 1)
                if g('goal_speed'):
                    self.bus.write_word(c.id, scs.ADDR_GOAL_SPEED, g('goal_speed'))
        self.last = {n: 0.0 for n in self.cal}
        self.fails = {c.id: 0 for c in self.cal.values()}
        self.ticks = 0
        self.pub = self.create_publisher(JointState, 'joint_states', 10)
        self.create_subscription(JointState, 'joint_commands', self.on_cmd, 10)
        self.create_timer(self.dt, self.tick)

    def _load_cal(self, path):
        data = {}
        if path:
            with open(path) as f:
                data = yaml.safe_load(f).get('joints', {})
        cal = {}
        for name, sid in DEFAULT_IDS.items():
            d = data.get(name, {})
            cal[name] = JointCal(d.get('id', sid), d.get('offset', 0), d.get('direction', 1),
                                 d.get('lower', -0.52 if 'pan' in name else -0.35),
                                 d.get('upper', 0.52 if 'pan' in name else 0.35))
        return cal

    def on_cmd(self, msg):
        goals = {}
        for name, pos in zip(msg.name, msg.position):
            if name in self.cal:
                goals[self.cal[name].id] = self.cal[name].to_ticks(pos)
        if not goals:
            return
        if self.mock:
            self.bus.sync_write_goals(goals)
        else:
            self.bus.sync_write_words(scs.ADDR_GOAL_POSITION, goals)

    def tick(self):
        if self.mock:
            self.bus.step(self.dt)
            ticks = self.bus.read_positions()
        else:
            self.ticks += 1
            ticks = {}
            for c in self.cal.values():
                if self.fails[c.id] >= 3 and self.ticks % 25:
                    continue  # silent servo: retry 2x per second, do not stall the loop
                t = self.bus.read_word(c.id, scs.ADDR_PRESENT_POSITION)
                if t is None:
                    self.fails[c.id] += 1
                    if self.fails[c.id] == 3:
                        self.get_logger().error(f'servo {c.id} stopped answering')
                else:
                    self.fails[c.id] = 0
                ticks[c.id] = t
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        for name, c in self.cal.items():
            t = ticks.get(c.id)
            if t is None:
                continue  # read failed this cycle
            a = c.to_angle(t)
            msg.name.append(name)
            msg.position.append(a)
            v = (a - self.last[name]) / self.dt
            msg.velocity.append(0.0 if abs(v) < RAD_PER_TICK / self.dt * 1.5 else v)
            self.last[name] = a
        self.pub.publish(msg)


def main(args=None):
    mock = '--mock' in sys.argv
    rclpy.init(args=[a for a in (args or sys.argv) if a != '--mock'])
    node = ServoDriver(mock=mock)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
