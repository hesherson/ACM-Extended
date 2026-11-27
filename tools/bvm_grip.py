"""Hand grips for the Pocket BVM poses (B398), solved rather than set by hand.

The user's reference photos (2026-11-24) show what the hands do:
  mask hand  the E-C clamp. Thumb and index finger make a "C" round the mask's collar, the thumb on the nose part and
             the index finger on the chin part, pressing the cushion down; middle, ring and little finger make the
             "E" along the bony edge of the jaw, the little finger at its angle, lifting the jaw up into the mask.
  bag hand   round the bag's middle: palm on one side, fingers over and down the far side, thumb on the near side;
             the bag is pressed between them.

A grip is solved once per place (and for the bag hand at a few squeeze amounts): where the wrist is and how the hand
is turned (a small Nelder-Mead search), and inside that, for each finger, how much it bends at its three joints and
spreads at its knuckle (a grid search) so its tip comes to its target. The search keeps the palm and every finger out
of the face, the mask and the bag, keeps the wrist within what a wrist does, and the arm within its reach.

Frames: every point here is in the animation's model space (x: the provider's left, y: back, z: up).
"""
import math

import numpy as np

import build_litter_poses as L
import build_pocket_bvm as Pb

FINGERS = ("index", "middle", "ring", "pinky")
DIP_SHARE = 0.72          # the last joint bends with the middle one (one tendon works both)
IP_SHARE = 0.9            # the thumb's last joint with its middle one
# How far each joint may go (radians): knuckle bend (back is negative), spread, middle joint. The thumb is solved the
# same way as the fingers within a thumb's own range ("the thumbs look super hyper bent in some situations",
# 2026-11-24: it had been brought to its target with no limit at any joint).
LIMITS = {"finger": ((-0.45, 1.55), (-0.30, 0.30), (0.0, 1.80)),
          "thumb": ((-0.30, 0.85), (-0.60, 0.60), (0.0, 0.95))}
PAD = 0.0075              # a fingertip's pad lies this far from the bone's line
PALM = 0.014              # the palm's skin lies this far from the hand's bones, on the palm side
BACK = 0.011              # the back of the hand this far on the other side


def _rodrigues(v, k, th):
    """Turn vectors v (..., 3) about unit axis k by angles th (...)."""
    c, s = np.cos(th)[..., None], np.sin(th)[..., None]
    kv = np.cross(k, v)
    return v * c + kv * s + k * np.sum(v * k, axis=-1)[..., None] * (1 - c)


def rotvec(v):
    th = float(np.linalg.norm(v))
    return np.eye(3) if th < 1e-12 else L.spin(np.asarray(v) / th, th)


# ------------------------------------------------------------------ what the hand can't go into
class Ellipsoid:
    def __init__(self, centre, axes, radii):
        self.c = np.asarray(centre, float)
        self.M = np.asarray(axes, float)          # columns: the ellipsoid's axes
        self.r = np.asarray(radii, float)

    def depth(self, P, thick):
        d = (np.asarray(P) - self.c) @ self.M
        s = np.sqrt(np.sum((d / (self.r + thick)) ** 2, axis=-1))
        return np.clip(1 - s, 0, None) * (self.r.min() + thick)

    def surface_gap(self, P):
        d = (np.asarray(P) - self.c) @ self.M
        s = np.sqrt(np.sum((d / self.r) ** 2, axis=-1))
        return (s - 1) * self.r.min()


class Capsule:
    def __init__(self, a, b, r):
        self.a, self.b, self.r = np.asarray(a, float), np.asarray(b, float), r

    def depth(self, P, thick):
        P = np.asarray(P)
        ab = self.b - self.a
        t = np.clip(((P - self.a) @ ab) / (ab @ ab), 0, 1)
        d = np.linalg.norm(P - (self.a + t[..., None] * ab), axis=-1)
        return np.clip(self.r + thick - d, 0, None)


class Bag:
    """The bag's body round its axis (from the patient valve's end), pressed across `x` by q."""
    def __init__(self, port, axis, x, q):
        self.o, self.a, self.x, self.q = np.asarray(port, float), L.unit(axis), L.unit(x), q
        self.y = np.cross(self.a, self.x)

    def radii(self, s):
        """Across (x) and up (y) at s; across as pressed at its middle height (for the bag as an obstacle)."""
        r = Pb.bag_envelope(s)
        t = (s - Pb.BAG_Z0) / Pb.BAG_LEN
        return r - self.q * Pb.SQUEEZE * Pb.squeeze_dent(t, 1.0, 0.0), r

    def dent(self, s, theta):
        """How far the skin at (s, theta) is pressed in across, toward the axis (tools/build_pocket_bvm.py)."""
        t = (np.asarray(s, float) - Pb.BAG_Z0) / Pb.BAG_LEN
        return self.q * Pb.SQUEEZE * Pb.squeeze_dent(t, np.abs(np.cos(theta)), np.sin(theta))

    def depth(self, P, thick):
        d = np.asarray(P) - self.o
        s = d @ self.a
        rx, ry = self.radii(s)
        ex, ey = d @ self.x, d @ self.y
        k = np.sqrt((ex / (rx + thick)) ** 2 + (ey / (ry + thick)) ** 2)
        inside = (s > Pb.BAG_Z0 - 0.004) & (s < Pb.BAG_Z0 + Pb.BAG_LEN + 0.004)
        return np.where(inside, np.clip(1 - k, 0, None) * (np.minimum(rx, ry) + thick), 0.0)

    def gap(self, P):
        """How far outside the bag's skin P is (negative inside), roughly: for laying a hand on it."""
        d = np.asarray(P) - self.o
        s = d @ self.a
        sc = np.clip(s, Pb.BAG_Z0 + 0.01, Pb.BAG_Z0 + Pb.BAG_LEN - 0.01)
        rx, ry = self.radii(sc)
        k = np.sqrt(((d @ self.x) / rx) ** 2 + ((d @ self.y) / ry) ** 2)
        return (k - 1) * np.minimum(rx, ry) + np.abs(s - sc)

    def point(self, s, theta, off=0.0):
        """A point on the bag's skin: theta 0 on +x, pi/2 on +y; `off` beyond the skin."""
        r = Pb.bag_envelope(np.asarray(s, float))
        c = math.cos(theta)
        return (self.o + self.a * s + self.x * ((r + off) * c - np.sign(c) * self.dent(s, theta))
                + self.y * (r + off) * math.sin(theta))


def depth_all(obstacles, P, thick):
    if not obstacles:
        return np.zeros(np.asarray(P).shape[:-1])
    return sum(o.depth(P, thick) for o in obstacles)


# ------------------------------------------------------------------ targets
class Point:
    def __init__(self, p):
        self.p = np.asarray(p, float)

    def dist(self, X):
        return np.linalg.norm(X - self.p, axis=-1)


class Line:
    """Somewhere along a line of points (the jaw's edge, round the bag)."""
    def __init__(self, pts):
        self.P = np.asarray(pts, float)

    def dist(self, X):
        best = None
        for a, b in zip(self.P[:-1], self.P[1:]):
            ab = b - a
            t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1)
            d = np.linalg.norm(X - (a + t[..., None] * ab), axis=-1)
            best = d if best is None else np.minimum(best, d)
        return best


class Curl:
    """No target: the finger rests curled about (a1, ab, a2), out of everything (the ring and little fingers
    tucked in while the thumb, index and middle finger pinch)."""
    def __init__(self, a1, ab, a2):
        self.bend = (a1, ab, a2)

    def dist(self, X):
        return np.zeros(np.asarray(X).shape[:-1])


class Arc:
    """On a round stem: the points `r` from its axis (through `c` along `a`, for h0..h1 along it) that lie within
    `half` radians round it of the way `d` (square to the axis). A fingertip's place on a tube or a connector:
    anywhere on its side of it, not one point (B405)."""
    def __init__(self, c, a, d, r, half, h0, h1):
        self.c, self.a = np.asarray(c, float), L.unit(a)
        d = np.asarray(d, float)
        self.d = L.unit(d - (d @ self.a) * self.a)
        self.e = np.cross(self.a, self.d)
        self.r, self.half, self.h0, self.h1 = r, half, h0, h1

    def nearest(self, X):
        v = np.asarray(X, float) - self.c
        h = np.clip(v @ self.a, self.h0, self.h1)
        ang = np.clip(np.arctan2(v @ self.e, v @ self.d), -self.half, self.half)
        return (self.c + h[..., None] * self.a
                + self.r * (np.cos(ang)[..., None] * self.d + np.sin(ang)[..., None] * self.e))

    def dist(self, X):
        return np.linalg.norm(np.asarray(X, float) - self.nearest(X), axis=-1)


class BagPatch:
    """Anywhere on a stretch of the bag's skin (`off` beyond it): between two places along it and two ways round it
    (theta 0 on the bag's +x, pi/2 on its +y, increasing toward +y; t0 < t1 within one turn)."""
    def __init__(self, bag, s0, s1, t0, t1, off):
        self.b, self.s0, self.s1, self.t0, self.t1, self.off = bag, s0, s1, t0, t1, off

    def dist(self, X):
        b = self.b
        d = np.asarray(X) - b.o
        s = np.clip(d @ b.a, self.s0, self.s1)
        r = Pb.bag_envelope(s)
        th = np.arctan2(d @ b.y, d @ b.x)
        mid = 0.5 * (self.t0 + self.t1)
        th = mid + (th - mid + math.pi) % (2 * math.pi) - math.pi        # into the turn round the patch's middle
        th = np.clip(th, self.t0, self.t1)
        c = np.cos(th)
        P = (b.o + np.outer(s, b.a) + np.outer((r + self.off) * c - np.sign(c) * b.dent(s, th), b.x)
             + np.outer((r + self.off) * np.sin(th), b.y))
        return np.linalg.norm(d + b.o - P, axis=-1)


# ------------------------------------------------------------------ the hand in its bind pose
class Hand:
    def __init__(self, side):
        P = L.PIV
        self.side = side
        self.W0 = P[side + "hand"].copy()
        f = L.unit(P[side + "handmiddle1"] - self.W0)
        a = P[side + "handpinky1"] - P[side + "handindex1"]
        a = L.unit(a - (a @ f) * f)
        n = np.cross(f, a)
        if n[0] * (-1 if side == "left" else 1) < 0:
            n = -n
        self.f, self.a, self.n = f, a, n                          # fingers' way, across, the palm's facing
        self.fing = {}
        for nm in FINGERS:
            p0, p1, p2 = (P[side + "hand" + nm + str(k)] - self.W0 for k in (1, 2, 3))
            p3 = p2 + (p2 - p1) * 0.9
            k = L.unit(np.cross(L.unit(p1 - p0), n))
            self.fing[nm] = (np.array([p0, p1, p2, p3]), k)
        t = [P[side + "handthumb" + str(k)] - self.W0 for k in (1, 2, 3)]
        self.thumb = np.array(t + [t[2] + (t[2] - t[1]) * 0.9])
        self.fing["thumb"] = (self.thumb.copy(), L.unit(np.cross(L.unit(self.thumb[1] - self.thumb[0]), n)))
        mcp = np.array([self.fing[nm][0][0] for nm in FINGERS])
        heel = 0.15 * mcp.mean(0)
        # the palm: heel, middle and knuckle rows, each across the hand
        rows = []
        for u in (0.12, 0.5, 0.95):
            for v in (0.0, 0.33, 0.66, 1.0):
                rows.append(heel * (1 - u) + (mcp[0] * (1 - v) + mcp[3] * v) * u)
        self.palm = np.array(rows)
        self.palm_mid = 0.5 * (heel + mcp.mean(0)) + n * PALM
        # the ball of the palm, just behind the knuckles: what lies on a thing the fingers are wrapped round
        self.palm_ball = 0.22 * heel + 0.78 * mcp.mean(0) + n * PALM
        self.web = 0.5 * (self.thumb[1] + mcp[0])

    def finger(self, nm, a1, ab, a2):
        """Joint points (..., 4, 3) of a finger bent a1 at the knuckle, spread ab, a2 at the middle joint (the last
        joint follows), in the hand's bind frame."""
        (p0, p1, p2, p3), k = self.fing[nm]
        a1, ab, a2 = np.broadcast_arrays(np.asarray(a1, float), np.asarray(ab, float), np.asarray(a2, float))
        a3 = a2 * (IP_SHARE if nm == "thumb" else DIP_SHARE)
        n = self.n
        ks = _rodrigues(np.broadcast_to(k, a1.shape + (3,)), n, ab)
        v1 = _rodrigues(_rodrigues(np.broadcast_to(p1 - p0, a1.shape + (3,)), n, ab), ks, a1)
        v2 = _rodrigues(_rodrigues(np.broadcast_to(p2 - p1, a1.shape + (3,)), n, ab), ks, a1 + a2)
        v3 = _rodrigues(_rodrigues(np.broadcast_to(p3 - p2, a1.shape + (3,)), n, ab), ks, a1 + a2 + a3)
        q0 = np.broadcast_to(p0, a1.shape + (3,))
        q1 = q0 + v1
        q2 = q1 + v2
        q3 = q2 + v3
        return np.stack([q0, q1, q2, q3], axis=-2), ks


# ------------------------------------------------------------------ one grip
def _grid(n1, na, n2, kind="finger"):
    (l1, h1), (la, ha), (l2, h2) = LIMITS[kind]
    a1, ab, a2 = np.meshgrid(np.linspace(l1, h1, n1), np.linspace(la, ha, na), np.linspace(l2, h2, n2), indexing="ij")
    return a1.ravel(), ab.ravel(), a2.ravel()


COARSE = {k: _grid(10, 5, 9, k) for k in LIMITS}
FINE = {k: _grid(18, 7, 16, k) for k in LIMITS}


class Grip:
    """targets: {finger: (target, weight)}; thumb: (point, weight); obstacles: things the hand stays out of;
    palm: (point, weight) where the palm's middle should lie, or None; web: likewise the thumb's web."""
    def __init__(self, side, targets, thumb, obstacles, shoulder, upper, lower, hint, palm=None, web=None,
                 palm_up=None, finger_way=None, hug=None, palm_ball=None, keep_out=1.0):
        self.h = Hand(side)
        # keep_out: how much harder than usual the fingers are kept out of the obstacles (B405: reaching over the
        # mask's dome from beside him, the solve traded fingers 1-2 cm inside the dome for fingertips on target)
        self.keep_out = keep_out
        # hug: (bag, weight, off): the fingers' and the thumb's middle joints lie on the bag's skin (their bones `off`
        # from it), so the fingers are wrapped round it and not arched over it on their tips ("the fingers should be
        # wrapped around the balloon", 2026-11-25; "the fingers are still misplaced", 2026-11-26)
        # palm_ball: (point, weight): where the ball of the palm lies
        self.hug, self.palm_ball = hug, palm_ball
        # (way, weight): the fingers (wrist to the middle knuckle) point this way (B401: the bag hand's fingers forward)
        self.finger_way = finger_way
        self.side, self.targets, self.thumb = side, dict(targets), thumb
        # the thumb's tip to its point, solved within its range as the fingers are
        self.targets["thumb"] = (thumb[2] if len(thumb) > 2 else Point(thumb[0]), thumb[1])
        self.obs, self.S, self.l1, self.l2 = obstacles, np.asarray(shoulder, float), upper, lower
        self.hint, self.palm, self.web, self.palm_up = np.asarray(hint, float), palm, web, palm_up

    def to_world(self, W, R, X):
        return W + X @ R.T

    def fingers(self, W, R, fine=False):
        """Best bend for each finger with the hand at W, R: {name: (cost, a1, ab, a2)}."""
        out = {}
        for nm, (tgt, w) in self.targets.items():
            kind = "thumb" if nm == "thumb" else "finger"
            (l1, h1), (la, ha), (l2, h2) = LIMITS[kind]
            a1, ab, a2 = (FINE if fine else COARSE)[kind]
            for rnd in range(3 if fine else 1):
                pts, _ = self.h.finger(nm, a1, ab, a2)
                Wp = self.to_world(W, R, pts)
                tip = Wp[:, 3]
                if isinstance(tgt, Curl):
                    b1, bb, b2 = tgt.bend
                    c = 1e-3 * ((a1 - b1) ** 2 + (ab - bb) ** 2 + (a2 - b2) ** 2)
                else:
                    c = tgt.dist(tip) ** 2
                # the finger's bones and joints stay out of everything (the tip's pad may touch)
                samp = np.concatenate([Wp[:, 1:3], 0.5 * (Wp[:, :3] + Wp[:, 1:])], axis=1)
                c = c + 4.0 * self.keep_out * np.sum(depth_all(self.obs, samp, PAD) ** 2, axis=1)
                c = c + 2.0 * self.keep_out * depth_all(self.obs, tip, PAD * 0.6) ** 2
                if self.hug is not None and not isinstance(tgt, Curl):
                    bag, wh, off = self.hug
                    c = c + wh * np.sum(np.clip(bag.gap(Wp[:, 1:3]) - off, 0, None) ** 2, axis=1)
                c = c + 2e-5 * (a1 ** 2 + a2 ** 2) + 1e-4 * ab ** 2
                i = int(np.argmin(c))
                best = (float(c[i]), float(a1[i]), float(ab[i]), float(a2[i]))
                if not fine:
                    break
                step = (0.10, 0.05, 0.12) if rnd == 0 else (0.03, 0.015, 0.035)
                g1 = np.clip(best[1] + np.linspace(-1, 1, 9) * step[0] * 1.5, l1, h1)
                ga = np.clip(best[2] + np.linspace(-1, 1, 7) * step[1] * 1.5, la, ha)
                g2 = np.clip(best[3] + np.linspace(-1, 1, 9) * step[2] * 1.5, l2, h2)
                m1, ma, m2 = np.meshgrid(g1, ga, g2, indexing="ij")
                a1, ab, a2 = m1.ravel(), ma.ravel(), m2.ravel()
            out[nm] = (best[0] * w, best[1], best[2], best[3])
        return out

    def elbow(self, W):
        d = W - self.S
        dist = min(np.linalg.norm(d), self.l1 + self.l2 - 1e-4)
        n = L.unit(d)
        along = (self.l1 ** 2 - self.l2 ** 2 + dist ** 2) / (2 * dist)
        side = L.unit(self.hint - (self.hint @ n) * n)
        return self.S + along * n + math.sqrt(max(self.l1 ** 2 - along ** 2, 0)) * side

    def cost(self, x, R0, fine=False, parts=False):
        W, R = x[:3], rotvec(x[3:]) @ R0
        c = {}
        fs = self.fingers(W, R, fine)
        c["fingers"] = sum(v[0] for v in fs.values())
        # the palm and the back of the hand stay out of everything
        palm = self.to_world(W, R, self.h.palm + self.h.n * PALM)
        back = self.to_world(W, R, self.h.palm - self.h.n * BACK)
        c["palm_in"] = 6.0 * (np.sum(depth_all(self.obs, palm, 0.0) ** 2) + np.sum(depth_all(self.obs, back, 0.0) ** 2))
        if self.palm is not None:
            c["palm_at"] = self.palm[1] * float(np.sum((self.to_world(W, R, self.h.palm_mid) - self.palm[0]) ** 2))
        if self.palm_ball is not None:
            c["palm_ball"] = self.palm_ball[1] * float(np.sum((self.to_world(W, R, self.h.palm_ball) - self.palm_ball[0]) ** 2))
        if self.web is not None:
            c["web_at"] = self.web[1] * float(np.sum((self.to_world(W, R, self.h.web) - self.web[0]) ** 2))
        if self.palm_up is not None:
            c["palm_way"] = self.palm_up[1] * (1 - float((R @ self.h.n) @ L.unit(self.palm_up[0])))
        if self.finger_way is not None:
            c["finger_way"] = self.finger_way[1] * (1 - float((R @ self.h.f) @ L.unit(self.finger_way[0])))
        # the thumb can reach its target from its root, on the palm's side
        tp, tw = self.thumb[0], self.thumb[1]
        root = self.to_world(W, R, self.h.thumb[0])
        dt = np.linalg.norm(tp - root)
        c["thumb"] = tw * (max(0.0, dt - 0.085) ** 2 + max(0.0, 0.035 - dt) ** 2
                           + max(0.0, -((tp - root) @ (R @ self.h.n)) - 0.005) ** 2)
        # within the arm's reach; the wrist bends no more than a wrist does; the forearm turns no more than it does
        reach = np.linalg.norm(W - self.S)
        c["reach"] = 50.0 * max(0.0, reach - (self.l1 + self.l2 - 0.01)) ** 2 + 50.0 * max(0.0, 0.15 - reach) ** 2
        E = self.elbow(W)
        d = L.unit(W - E)
        f, n, a = R @ self.h.f, R @ self.h.n, R @ self.h.a
        flex = math.atan2(d @ n, d @ f)          # >0: the hand bent back (the forearm toward the palm's side)
        dev = math.atan2(d @ a, d @ f)
        c["wrist"] = 0.02 * (max(0.0, flex - math.radians(55)) ** 2 + max(0.0, -flex - math.radians(60)) ** 2
                             + 2 * max(0.0, abs(dev) - math.radians(22)) ** 2)
        u = L.unit(E - self.S)
        b = np.cross(u, d)
        if np.linalg.norm(b) > 1e-6:
            b = L.unit(b)
            neutral = -b if self.side == "right" else b
            npj = L.unit(n - (n @ d) * d)
            tw_ = math.acos(max(-1.0, min(1.0, npj @ neutral)))
            c["twist"] = 0.02 * max(0.0, tw_ - math.radians(95)) ** 2
        if parts:
            return c, fs
        return sum(c.values())

    def solve(self, W0, R0, restarts=(), iters=500):
        starts = [(np.asarray(W0, float), R0)] + list(restarts)
        best = None
        for Ws, Rs in starts:
            x0 = np.concatenate([Ws, np.zeros(3)])
            x, fx = nelder_mead(lambda x: self.cost(x, Rs), x0, (0.025, 0.025, 0.025, 0.3, 0.3, 0.3), iters)
            x, fx = nelder_mead(lambda x: self.cost(x, Rs), x, (0.008, 0.008, 0.008, 0.08, 0.08, 0.08), iters // 2)
            if best is None or fx < best[0]:
                best = (fx, x, Rs)
        fx, x, Rs = best
        W, R = x[:3], rotvec(x[3:]) @ Rs
        parts, fs = self.cost(x, Rs, fine=True, parts=True)
        return Solved(self, W, R, {k: v[1:] for k, v in fs.items()}, parts)


class Solved:
    def __init__(self, grip, W, R, bends, parts):
        self.grip, self.W, self.R, self.bends, self.parts = grip, W, R, bends, parts

    def tips(self):
        h = self.grip.h
        return {nm: self.grip.to_world(self.W, self.R, h.finger(nm, *b)[0][3]) for nm, b in self.bends.items()}

    def report(self):
        return {"cost": {k: round(float(v), 6) for k, v in self.parts.items()},
                "tip_miss_mm": {nm: round(float(self.grip.targets[nm][0].dist(t[None])[0]) * 1000, 1)
                                for nm, t in self.tips().items()}}


def blend_solved(a, b, s):
    """Between two solved grips of the same hand (for the bag hand between squeeze amounts)."""
    R = L.slerp(a.R, b.R, s)
    W = a.W * (1 - s) + b.W * s
    bends = {nm: tuple(x * (1 - s) + y * s for x, y in zip(a.bends[nm], b.bends[nm])) for nm in a.bends}
    return Solved(a.grip, W, R, bends, {})


def nelder_mead(f, x0, steps, iters):
    n = len(x0)
    pts = [np.array(x0, float)]
    for i in range(n):
        x = np.array(x0, float)
        x[i] += steps[i]
        pts.append(x)
    vals = [f(x) for x in pts]
    for _ in range(iters):
        order = np.argsort(vals)
        pts = [pts[i] for i in order]
        vals = [vals[i] for i in order]
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1])
        fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1])
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, len(pts)):
                    pts[i] = pts[0] + 0.5 * (pts[i] - pts[0])
                    vals[i] = f(pts[i])
        if abs(vals[-1] - vals[0]) < 1e-10 and np.max(np.abs(np.array(pts) - pts[0])) < 1e-5:
            break
    i = int(np.argmin(vals))
    return pts[i], vals[i]


# ------------------------------------------------------------------ putting a solved grip on a pose
def apply(p, solved, thumb_to, thumb_target=None):
    """Arm to the wrist, the hand turned, the fingers bent, the thumb to its target."""
    g = solved.grip
    side = g.side
    L.limb(p, side + "arm", side + "forearm", side + "hand", solved.W, g.hint)
    # turn the hand: the forearm's roll bone takes part of the turn about the forearm (as orient_hand does)
    wrist = L.joint(p, side + "hand")
    Rcur = p[side + "hand"][:3, :3]
    Rd = solved.R @ Rcur.T
    elbow = L.joint(p, side + "forearm")
    axis = L.unit(wrist - elbow)
    ref = L.unit(np.cross(axis, [0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.cross(axis, [1.0, 0.0, 0.0]))
    moved = Rd @ ref
    moved = moved - (moved @ axis) * axis
    if np.linalg.norm(moved) > 1e-6:
        moved = L.unit(moved)
        ang = math.atan2(np.cross(ref, moved) @ axis, ref @ moved)
        L.swing(p, side + "forearmroll", L.joint(p, side + "forearmroll"), L.spin(axis, ang * 0.6))
    wrist = L.joint(p, side + "hand")
    L.swing(p, side + "hand", wrist, solved.R @ p[side + "hand"][:3, :3].T)
    # the fingers from straight (as bound), then bent
    H = p[side + "hand"]
    for b in L.tree(side + "hand")[1:]:
        p[b] = H.copy()
    h = g.h
    for nm, (a1, ab, a2) in solved.bends.items():
        (p0, p1, p2, p3), k = h.fing[nm]
        n = solved.R @ h.n
        kw = L.spin(n, ab) @ (solved.R @ k)
        bones = [side + "hand" + nm + str(i) for i in (1, 2, 3)]
        L.swing(p, bones[0], L.joint(p, bones[0]), L.spin(kw, a1) @ L.spin(n, ab))
        L.swing(p, bones[1], L.joint(p, bones[1]), L.spin(kw, a2))
        L.swing(p, bones[2], L.joint(p, bones[2]), L.spin(kw, a2 * (IP_SHARE if nm == "thumb" else DIP_SHARE)))
