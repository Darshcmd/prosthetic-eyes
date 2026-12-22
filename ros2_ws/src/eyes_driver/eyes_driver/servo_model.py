"""Angle <-> tick conversion with per-joint calibration, and a mock bus with
first-order servo dynamics so the stack runs without hardware. No ROS here."""
import math

import numpy as np

TICKS = 1024          # SCS0009: 0..1023
RANGE_RAD = math.radians(300.0)  # ~300 deg over full scale (verify on hardware)
CENTER = 511
RAD_PER_TICK = RANGE_RAD / (TICKS - 1)


class JointCal:
    """offset in ticks (added at the servo side), direction +1/-1, soft limits in rad."""

    def __init__(self, servo_id, offset=0, direction=1, lower=-0.52, upper=0.52):
        self.id = int(servo_id)
        self.offset = int(offset)
        self.direction = 1 if direction >= 0 else -1
        self.lower, self.upper = float(lower), float(upper)

    def to_ticks(self, angle):
        a = min(max(angle, self.lower), self.upper)
        t = CENTER + self.offset + self.direction * a / RAD_PER_TICK
        return int(round(min(max(t, 0), TICKS - 1)))

    def to_angle(self, ticks):
        return self.direction * (ticks - CENTER - self.offset) * RAD_PER_TICK


class MockBus:
    """Simulated servos in tick space: first-order lag (time constant tau)
    plus a speed limit (default 0.1 s / 60 deg, the SCS0009 datasheet class)."""

    def __init__(self, ids, tau=0.03, sec_per_60deg=0.1):
        self.pos = {i: float(CENTER) for i in ids}
        self.goal = dict(self.pos)
        self.tau = tau
        self.max_tick_rate = math.radians(60.0) / sec_per_60deg / RAD_PER_TICK

    def sync_write_goals(self, goals):
        for i, g in goals.items():
            if i in self.goal:
                self.goal[i] = float(g)

    def step(self, dt):
        for i in self.pos:
            err = self.goal[i] - self.pos[i]
            move = err * (1 - math.exp(-dt / self.tau))
            lim = self.max_tick_rate * dt
            self.pos[i] += float(np.clip(move, -lim, lim))

    def read_positions(self):
        return {i: int(round(p)) for i, p in self.pos.items()}
