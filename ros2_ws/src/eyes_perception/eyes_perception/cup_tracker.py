"""Cup tracker core (no ROS): table-plane cup/ball points -> one cup-game step of events.

Cups are identical, so there is no appearance re-ID. Each camera frame, cup points on
the table (base_link x, y) are matched to constant-velocity tracks by greedy nearest
neighbour inside a gate (<= 6 cups: greedy equals Hungarian in practice), and an
alpha-beta filter corrects them. The gains are scaled by the frame's reliability
weight (eyes_ego.belief.blur_weight of the servo speed): saccade frames (weight < 1)
move tracks less, never start tracks and never count ball sightings.

step() closes one cup-game step and returns events in sim_node's /objects format:
  cup  prev_slot=i, slot=j       the track rested at slot i and now rests at slot j (seen swap)
  cup  prev_slot=i, slot=-1, vel the track left slot i and was lost (left the view or
                                 occluded); vel is chosen so memory_node's
                                 slot_i + vel * step_period lands on world model A's
                                 predicted partner slot
  ball slot=k                    a ball was seen at slot k during the step
Every cup event carries `fraction`, the observed part of its path (1.0 for a seen swap),
and `weight`, the mean reliability of the frames that observed it.
"""
import numpy as np

from eyes_ego.world_model import predict_destination


class Track:
    def __init__(self, tid, p, t, slot):
        self.id = tid
        self.pos = p
        self.vel = np.zeros(2)
        self.t = t           # time of the last correction
        self.seen_t = t      # last time a camera covered the track
        self.start = slot    # slot it rested at when this step began (-1 unknown)
        self.moved_t = None  # time it left its start slot
        self.hist = [(t, p.copy())]
        self.weights = []
        self.missed = 0
        self.lost = False

    def predict(self, t):
        return self.pos + self.vel * (t - self.t)


class CupTracker:
    def __init__(self, slots, step_period=1.5, gate=0.06, slot_radius=0.04, v_still=0.05,
                 move_eps=0.02, swap_duration=1.0, max_missed=10, lost_time=0.2,
                 alpha=0.6, beta=0.3, min_ball_frames=2):
        self.slots = np.asarray(slots, float)[:, :2]
        self.step_period = step_period
        self.gate, self.slot_radius, self.v_still, self.move_eps = gate, slot_radius, v_still, move_eps
        self.swap_duration, self.max_missed, self.lost_time = swap_duration, max_missed, lost_time
        self.alpha, self.beta, self.min_ball_frames = alpha, beta, min_ball_frames
        self.tracks = []
        self.next_id = 0
        self.ball_hits = {}

    def slot_of(self, p):
        d = np.linalg.norm(self.slots - p[:2], axis=1)
        k = int(np.argmin(d))
        return k if d[k] <= self.slot_radius else -1

    def update(self, t, cups, balls=(), weight=1.0, in_frame=lambda p: True):
        """One camera frame. cups/balls: table points (x, y[, z]) in base_link.
        in_frame(p): whether this frame's camera covers table point p (x, y)."""
        cups = [np.asarray(c, float)[:2] for c in cups]
        live = [tr for tr in self.tracks if not tr.lost]
        pred = [tr.predict(t) for tr in live]
        pairs = sorted((float(np.linalg.norm(p - c)), a, b)
                       for a, p in enumerate(pred) for b, c in enumerate(cups))
        used_t, used_c = set(), set()
        for d, a, b in pairs:
            tr = live[a]
            if a in used_t or b in used_c or \
                    d > self.gate + np.linalg.norm(tr.vel) * (t - tr.t):
                continue
            used_t.add(a)
            used_c.add(b)
            self._correct(tr, pred[a], cups[b], t, weight)
        for a, tr in enumerate(live):
            if a in used_t:
                continue
            if in_frame(pred[a]):
                tr.seen_t = t
                tr.missed += 1
            if tr.missed > self.max_missed or t - tr.seen_t > self.lost_time:
                if tr.moved_t is not None:
                    tr.lost = True       # a moving cup vanished: partial swap
                else:
                    self.tracks.remove(tr)  # a resting cup went out of view or was lifted
        if weight < 1.0:
            return  # saccade frame: no new tracks, no ball sightings
        for b, c in enumerate(cups):
            if b not in used_c:
                self.tracks.append(Track(self.next_id, c, t, self.slot_of(c)))
                self.next_id += 1
        for k in {self.slot_of(np.asarray(p, float)) for p in balls} - {-1}:
            self.ball_hits[k] = self.ball_hits.get(k, 0) + 1

    def _correct(self, tr, pred, z, t, w):
        dt = max(t - tr.t, 1e-3)
        r = z - pred
        tr.pos = pred + self.alpha * w * r
        tr.vel = tr.vel + self.beta * w * r / dt
        tr.t = tr.seen_t = t
        tr.missed = 0
        tr.weights.append(w)
        tr.hist.append((t, tr.pos.copy()))
        if tr.moved_t is None and tr.start >= 0 and \
                np.linalg.norm(tr.pos - self.slots[tr.start]) > self.move_eps:
            tr.moved_t = t

    def _partial(self, tr):
        times = np.array([h[0] for h in tr.hist])
        path = np.array([h[1] for h in tr.hist])
        s = tr.start
        dt = (times[-1] - times[0]) / max(len(times) - 1, 1)
        remaining = max(0.0, self.swap_duration - (times[-1] - tr.moved_t))
        k = int(np.argmax(predict_destination(path, self.slots, s, max(dt, 1e-3), remaining)))
        span = np.linalg.norm(self.slots[k] - self.slots[s])
        frac = float(np.clip(np.linalg.norm(path[-1] - self.slots[s]) / span, 0.0, 1.0))
        vel = (self.slots[k] - self.slots[s]) / self.step_period
        return dict(cls='cup', id=tr.id, prev=s, slot=-1, pos=path[-1], vel=vel, partner=k,
                    fraction=frac, weight=float(np.mean(tr.weights or [0.0])))

    def step(self):
        """Close one cup-game step; returns the list of event dicts (see module doc)."""
        events = []
        for tr in list(self.tracks):
            if tr.lost:
                self.tracks.remove(tr)
                if tr.start >= 0:
                    events.append(self._partial(tr))
                continue
            if np.linalg.norm(tr.vel) > self.v_still:
                continue  # still moving: decide at a later step
            j = self.slot_of(tr.pos)
            if j < 0:
                continue
            if tr.start >= 0 and j != tr.start:
                events.append(dict(cls='cup', id=tr.id, prev=tr.start, slot=j, pos=self.slots[j],
                                   vel=np.zeros(2), partner=j, fraction=1.0,
                                   weight=float(np.mean(tr.weights or [0.0]))))
            tr.start, tr.moved_t, tr.hist, tr.weights = j, None, [(tr.t, tr.pos.copy())], []
        events.sort(key=lambda e: e['slot'] < 0)  # seen swaps first
        events += [dict(cls='ball', slot=k) for k, n in sorted(self.ball_hits.items())
                   if n >= self.min_ball_frames]
        self.ball_hits = {}
        return events
