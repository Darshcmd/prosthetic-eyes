"""Shared world description for sim, memory and planner (no ROS).

All three nodes read the same parameters (eyes_bringup/config/world.yaml), so the
swap prior p_swap, the slot layout and the virtual field of view are identical
everywhere: the memory's model of the world is the simulator's world.
"""
from dataclasses import dataclass

import numpy as np

from . import kinematics as kin


@dataclass
class World:
    n_slots: int = 6
    n_balls: int = 2
    slot_x: float = 0.60        # m in front of base_link
    slot_spacing: float = 0.12  # m between cup centres along y
    slot_z: float = 0.0         # table height relative to base_link
    p_swap: float = 0.5         # shared swap prior: P(one swap per step)
    reliability: float = 0.7    # memory's belief in the world-model partner prediction
    hint_model: str = 'oracle'
    view_hfov: float = 0.698    # rad (40 deg) = software fovea fov_deg; ~3 of 6 cups in view
    view_vfov: float = 0.404    # rad, same crop at 16:9
    eyes: str = 'both'          # which cameras count as seeing: 'both' or 'left'

    def slots(self):
        ys = (np.arange(self.n_slots) - (self.n_slots - 1) / 2) * self.slot_spacing
        # slot 0 on the robot's left (+y)
        return np.stack([np.full(self.n_slots, self.slot_x), -ys, np.full(self.n_slots,
                                                                          self.slot_z)], 1)

    def slots_in_view(self, joints, sides=None):
        """Indices of slots seen by any of the given eyes for joint dict `joints`."""
        if sides is None:
            sides = ('left',) if self.eyes == 'left' else ('left', 'right')
        seen = set()
        for k, p in enumerate(self.slots()):
            for s in sides:
                if kin.in_fov(kin.EYE_CENTERS[s], joints.get(f'{s}_eye_pan', 0.0),
                              joints.get(f'{s}_eye_tilt', 0.0), p, self.view_hfov,
                              self.view_vfov):
                    seen.add(k)
        return sorted(seen)

    def nearest_slot(self, point):
        d = np.linalg.norm(self.slots()[:, :2] - np.asarray(point)[:2], axis=1)
        return int(np.argmin(d))


PARAM_NAMES = list(World.__dataclass_fields__)


def from_node(node):
    """Declare and read the World parameters on an rclpy node."""
    vals = {}
    for name, f in World.__dataclass_fields__.items():
        node.declare_parameter(name, f.default)
        vals[name] = node.get_parameter(name).value
    return World(**vals)


def joints_for_views(world, mode='linked'):
    """Candidate gaze joint settings and the slots each one sees.

    linked: both eyes verge on one slot. single: left eye on one slot, right eye
    straight ahead. independent: every (left slot, right slot) pair.
    Returns list of (joints dict, view slot list, label).
    """
    S = world.slots()
    out = []
    if mode == 'independent':
        for a in range(world.n_slots):
            for b in range(world.n_slots):
                j = {}
                for side, k in (('left', a), ('right', b)):
                    pan, tilt = kin.clamp_angles(*kin.angles_to_point(kin.EYE_CENTERS[side], S[k]))
                    j[f'{side}_eye_pan'], j[f'{side}_eye_tilt'] = pan, tilt
                out.append((j, world.slots_in_view(j), f'L{a}R{b}'))
        return out
    for k in range(world.n_slots):
        j = kin.vergence(S[k])
        sides = None
        if mode == 'single':
            j['right_eye_pan'] = j['right_eye_tilt'] = 0.0
            sides = ('left',)
        out.append((j, world.slots_in_view(j, sides), f'slot{k}'))
    return out
