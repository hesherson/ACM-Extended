#!/usr/bin/env python3
"""B425: a 2D/3D model of how the wheeled carrier and a Talon II follow a rescuer (fn_dragLocal.sqf), and of how close
their parts come to his body.

mavis, 2026-12-08: "the character stands too close to the carrier resulting in them basically being inside of it".
This mirrors the per-frame steps of fn_dragLocal.sqf that place the carrier (the pull, B423) and the Talon taken at
its head end (pulled behind, or held ahead of him once he faces it: B425), and measures the smallest gap between the
parts of the carrier, the docked Talon and its casualty and a kitted rescuer's body through scripted walks and turns.
The SQF is the source of truth; tests (addons/acm_extended/tools/test_b425_carrier_litter.py) pin both to the same
numbers.

Axes: world x east, y north, z up; compass headings as the game's getDir (0 north, 90 east). The carrier's model axes
are the game's (x right, y toward the wheels, z up), from tools/build_wheeled_carrier.py (autocenter 0).

    python tools/carrier_pull_sim.py          prints the clearances of every scenario
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_wheeled_carrier as W                                              # noqa: E402

# ---- the carrier, in its own (game) axes -------------------------------------------------------------------------
TOW = np.array([0.0, -0.696])                 # handle_actions (memory), flattened: the point the drag pins
AXLE = np.array([0.0, W.AXLE_Z])              # the middle of axle_l0 / axle_r0
LENGTH = float(np.linalg.norm(TOW - AXLE))    # 1.096: the drag's _length and, for the carrier, its _axle
GRIP = (W.GRIP_X, -0.717, W.GRIP_Y)           # a grip's middle (WheelCarrier.hpp)
# Riding tilted back on its wheels, a part high on the frame lies nearer the wheels than the flat point the drag
# pins under it. Worked out from the pitch, a grip is 0.145 m in; measured in game (qa/b423-carrier) 0.164 m: the
# 0.019 m the model's centre adds is kept as a constant offset.
LEAN_BIAS = 0.164 - 0.1447

# ---- the Talon II docked in the clamps (fn_cartSeat.sqf: on rail_seat, 0.119 down, head toward the grips) ----
# With both shoe pairs on the open joints the seat is midway between the posts.
SEAT_Z = W.SEAT_Y - 0.119                     # the Talon's own origin in the carrier's axes (up)
SEAT_ALONG = W.SEAT_Z                         # ... and along the carrier (toward the wheels)
TALON_HANDLE = (0.2565, 1.068, 0.119)         # handle_hl/hr (talon_open.p3d memory), Talon axes: +y the head
TALON_TIP = 1.143                             # the handles' ends (the model's bounds)
TALON_HALF_W = 0.289
TALON_BED = 0.98                              # the bed ends here; the poles run on as the handles
DOCKED_HOLD = (0.0, SEAT_ALONG - TALON_HANDLE[1], SEAT_Z + TALON_HANDLE[2])    # between the head handles, in carrier axes


def pitch_of(lift):
    """How far the carrier tips back when its pinned point is lifted `lift` over the axle's ground (radians)."""
    return math.atan2(lift, LENGTH)


def lean_of(point, lift):
    """How much nearer the wheels than the pinned point a part of the carrier lies, horizontally (m), as the drag
    leans it back: the same quantity as WheelCarrier.hpp's acmeGripLean (positive: toward the wheels)."""
    th = pitch_of(lift)
    _, y, z = point
    along = (-y) * math.cos(th) - z * math.sin(th)             # toward the handles, from the model's origin
    return (-TOW[1]) - along + LEAN_BIAS


def heading(v):
    return math.degrees(math.atan2(v[0], v[1]))


def unit(deg):
    r = math.radians(deg)
    return np.array([math.sin(r), math.cos(r)])


class Carrier:
    """The pull (fn_dragLocal.sqf, the carrier's branch). `hold` is where his hand is behind his feet (acme_cartHold
    [0]), `lean` how far the held point lies toward the wheels from the pinned one ([2]), `fold` the most it may lie
    off straight behind him before its wheels are dragged round with him ([3], B425), `lift` how far its handle end
    is raised."""

    def __init__(self, feet, face, hold, lean, lift, fold=180.0):
        self.hold, self.lean, self.lift, self.fold = hold, lean, lift, fold
        back = -unit(face)
        self.tow = np.array(feet, float) + back * (hold - lean)
        self.rear = self.tow + back * LENGTH
        self.h = unit(face)
        self.skid = 0.0

    def step(self, feet, face):
        g = np.array(feet, float) - unit(face) * self.hold
        tow = g + self.h * self.lean
        h = tow - self.rear
        h = h / max(np.linalg.norm(h), 1e-3)
        tow = g + h * self.lean
        # B425: never folded further round than `fold` from straight behind him (his body would be in the frame);
        # past it the wheels are dragged round with him, about the grips
        off = (heading(h) - face + 540.0) % 360.0 - 180.0
        if abs(off) > self.fold:
            h = unit(face + math.copysign(self.fold, off))
            tow = g + h * self.lean
            self.skid += 1
        self.tow, self.h = tow, h
        self.rear = tow - h * LENGTH

    def pose(self):
        """Its origin and heading on the ground (model +y: toward the wheels)."""
        yaw = heading(-self.h)
        th = pitch_of(self.lift)
        # the model's origin lies 0.696 m (unpitched) from the pinned point toward the wheels
        origin = self.tow - self.h * (-TOW[1])
        return origin, yaw, th

    def world(self, pts):
        """Model points of the carrier (or of what is docked on it) to the world, tilted back as it rides."""
        origin, yaw, th = self.pose()
        out = []
        r = math.radians(yaw)
        ex, ey = np.array([math.cos(r), -math.sin(r)]), np.array([math.sin(r), math.cos(r)])
        z0 = self.lift * AXLE[1] / LENGTH            # the tilted floor line, under the model's origin
        for x, y, z in pts:
            along = y * math.cos(th) + z * math.sin(th) + LEAN_BIAS
            up = -y * math.sin(th) + z * math.cos(th) + z0
            xy = origin + ex * x + ey * along
            out.append((xy[0], xy[1], up))
        return np.array(out)


def segment(a, b, n=12):
    return [tuple(np.array(a) + (np.array(b) - np.array(a)) * t) for t in np.linspace(0, 1, n)]


def carrier_parts():
    """Sample points of the frame at the handle end (all that can come near him): the grips and their plugs, the
    rear legs and posts, the cross tube, the rails' near halves."""
    pts = []
    for s in (-1, 1):
        pts += segment((s * W.GRIP_X, W.REAR_Z - 0.004, W.GRIP_Y), (s * W.GRIP_X, W.HANDLE_Z - 0.007, W.GRIP_Y))
        pts += segment((s * W.RAIL, W.REAR_Z, 0.02), (s * W.RAIL, W.REAR_Z, W.POST_TOP))
        pts += segment((s * W.RAIL, W.REAR_Z, W.SEAT_Y), (s * W.RAIL, 0.0, W.SEAT_Y), 10)
    pts += segment((-W.RAIL, W.REAR_Z, W.CROSS_Y), (W.RAIL, W.REAR_Z, W.CROSS_Y))
    return pts


def talon_parts(casualty=True):
    """The docked Talon (carrier axes: its head toward the grips): handles, the bed's head end and sides, and a
    casualty's head and shoulders on it."""
    pts = []
    z = SEAT_Z + TALON_HANDLE[2]
    for s in (-1, 1):
        pts += segment((s * TALON_HANDLE[0], SEAT_ALONG - TALON_BED, z), (s * 0.26, SEAT_ALONG - TALON_TIP, z), 6)
        pts += segment((s * TALON_HALF_W, SEAT_ALONG - TALON_BED, SEAT_Z + 0.08), (s * TALON_HALF_W, SEAT_ALONG, SEAT_Z + 0.08), 10)
    pts += segment((-TALON_HALF_W, SEAT_ALONG - TALON_BED, SEAT_Z + 0.08), (TALON_HALF_W, SEAT_ALONG - TALON_BED, SEAT_Z + 0.08), 8)
    if casualty:
        # his head (on the Talon's head end) and shoulders, 0.12 m over the bed's top
        for x in (-0.22, 0.0, 0.22):
            pts += segment((x, SEAT_ALONG - 0.90, SEAT_Z + 0.27), (x, SEAT_ALONG - 0.50, SEAT_Z + 0.30), 5)
    return pts


# ---- a Talon II taken at one end (fn_dragLocal.sqf: the strap branch, and B425's "ahead") ---------------------
T_LENGTH = 2 * TALON_HANDLE[1]                # handles to handles: the drag's _length
T_AXLE = min(T_LENGTH, 1.0)                   # the short sled it comes into line as (_axle)
T_REACH = 0.38                                # acmeDragReach: the strap's reach, behind him
T_LIFT = 0.65                                 # acmeDragLift: the held end raised this far


class Litter:
    """The Talon taken at its head end. Pulled, it trails on the strap (_reach from his middle); once he faces it
    (within 65 degrees) it goes ahead: his hands `ahead` in front of his feet, the far end the pivot, turned toward his
    facing at no more than `rate` degrees a second, and walked forward never more than `max_off` off it. Turned on the
    spot faster than it comes round (50 degrees off), or facing away (past 110), it trails again, the handles going
    back at 1.5 m/s for 0.6 s."""

    def __init__(self, feet, face, ahead=0.45, rate=40.0, max_off=45.0, start_ahead=False):
        self.ahead, self.rate, self.max_off = ahead, rate, max_off
        d = unit(face) if start_ahead else -unit(face)
        self.tow = np.array(feet, float) + d * (ahead if start_ahead else T_REACH)
        self.h = -d                                   # from the far end toward the held one
        self.rear = self.tow - self.h * T_AXLE
        self.on, self.off_at, self.t = False, -1.0, 0.0
        self.max_seen_off = 0.0
        self.max_seen_off_walking = 0.0
        self.max_step = 0.0
        self.last = None

    def step(self, feet, face):
        self.t += DT
        before = self.tow.copy()
        velocity = (np.array(feet, float) - self.last) / DT if self.last is not None else np.zeros(2)
        self.last = np.array(feet, float)
        lies = heading(-self.h)
        toward = abs((face - lies + 540.0) % 360.0 - 180.0)
        if self.on:
            if toward > 110:
                self.on, self.off_at = False, self.t
        elif toward < 65:
            self.on = True
        h = self.h
        if self.on:
            w = np.array(feet, float) + unit(face) * self.ahead
            m = w - self.tow
            md = np.linalg.norm(m)
            if md > 1.5 * DT:
                w = self.tow + m / md * 1.5 * DT
            far = self.tow - h * T_LENGTH
            pivot = heading(far - w)
            err = (face - pivot + 540.0) % 360.0 - 180.0
            if abs(err) > 50:
                # turned on the spot faster than it comes round: he lets it swing, it trails again
                self.on, self.off_at = False, self.t
            else:
                psi = pivot + max(-self.rate * DT, min(self.rate * DT, err))
                off = (psi - face + 540.0) % 360.0 - 180.0
                onward = float(velocity @ unit(face))
                if onward > 0.3 and abs(off) > self.max_off:
                    psi = face + math.copysign(self.max_off, off)
                seen = abs((psi - face + 540.0) % 360.0 - 180.0)
                self.max_seen_off = max(self.max_seen_off, seen)
                if onward > 0.3:
                    self.max_seen_off_walking = max(self.max_seen_off_walking, seen)
                self.tow, h = w, -unit(psi)
        if not self.on:
            hand = np.array(feet, float)
            gap = np.linalg.norm(hand - self.tow)
            if gap > T_REACH:
                d = (hand - self.tow) / gap
                if h @ d < -0.8:
                    cross = h[0] * d[1] - h[1] * d[0]
                    turn = math.radians(110 * DT) * (1 if cross >= 0 else -1)
                    h = np.array([h[0] * math.cos(turn) - h[1] * math.sin(turn), h[0] * math.sin(turn) + h[1] * math.cos(turn)])
                else:
                    pull = min(gap - T_REACH, (1.5 if self.t - self.off_at < 0.6 else 6.0) * DT)
                    self.tow = self.tow + d * pull
                    h = self.tow - self.rear
                    h = h / max(np.linalg.norm(h), 1e-3)
        self.h = h
        self.rear = self.tow - h * T_AXLE
        self.max_step = max(self.max_step, float(np.linalg.norm(self.tow - before)))

    def corners(self):
        """The litter's outline on the ground: its near handle ends and far handle ends, [near-left, near-right,
        far-right, far-left] (the held point is the middle of the near handles)."""
        side = np.array([self.h[1], -self.h[0]])
        near = self.tow + self.h * (TALON_TIP - TALON_HANDLE[1])
        far = self.tow - self.h * (T_LENGTH + TALON_TIP - TALON_HANDLE[1])
        w = TALON_HALF_W
        return [near - side * w, near + side * w, far + side * w, far - side * w]

    def near_parts(self):
        """World points of its near end (handles, the bed's end, its corners), raised as he holds it."""
        side = np.array([self.h[1], -self.h[0]])
        out = []
        for along in (-(TALON_TIP - TALON_HANDLE[1]), 0.0, TALON_HANDLE[1] - TALON_BED, 0.25):
            for lat in (-TALON_HALF_W, -0.26, 0.0, 0.26, TALON_HALF_W):
                xy = self.tow - self.h * along + side * lat
                z = T_LIFT + TALON_HANDLE[2] - (along / T_LENGTH) * T_LIFT
                out.append((xy[0], xy[1], z))
        return out


# ---- B426: the pivot hold (fn_dragLocal.sqf), one movement for the carrier and a Talon held at its handles ----------
class Pivot:
    """B426 (mavis, 2026-12-09: "i want it to be like it was before where i could spin 360 but depending on the
    direction i am looking, it will still always pivot off the wheels and not physically turn the litter just because
    i spun around"). Steered as B424 pulled the carrier: u = unit(V - pivot), V = feet - facing * steer + u_was *
    steer_lean. Then rolled along u only (the pivot never slips sideways) so the held point lies `stand_off` from his
    feet along it, the roll keeping pace with his walk and easing the rest out with time constant `ease`.
    slide=False rolls it as B424 did instead (to V at the pivot's distance): the same path as Carrier with fold 180.
    `length`: pivot to the pinned point (the carrier's axle; a Talon's foot handles). `hold_lean`: how much nearer the
    pivot the held point is than the pinned one. For the carrier, .world() places its parts; for a Talon, .corners()
    and .near_parts()."""

    def __init__(self, feet, face, length, steer=0.364, steer_lean=0.164, hold_lean=0.164, stand_off=0.40,
                 ease=0.05, lift=0.26, slide=True, ahead=False, align=0.0):
        self.align = align
        self.length, self.steer, self.steer_lean, self.hold_lean = length, steer, steer_lean, hold_lean
        self.stand_off, self.ease, self.lift, self.slide = stand_off, ease, lift, slide
        d = unit(face) if ahead else -unit(face)                    # from his feet toward it
        held = np.array(feet, float) + d * stand_off
        self.h = -d                                                 # from the pivot toward the held end
        self.tow = held + self.h * hold_lean
        self.rear = self.tow - self.h * length
        self.last = np.array(feet, float)
        self.max_step = 0.0
        self.skid = 0

    def held(self):
        return self.tow - self.h * self.hold_lean

    def step(self, feet, face):
        feet = np.array(feet, float)
        vel = (feet - self.last) / DT
        self.last = feet
        before = self.tow.copy()
        v = feet - unit(face) * self.steer + self.h * self.steer_lean
        u = v - self.rear
        ul = np.linalg.norm(u)
        u = u / ul if ul > 0.05 else self.h
        if self.slide:
            want = float((feet - self.rear) @ u) - (self.length - self.hold_lean + self.stand_off)
            ff = float(vel @ u) * DT
            ff = min(max(ff, min(want, 0.0)), max(want, 0.0))
            roll = ff + (want - ff) * (1 - math.exp(-DT / self.ease))
            self.rear = self.rear + u * roll
            self.tow = self.rear + u * self.length
            if self.align > 0:
                # Pushed (he walks toward its pivot, facing it), it is turned toward the way he faces about the end he
                # holds, as far as he walks it (1/align radians per metre at right angles): its far end, on the ground,
                # is pushed round. Standing still nothing turns it; walking away it only trails.
                push, fwd, f = -float(vel @ u), -u, unit(face)
                gate = max(float(fwd @ f), 0.0)
                if push > 0 and gate > 0:
                    turn = (push * DT / self.align) * float(fwd[0] * f[1] - fwd[1] * f[0]) * gate
                    c, sn = math.cos(turn), math.sin(turn)
                    u = np.array([u[0] * c - u[1] * sn, u[0] * sn + u[1] * c])
                    self.rear = self.tow - u * self.length
        else:
            # B424 exactly: the pinned point back at his hand with the new heading, the axle its length behind
            self.tow = feet - unit(face) * self.steer + u * self.steer_lean
            self.rear = self.tow - u * self.length
        self.h = u
        self.max_step = max(self.max_step, float(np.linalg.norm(self.tow - before)))

    world = Carrier.world
    pose = Carrier.pose
    corners = Litter.corners
    near_parts = Litter.near_parts


def carrier_pivot(docked=False, **kw):
    cfg = dict(steer=0.2, steer_lean=0.0, hold_lean=(-0.317 if docked else 0.164), stand_off=(0.42 if docked else 0.40),
               lift=(0.10 if docked else 0.26))
    cfg.update(kw)
    return lambda feet, face: Pivot(feet, face, LENGTH, **cfg)


def talon_pivot(ahead=False, **kw):
    cfg = dict(steer=0.2, steer_lean=0.0, hold_lean=0.0, stand_off=0.45, lift=T_LIFT, ahead=ahead, align=0.6)
    cfg.update(kw)
    return lambda feet, face: Pivot(feet, face, T_LENGTH, **cfg)


def drive(factory, segments, start=(0.0, 0.0), face=0.0, look=None):
    """Walk segments [(speed along his facing, turn deg/s, seconds)]; `look(t)` adds a small look offset (degrees).
    Yields (t, feet, face, model)."""
    feet = np.array(start, float)
    m = factory(feet, face)
    t = 0.0
    for speed, turn, secs in segments:
        for _ in range(int(round(secs / DT))):
            t += DT
            face += turn * DT
            f = face + (look(t) if look else 0.0)
            feet = feet + unit(f) * speed * DT
            m.step(feet, f)
            yield t, feet.copy(), f, m


# ---- a kitted rescuer (his own axes: x right, y ahead, z up; feet at the origin) --------------------------------
BODY = [
    # (centre x, y, radius, z low, z high): vertical capsules
    (0.0, -0.02, 0.20, 0.85, 1.55),      # chest and shoulders (not the arms)
    (0.0, 0.0, 0.17, 0.70, 1.00),        # hips
]
PACK = (0.17, -0.12, -0.38, 0.95, 1.55)  # an assault pack: half width, front, back, z low, z high
LEGS = (0.22, 0.34, 0.12, 0.75)          # the legs' sweep while walking: half width, half stride at the feet and at
                                         # the top of the thighs (a leg swings from the hip), z high


def gap_to_body(p, feet, face):
    """How far a world point is outside his body (negative: inside)."""
    r = math.radians(face)
    d = np.array(p[:2]) - np.array(feet)
    x = d[0] * math.cos(r) - d[1] * math.sin(r)
    y = d[0] * math.sin(r) + d[1] * math.cos(r)
    z = p[2]
    best = 9.0
    for cx, cy, rad, lo, hi in BODY:
        if lo <= z <= hi:
            best = min(best, math.hypot(x - cx, y - cy) - rad)
        else:
            dz = lo - z if z < lo else z - hi
            best = min(best, math.hypot(max(math.hypot(x - cx, y - cy) - rad, 0), dz))
    hw, front, back, lo, hi = PACK
    dx = max(abs(x) - hw, 0)
    dy = max(back - y, y - front, 0)
    dz = max(lo - z, z - hi, 0)
    best = min(best, math.sqrt(dx * dx + dy * dy + dz * dz) if (dx or dy or dz) else -min(hw - abs(x), y - back, front - y))
    hw, foot, top, hi = LEGS
    zc = min(max(z, 0.0), hi)
    hs = foot + (top - foot) * zc / hi
    dx, dy, dz = max(abs(x) - hw, 0), max(abs(y) - hs, 0), max(-z, z - hi, 0)
    best = min(best, math.sqrt(dx * dx + dy * dy + dz * dz) if (dx or dy or dz) else -min(hw - abs(x), hs - abs(y)))
    return best


# ---- scripted walks ----------------------------------------------------------------------------------------------
DT = 1 / 60


def scenario(name):
    """[(feet speed m/s along his facing, turn deg/s, seconds)] like the qa rigs' segments."""
    return {
        "straight": [(1.2, 0, 4)],
        "turn-in-place-90": [(0, 60, 1.5), (0, 0, 1)],
        "turn-in-place-180": [(0, 90, 2), (0, 0, 1)],
        "flick-90": [(0, 600, 0.15), (0, 0, 1)],
        "walk-bend-90": [(1.2, 0, 1), (1.2, 45, 2), (1.2, 0, 2)],
        "u-turn": [(1.2, 0, 1), (0.8, 60, 3), (1.2, 0, 2)],
        "sidestep": [(0, 0, 0.5)],
    }[name]


def run(carrier_factory, name, start_face=0.0):
    feet, face = np.array([0.0, 0.0]), start_face
    c = carrier_factory(feet, face)
    hist = []
    for speed, turn, secs in scenario(name):
        for _ in range(int(round(secs / DT))):
            face += turn * DT
            feet = feet + unit(face) * speed * DT
            if name == "sidestep":
                feet = feet + unit(face + 90) * 1.0 * DT
            c.step(feet, face)
            hist.append((feet.copy(), face, c))
            yield feet.copy(), face, c


def min_gap(carrier_factory, name, parts):
    worst = 9.0
    for feet, face, c in run(carrier_factory, name):
        pts = c.world(parts)
        worst = min(worst, min(gap_to_body(p, feet, face) for p in pts))
    return worst


def litter_gap(name, start_ahead=True, **kw):
    worst = 9.0
    feet, face = np.array([0.0, 0.0]), 0.0
    lit = Litter(feet, face, start_ahead=start_ahead, **kw)
    for speed, turn, secs in scenario(name):
        for _ in range(int(round(secs / DT))):
            face += turn * DT
            feet = feet + unit(face) * speed * DT
            if name == "sidestep":
                feet = feet + unit(face + 90) * 1.0 * DT
            lit.step(feet, face)
            worst = min(worst, min(gap_to_body(p, feet, face) for p in lit.near_parts()))
    return worst, lit


def doorway(width=1.2, start=(0.9, -5.0), speed=1.0, turn_cap=90.0, **kw):
    """He walks the litter ahead of him through a doorway in a wall along y = 0 (x in +/- width/2), aiming his
    facing at a point 3 m past the door's middle. Returns (the most any part of the litter's outline lies outside
    the opening as it crosses the wall line, m; the litter)."""
    feet, face = np.array(start, float), 0.0
    lit = Litter(feet, face, start_ahead=True, **kw)
    worst = -9.0
    target = np.array([0.0, 3.0])
    for _ in range(int(12 / DT)):
        want = heading(target - feet)
        err = (want - face + 540.0) % 360.0 - 180.0
        face += max(-turn_cap * DT, min(turn_cap * DT, err))
        feet = feet + unit(face) * speed * DT
        lit.step(feet, face)
        c = lit.corners()
        for a, b in ((c[0], c[3]), (c[1], c[2])):           # the two long sides
            if (a[1] - 0.0) * (b[1] - 0.0) <= 0 and abs(b[1] - a[1]) > 1e-6:
                x = a[0] + (b[0] - a[0]) * (0.0 - a[1]) / (b[1] - a[1])
                worst = max(worst, abs(x) - width / 2)
        if feet[1] > 1.5:
            break
    return worst, lit


if __name__ == "__main__":
    for label, hold, lean, lift, fold, parts in (
        ("B424 empty", 0.364, 0.164, 0.26, 180, carrier_parts()),
        ("B424 docked (holds the carrier grips)", 0.364, 0.164, 0.26, 180, carrier_parts() + talon_parts()),
    ):
        for name in ("straight", "turn-in-place-90", "turn-in-place-180", "flick-90", "walk-bend-90", "u-turn", "sidestep"):
            g = min_gap(lambda f, a: Carrier(f, a, hold, lean, lift, fold), name, parts)
            print("%-40s %-18s %+.3f" % (label, name, g))
    for name in ("straight", "turn-in-place-90", "turn-in-place-180", "flick-90", "walk-bend-90", "u-turn", "sidestep"):
        for rate, lab in ((70, "Talon ahead, empty"), (40, "Talon ahead, casualty")):
            g, lit = litter_gap(name, rate=rate)
            print("%-40s %-18s %+.3f  (most off his facing %.0f, biggest handle step %.3f m)" % (lab, name, g, lit.max_seen_off, lit.max_step))
    for rate in (70, 40):
        w, lit = doorway(rate=rate)
        print("doorway 1.2 m, rate %d: most outside the opening %+.3f m" % (rate, w))
