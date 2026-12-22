"""person_follow_node: keep both eyes on one chosen person in a crowd.

Subscribes the left eye's `image`, `camera_info` and `detections` (class 'person';
robot.launch.py wires them to /left_eye/fovea/*, so pixels and K match the crop) plus
/joint_states. On start it locks onto the person closest to the image centre (param
`select`: 'center' or 'largest'). Publishes GazeCommand on /gaze/command (LINKED_STEREO,
fixation at `assumed_distance` along the bearing); gaze_planner_node executes it.

Appearance (param `embed`, see reid.py): 'color_hist' (default; grey-level histogram only
on mono8 OV9281 images, a weak cue), 'osnet' (torchreid + `reid_weights` .pth) or 'onnx'
(onnxruntime + exported `reid_weights` .onnx, the Jetson path). Missing packages / weights
fall back to color_hist with a warning. `app_dist_max` < 0 uses the backend default
(0.25 Bhattacharyya, 0.35 cosine).
"""
import numpy as np
import rclpy
from cv_bridge import CvBridge
from eyes_interfaces.msg import GazeCommand
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image, JointState
from vision_msgs.msg import Detection2DArray

from . import kinematics as kin
from .person_follow import PersonFollower, compensate_ego_motion
from .reid import make_embedder


class PersonFollowNode(Node):
    def __init__(self):
        super().__init__('person_follow')
        p = self.declare_parameter
        p('select', 'center')
        p('assumed_distance', 2.0)
        p('class_id', 'person')
        p('embed', 'color_hist')
        p('reid_weights', '')
        p('reid_arch', 'osnet_x0_25')
        p('app_dist_max', -1.0)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.embed, dist_fn, app_max, kind = make_embedder(
            g('embed'), g('reid_weights'), g('reid_arch'), warn=self.get_logger().warn)
        if g('app_dist_max') >= 0:
            app_max = g('app_dist_max')
        self.get_logger().info(f'appearance: {kind}, app_dist_max {app_max}')
        self.follower = PersonFollower(app_dist_max=app_max, dist_fn=dist_fn)
        self.bridge = CvBridge()
        self.image = None
        self.K = None
        self.joints = {n: 0.0 for n in kin.JOINTS}
        self.prev_angles = None
        self.pub = self.create_publisher(GazeCommand, 'gaze/command', 10)
        self.create_subscription(Image, 'image', self.on_image, 2)
        self.create_subscription(CameraInfo, 'camera_info', self.on_info, 2)
        self.create_subscription(Detection2DArray, 'detections', self.on_dets, 5)
        self.create_subscription(JointState, 'joint_states', self.on_joints, 20)

    def on_image(self, msg):
        img = self.bridge.imgmsg_to_cv2(msg, 'passthrough')
        self.image = img if img.ndim == 3 else np.repeat(img[:, :, None], 3, axis=2)

    def on_info(self, msg):
        self.K = np.array(msg.k).reshape(3, 3)

    def on_joints(self, msg):
        self.joints.update(zip(msg.name, msg.position))

    def on_dets(self, msg):
        if self.image is None or self.K is None:
            return
        h, w = self.image.shape[:2]
        dets, crops = [], []
        for d in msg.detections:
            if not d.results or d.results[0].hypothesis.class_id != self.get_parameter(
                    'class_id').value:
                continue
            cx, cy = d.bbox.center.position.x, d.bbox.center.position.y
            x0, x1 = int(max(0, cx - d.bbox.size_x / 2)), int(min(w, cx + d.bbox.size_x / 2))
            y0, y1 = int(max(0, cy - d.bbox.size_y / 2)), int(min(h, cy + d.bbox.size_y / 2))
            if x1 <= x0 or y1 <= y0:
                continue
            crops.append(self.image[y0:y1, x0:x1])
            dets.append(((cx, cy), d.bbox.size_x * d.bbox.size_y))
        feats = self.embed(crops) if crops else []
        dets = [(c, f, a) for (c, a), f in zip(dets, feats)]
        if self.follower.pos is None:
            if not dets:
                return
            if self.get_parameter('select').value == 'largest':
                c, f, _ = max(dets, key=lambda t: t[2])
            else:
                c, f, _ = min(dets, key=lambda t: (t[0][0] - w / 2) ** 2 + (t[0][1] - h / 2) ** 2)
            self.follower.select(c, f)
        cur = (self.joints['left_eye_pan'], self.joints['left_eye_tilt'])
        if self.prev_angles is not None:
            compensate_ego_motion(self.follower, self.K, kin.EYE_CENTERS['left'], self.prev_angles,
                                  cur, self.get_parameter('assumed_distance').value)
        self.prev_angles = cur
        pos, _ = self.follower.update([(c, f) for c, f, _ in dets])
        if pos is None or not self.follower.active:
            return
        ray = kin.pixel_to_bearing(pos[0], pos[1], self.K, self.joints['left_eye_pan'],
                                   self.joints['left_eye_tilt'])
        origin = kin.camera_origin(kin.EYE_CENTERS['left'], self.joints['left_eye_pan'],
                                   self.joints['left_eye_tilt'])
        pt = origin + self.get_parameter('assumed_distance').value * ray
        cmd = GazeCommand(mode=GazeCommand.LINKED_STEREO, use_fixation_point=True,
                          source='person_follow')
        cmd.header = msg.header
        cmd.header.frame_id = 'base_link'
        cmd.fixation_point.x, cmd.fixation_point.y, cmd.fixation_point.z = (float(x) for x in pt)
        self.pub.publish(cmd)


def main(args=None):
    rclpy.init(args=args)
    node = PersonFollowNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
