"""cup_tracker node: fovea detections -> /objects, the hardware twin of sim_node.

Inputs
  /{side}_eye/detections         vision_msgs/Detection2DArray in fovea pixels
  /{side}_eye/fovea/camera_info  intrinsics of that image
  /joint_states                  eye angles (projection) and speed (frame reliability)
Each detection's bottom-centre pixel is projected onto the table (z = slot_z in
base_link) with projection.point_on_plane and fed to cup_tracker.CupTracker.
Every step_period s it publishes one eyes_interfaces/ObjectStateArray on /objects with
the fields sim_node uses, so memory_node runs unchanged. `confidence` of a cup event
is the observed fraction of its path (1.0 for a seen swap).
"""
import math

import numpy as np
import rclpy
from eyes_ego import kinematics as kin
from eyes_ego.belief import blur_weight
from eyes_ego.world_config import from_node
from eyes_interfaces.msg import ObjectState, ObjectStateArray
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, JointState
from vision_msgs.msg import Detection2DArray

from .cup_tracker import CupTracker
from .projection import point_on_plane


class CupTrackerNode(Node):
    def __init__(self):
        super().__init__('cup_tracker')
        self.world = from_node(self)
        p = self.declare_parameter
        p('step_period', 1.5)
        p('blur_threshold', 1.5)                # rad/s, same as memory_node
        p('cup_classes', ['cup'])
        p('ball_classes', ['ball', 'sports ball'])
        p('swap_duration', 1.0)                 # s, nominal swap time for world model A
        g = self.get_parameter
        self.tracker = CupTracker(self.world.slots(), g('step_period').value,
                                  swap_duration=g('swap_duration').value)
        self.joints, self.speed, self.K = {}, 0.0, {}
        sides = ('left',) if self.world.eyes == 'left' else ('left', 'right')
        for s in sides:
            self.create_subscription(CameraInfo, f'/{s}_eye/fovea/camera_info',
                                     lambda m, s=s: self.K.__setitem__(s, np.reshape(m.k, (3, 3))), 5)
            self.create_subscription(Detection2DArray, f'/{s}_eye/detections',
                                     lambda m, s=s: self.on_detections(s, m), 10)
        self.create_subscription(JointState, 'joint_states', self.on_joints, 20)
        self.pub = self.create_publisher(ObjectStateArray, 'objects', 10)
        self.create_timer(g('step_period').value, self.tick)

    def on_joints(self, msg):
        self.joints = dict(zip(msg.name, msg.position))
        if msg.velocity:
            self.speed = math.sqrt(sum(v * v for v in msg.velocity))

    def on_detections(self, side, msg):
        K = self.K.get(side)
        if K is None or not self.joints or not K.any():
            return
        g = self.get_parameter
        cup_cls, ball_cls = set(g('cup_classes').value), set(g('ball_classes').value)
        z = self.world.slot_z
        cups, balls = [], []
        for d in msg.detections:
            if not d.results:
                continue
            name = d.results[0].hypothesis.class_id
            if name not in cup_cls | ball_cls:
                continue
            u = d.bbox.center.position.x
            v = d.bbox.center.position.y + d.bbox.size_y / 2  # bottom edge touches the table
            q = point_on_plane(side, u, v, K, self.joints, z)
            if q is not None:
                (cups if name in cup_cls else balls).append(q)
        pan, tilt = self.joints.get(f'{side}_eye_pan', 0.0), self.joints.get(f'{side}_eye_tilt', 0.0)
        w = self.world

        def in_frame(p):
            return kin.in_fov(kin.EYE_CENTERS[side], pan, tilt, np.array([p[0], p[1], z]),
                              w.view_hfov, w.view_vfov)
        t = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        self.tracker.update(t, cups, balls, blur_weight(self.speed, g('blur_threshold').value),
                            in_frame)

    def tick(self):
        msg = ObjectStateArray()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_link'
        S = self.world.slots()
        for e in self.tracker.step():
            if e['cls'] == 'ball':
                o = ObjectState(id=f"ball{e['slot']}", class_name='ball', slot=e['slot'],
                                prev_slot=-1, visible=True, confidence=1.0)
                pos = S[e['slot']]
            else:
                o = ObjectState(id=f"cup{e['id']}", class_name='cup', slot=int(e['slot']),
                                prev_slot=int(e['prev']), visible=True, moving=True,
                                confidence=float(e['fraction']))
                pos = (e['pos'][0], e['pos'][1], self.world.slot_z)
                o.velocity.x, o.velocity.y = (float(x) for x in e['vel'])
                if e['slot'] < 0:
                    self.get_logger().info(
                        f"partial swap from slot {e['prev']}: predicted partner {e['partner']}, "
                        f"observed {100 * e['fraction']:.0f}%, weight {e['weight']:.2f}")
            o.position.x, o.position.y, o.position.z = (float(x) for x in pos)
            msg.objects.append(o)
        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = CupTrackerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
