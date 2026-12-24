#!/usr/bin/env python3
"""The animations of a provider giving breaths with the Pocket BVM: addons/acm_extended/animations/acme_bvm_*.rtm (B398).

Asked for on 2026-11-23: "make a Pocket BVM model and animation to match for the person doing breaths. we will also
need to have a matching animation that allows the person on CPR to reach over and do breaths ... a looping animation
for both the separate person and the CPR provider too ... the left hand should be making a C grip and the right hand
should be inflating the bag every 6s, over 1s. also the animation for the CPR provider should just make the right knee
stay in place and only move the left knee if they need to move over".

Three places:
  head   a provider of his own, kneeling behind the casualty's head and facing his feet (both knees down, sitting
         a little back, less so the lower the face): the left hand holds the mask with the E-C clamp, the right hand
         round the bag's middle.
  side   the CPR provider where he does compressions (fnc_cprSpot): the right knee stays where it is, the left knee
         moves toward the head, the trunk turns toward the head and leans over; the hand nearer the head bags, the
         other reaches over the face and holds the mask, its fingers taking the chin and the far side of the jaw.
  prone  lying behind the head on the elbows, the grips as at the head.

The grips (2026-11-24, from the user's reference photos) are solved, not set: tools/bvm_grip.py finds where each
hand is and how each finger bends so that the thumb and index finger make a "C" round the mask's collar, the middle,
ring and little finger make the "E" under the edge of the jaw, and the bag hand holds the bag as a teabag is dipped:
from above, the palm clear of it, the thumb's tip on one side of its upper third and the index and middle fingertips
on the other, the ring and little fingers tucked (solved at no, half and full squeeze), all without going into the
face, the mask, the bag or its reservoir.
For each place: _in (from the kneel, or for side from the CPR pose), _loop (6 s: the bag hand pinches the bag's upper
part a third narrower over the first second, once a breath, lets it fill again, the mask hand keeps the seal), _out (back to the kneel / the CPR pose). Files
with _t are for a casualty on the Talon II (bed 0.124 m up); _l are the side ones mirrored for a casualty whose head
is to the provider's right (the hand nearer the head then holds the mask).

The bag and mask are drawn by ACME_fnc_bvmVisualTick from the same numbers (MASK_PORT, MASK_AXIS, ELBOW_H, ELBOW_Z and the bag ways below must match
tools/build_pocket_bvm.py), squeezed by the time since the session's first breath, so hand and bag move together.

Axes as in build_litter_poses.py: x the provider's left, y backward (he faces -y), z up, the ground at z = 0, origin
at the provider's place. (The game turns these half round about the vertical: measure before hard-coding.)

  python tools/build_bvm_poses.py [--preview] [--jobs 16] [--only side_t]

Order: tools/build_cpr_raised.py, then this, then tools/build_standing_poses.py. A new CPR pose for the Talon II changes
the side_t files here and the standing side files after them. The grips take long to solve (minutes each); --only
builds one place at one height.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_litter_poses as L  # noqa: E402
import bvm_grip as G  # noqa: E402

ROOT = HERE.parent
CPR = ROOT / "addons/circulation/anim"
OUT = ROOT / "addons/acm_extended/animations"
FPS = 30
PERIOD = 6.0            # one breath each 6 s
SQUEEZE = 1.0           # pressed over 1 s
REFILL = 0.9            # then let go: the bag fills again

# ---- the casualty, as he lies (calibrated in game, see ACME_fnc_bvmPose)
FACE_TILT = math.radians(17)   # his face looks up, tipped toward the top of his head by this much (ACM_LyingState)
MASK_H = 0.235                 # the mask's seat on the face over the ground (after CPR, measured in game B398)
# measured in game (B398 test 2): the mask's seat is 0.177 m up while the casualty lies in ACE's unconscious pose,
# 0.235 m once he lies in ACM's flat pose (after CPR); RAISED more on the Talon II. A set of files for each:
RAISED = 0.124                 # Talon II bed (acmeLitterBedHeight; r3: 0.148 before the real-size rebuild)
HEIGHTS = (("", 0.235), ("_lo", 0.177), ("_t", 0.235 + RAISED))
HEAD_SIT_BACK = 0.44           # head place: the hips this far back from the CPR kneel, onto the heels
HEAD_D = 0.62                  # head place: the mask this far in front of the provider
SIDE_ALONG = 0.426             # side place: the mask this far toward the head from the CPR hand point (measured)
CPR_HANDS = np.array([-0.02, -0.7175])  # where the CPR hands are (the sternum), across: as measured for the mask

# ---- the Pocket BVM (tools/build_pocket_bvm.py): in the mask's axes (x across, y toward the top of the head,
# z out of the face), the connector's top and its axis (straight up as he lies face up); the bag's right-angled elbow
# rises ELBOW_H up the connector and turns level, the bag's own origin ELBOW_Z out along the bag's way (B398, "BVM's
# have a right angled connector", 2026-11-24). The bag's way, level, for each place: BAG_WAYS below.
import build_pocket_bvm as Pb  # noqa: E402   (the models' own numbers: B404, the mask and bag were made bigger)
MASK_PORT = np.array(Pb.MASK_PORT, float)
MASK_AXIS = np.array(Pb.MASK_AXIS, float)
SQUEEZE_DEPTH = Pb.SQUEEZE     # the bag's sides go in this far each at the middle (the bag model's "squeeze" at 1): a third
ELBOW_H, ELBOW_Z = Pb.ELBOW_H, Pb.ELBOW_Z    # tools/build_pocket_bvm.py: the valve housing on the bag's end, its port down
# With an i-gel or ET tube in there is no mask: the bag's elbow goes on the airway's 15 mm connector, which both end
# at the same place (B401, tools/build_airway_adjuncts.py CONN_TOP; ACME_pbvmAirwayPort [0.010, 0.0888, -0.1029] in
# the head's axes, the mask fixed at [0.010, 0.032, -0.072]), pointing as the mask's connector does: in the mask's
# axes the connector's top is here. The "_aw" files are for that: the mask hand holds the bag's elbow on the connector.
AIRWAY_PORT = np.array([0.0, -0.0309, 0.0568])
# the hand round the bag this far from its origin: the bag's middle (0.1635 on the 235 mm bag; 0.150 on the first)
GRIP_ALONG = Pb.BAG_Z0 + 0.5 * Pb.BAG_LEN + 0.004
BAG_R = 0.0625                 # the bag's radius there

FINGERS = ("index", "middle", "ring", "pinky")


# ------------------------------------------------------------------ pose helpers
def load(path, frame=0):
    names, mats = L.read_rtm(path)
    return names, {n.lower(): mats[frame][i].copy() for i, n in enumerate(names)}


def copy(p):
    return {k: v.copy() for k, v in p.items()}


def J(p, b):
    return L.joint(p, b)


def hand_frame(p, side):
    """The hand as it is: wrist point, fingers' way, across (index to little finger), palm's facing."""
    R = p[side + "hand"][:3, :3]
    f = L.unit(R @ (L.PIV[side + "handmiddle1"] - L.PIV[side + "hand"]))
    a = R @ (L.PIV[side + "handpinky1"] - L.PIV[side + "handindex1"])
    a = L.unit(a - (a @ f) * f)
    n = np.cross(f, a)
    # the palm faces the body in the bind pose: toward -x for the left hand, +x for the right
    nb = np.cross(L.unit(L.PIV[side + "handmiddle1"] - L.PIV[side + "hand"]),
                  L.unit(L.PIV[side + "handpinky1"] - L.PIV[side + "handindex1"]))
    want = -1 if side == "left" else 1
    if nb[0] * want < 0:
        n = -n
    return J(p, side + "hand"), f, a, n


def orient_hand(p, side, f_to, n_to, roll_share=0.6):
    """Turn the hand about the wrist so its fingers go f_to and the palm faces n_to; part of the turn about the
    forearm goes into the forearm's roll bone, as a wrist does."""
    wrist, f, a, n = hand_frame(p, side)
    f_to = L.unit(f_to)
    n_to = L.unit(n_to - (n_to @ f_to) * f_to)
    A = np.stack([f, n, np.cross(f, n)], 1)
    B = np.stack([f_to, n_to, np.cross(f_to, n_to)], 1)
    R = B @ A.T
    elbow = J(p, side + "forearm")
    axis = L.unit(wrist - elbow)
    # the part of R that turns about the forearm (swing-twist): a direction across the forearm, turned, measured
    ref = L.unit(np.cross(axis, [0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.cross(axis, [1.0, 0.0, 0.0]))
    moved = R @ ref
    moved = moved - (moved @ axis) * axis
    if np.linalg.norm(moved) > 1e-6:
        moved = L.unit(moved)
        ang = math.atan2(np.cross(ref, moved) @ axis, ref @ moved)
        L.swing(p, side + "forearmroll", J(p, side + "forearmroll"), L.spin(axis, ang * roll_share))
    wrist, f, a, n = hand_frame(p, side)
    A = np.stack([f, n, np.cross(f, n)], 1)
    L.swing(p, side + "hand", wrist, B @ A.T)


def finger_bones(side, name):
    return [side + "hand" + name + str(k) for k in (1, 2, 3)]


def tip(p, side, name):
    """A finger's (or the thumb's) tip: past the last joint along the last bone, as that bone is turned.
    (B405: before, straight on from the middle bone, which is up to 2-3 cm off once the last joint is bent.)"""
    b1, b2, b3 = finger_bones(side, name)
    rest = L.PIV[b3] + (L.PIV[b3] - L.PIV[b2]) * 0.9
    return (p[b3] @ np.append(rest, 1.0))[:3]


def curl(p, side, name, angles, palm):
    """Bend a finger at its three joints (radians each) toward the palm."""
    bones = finger_bones(side, name)
    f = L.unit(J(p, bones[1]) - J(p, bones[0]))
    k = L.unit(np.cross(f, palm))
    for b, ang in zip(bones, angles):
        L.swing(p, b, J(p, b), L.spin(k, ang))


def thumb_to(p, side, target, iters=40):
    """Bring the thumb's tip to a point: small turns at its three joints, nearest joint last (CCD), each at most a
    little so the thumb bends as a thumb does."""
    bones = [side + "handthumb" + str(k) for k in (1, 2, 3)]
    for _ in range(iters):
        for b in reversed(bones):
            j = J(p, b)
            t = J(p, bones[2]) + (J(p, bones[2]) - J(p, bones[1])) * 0.9
            u, v = t - j, target - j
            if np.linalg.norm(u) < 1e-6 or np.linalg.norm(v) < 1e-6:
                continue
            R = L.turn(u, v)
            ang = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))
            if ang > 0.15:
                R = L.slerp(np.eye(3), R, 0.15 / ang)
            L.swing(p, b, j, R)


def turn_trunk(p, twist, lean, bend, pivot=None):
    """Turn everything above the pelvis: twist about the vertical (to his left +), lean forward (+), bend to his
    left (+), shared over spine, spine1, spine2 as a back bends."""
    parts = (("spine", 0.3), ("spine1", 0.35), ("spine2", 0.35))
    for bone, share in parts:
        piv = J(p, bone)
        R = L.spin([0, 0, 1], twist * share) @ L.spin([1, 0, 0], lean * share) @ L.spin([0, 1, 0], bend * share)
        L.swing(p, bone, piv, R)


def look(p, target, share=0.7):
    """Turn neck and head toward a point."""
    for bone, s in (("neck", 0.4 * share), ("head", 0.6 * share)):
        piv = J(p, bone)
        head = J(p, "head")
        face = p["head"][:3, :3] @ np.array([0, -1, 0])     # the face's way in bind (forward is -y)
        want = L.unit(target - head)
        R = L.turn(face, want)
        L.swing(p, bone, piv, L.slerp(np.eye(3), R, s))


def arm_to(p, side, wrist, hint):
    L.limb(p, side + "arm", side + "forearm", side + "hand", wrist, hint)


def move_body(p, d):
    m = np.eye(4)
    m[:3, 3] = d
    for b in p:
        p[b] = m @ p[b]


# ------------------------------------------------------------------ the casualty's face and the bag
class Face:
    def __init__(self, origin, headward, tilt=FACE_TILT):
        h = L.unit(np.array([headward[0], headward[1], 0.0]))
        up = np.array([0, 0, 1.0])
        self.z = up * math.cos(tilt) + h * math.sin(tilt)            # out of the face
        self.y = h * math.cos(tilt) - up * math.sin(tilt)            # toward the top of the head
        self.x = np.cross(self.y, self.z)
        self.o = np.array(origin, float)
        self.M = np.stack([self.x, self.y, self.z], 1)
        self.airway = False                  # an i-gel or ET tube in: no mask, the bag on the airway's connector

    def at(self, v):
        return self.o + self.M @ np.asarray(v, float)

    def way(self, v):
        return self.M @ np.asarray(v, float)

    @property
    def port(self):
        return self.at(AIRWAY_PORT if self.airway else MASK_PORT)

    @property
    def conn(self):
        return L.unit(self.way(MASK_AXIS))

    def set_bag(self, way):
        """The bag lies level along `way` (the elbow turns it off the upright connector)."""
        a = np.array(way, float)
        a[2] = 0.0
        self.a = L.unit(a)
        self.u = np.array([0.0, 0.0, 1.0])
        self.bag_o = self.port + self.u * ELBOW_H + self.a * ELBOW_Z
        return self

    @property
    def axis(self):
        return self.a

    def bag(self, s):
        return self.bag_o + self.a * s

    def squeeze_dir(self):
        return np.cross(self.u, self.a)                              # the bag model's x: across it, level


# ------------------------------------------------------------------ solved grips (B398, from the user's photos)
def obstacles(face, q=0.0):
    """What the hands stay out of, round the casualty's face: the head, the jaw, the neck, the mask's dome, its collar
    and the bag's valve, and the bag (pressed by q)."""
    M, port, c, a, u, o = face.M, face.port, face.conn, face.axis, face.u, face.bag_o
    tail = o + a * (0.29 + Pb.TAIL_D)
    full = L.unit(a - 0.2 * u)
    limp = L.unit(-u + 0.35 * a)
    return [G.Ellipsoid(face.at([0, 0.035, -0.095]), M, (0.078, 0.105, 0.095)),
            G.Ellipsoid(face.at([0, -0.02, -0.06]), M, (0.058, 0.055, 0.060)),
            G.Capsule(face.at([0, -0.07, -0.10]), face.at([0, -0.22, -0.11]), 0.055),
            # the mask's dome, or with an airway in its stem out of the mouth up to the connector
            (G.Capsule(port - c * 0.060, port, 0.014) if face.airway
             else G.Ellipsoid(face.at([0, 0, 0]), M, (0.050, 0.064, 0.054))),
            G.Capsule(port - c * 0.023, port, 0.013),
            # the valve housing on the bag's end, along it, and its side port straight down into the connector
            G.Capsule(port - u * 0.013, port + u * ELBOW_H, 0.0145),
            G.Capsule(o - a * 0.021, o + a * 0.045, 0.0205),
            G.Bag(o, a, face.squeeze_dir(), q),
            # the reservoir off the tail: inflated it goes on, sagging a little; limp it hangs down
            G.Capsule(tail + full * 0.07, tail + full * 0.30, 0.06),
            G.Capsule(tail + limp * 0.04, tail + limp * 0.25, 0.03)]


JAW = ((0.000, -0.068, -0.028), (0.018, -0.066, -0.034), (0.035, -0.055, -0.048), (0.047, -0.040, -0.064),
       (0.052, -0.022, -0.078))       # the lower edge of the jaw, chin to angle, on the +x side (face frame)


def jaw_targets(face, s):
    """Where the E's fingertips hook: just under the jaw's edge, the middle finger near the chin, the little finger
    at the angle."""
    jaw = obstacles(face)[1]
    pts = []
    for x, y, z in JAW:
        b = face.at([x * s, y, z])
        d = (b - jaw.c) @ jaw.M / jaw.r
        nrm = L.unit(jaw.M @ (d / jaw.r))
        pts.append(b + nrm * (G.PAD + 0.002) + face.way([0, -0.006, 0]))
    return {"middle": G.Line(pts[0:3]), "ring": G.Line(pts[1:4]), "pinky": G.Line(pts[2:5]), "all": pts}


def frame_to(h, f_to, n_to):
    f_to = L.unit(f_to)
    n_to = L.unit(n_to - (n_to @ f_to) * f_to)
    A = np.stack([h.f, h.n, np.cross(h.f, h.n)], 1)
    B = np.stack([f_to, n_to, np.cross(f_to, n_to)], 1)
    return B @ A.T


def arm_lengths(side):
    return (np.linalg.norm(L.PIV[side + "forearm"] - L.PIV[side + "arm"]),
            np.linalg.norm(L.PIV[side + "hand"] - L.PIV[side + "forearm"]))


def Pb_outline(f):
    """A point (x, y) on the mask cushion's centre line, f the way round from the nose (0) to the chin (1) on the +x
    side (tools/build_pocket_bvm.py outline)."""
    import build_pocket_bvm as Pb
    return tuple(Pb.outline(math.pi * f))


def dome_z(x, y):
    # (the B404 mask: its dome 54 mm high under the collar, 92 x 120 mm at the cushion's top)
    return 0.054 * math.sqrt(max(0.0, 1 - (x / 0.046) ** 2 - (y / 0.060) ** 2))


DOME_R = (0.050, 0.064, 0.054)      # the mask's dome as the hands' obstacle has it (obstacles)


def dome_pt(face, x, y, off):
    """A point `off` outside the mask's dome over (x, y) of the face."""
    z = DOME_R[2] * math.sqrt(max(1e-6, 1 - (x / DOME_R[0]) ** 2 - (y / DOME_R[1]) ** 2))
    n = L.unit(np.array([x / DOME_R[0] ** 2, y / DOME_R[1] ** 2, z / DOME_R[2] ** 2]))
    return face.at([x + n[0] * off, y + n[1] * off, z + n[2] * off])


def solve_mask_hand(p, face, hand, s, hint, across=False):
    """The mask held with one hand, the hand coming from the face's +x side (s = 1) or -x side (s = -1): the E-C
    clamp from the head, or across the dome from beside him."""
    jaw = jaw_targets(face, s)
    targets = dict((k, (jaw[k], 1.0)) for k in ("middle", "ring", "pinky"))
    keep = 1.0
    if across:
        # From beside him the hand comes down over the chin half of the mask and holds it across, as a hand lies on
        # a computer mouse: the palm over the dome's chin end, the thumb on its near wall, the four fingers down its
        # far wall, pressing the mask onto the face. (B405. Before, the fingers were sent over the dome to the far
        # jaw's edge; with the B404 dome, 13 mm taller, no hand reaches that: fingertips 2-5 cm off their places.)
        # B409 ("double check the C grip on the mask makes sense", 2026-11-28): held so, the thumb and all four
        # fingers lay down the dome's two walls and nothing made a C. Now the thumb and the index finger close round
        # the mask's 22 mm connector under the bag's elbow, the thumb round its near side and the index finger round
        # its far side, both toward the nose (the C, pressing the mask down), and the other three fingers go on down
        # the dome's far wall to its rim. Solved with every fingertip within 2 to 7 mm of its place.
        P = lambda x, y: dome_pt(face, x, y, G.PAD)
        cdir = L.unit(face.conn)
        c = face.port - cdir * 0.011                        # the middle of the connector's height
        r = 0.0111 + G.PAD
        hs = face.x * s
        hs = L.unit(hs - (hs @ cdir) * cdir)                # across the connector, toward the hand's side
        nose = np.cross(cdir, hs)
        nose = L.unit(nose) * (1 if (nose @ face.way([0, 1.0, 0])) > 0 else -1)
        targets = {"index": (G.Arc(c, cdir, -hs + 0.5 * nose, r, 0.7, -0.006, 0.006), 2.0),
                   "middle": (G.Point(P(-0.041 * s, -0.012)), 1.5),
                   "ring": (G.Point(P(-0.038 * s, -0.032)), 1.5), "pinky": (G.Point(P(-0.026 * s, -0.050)), 1.0)}
        ta = G.Arc(c, cdir, hs + 0.5 * nose, r, 0.7, -0.006, 0.006)
        thumb = (ta.nearest(c + (hs + 0.5 * nose) * r), 2.0, ta)
        extra = {}
        keep = 10.0
        shapes = (([0.02, -0.12, 0.12], [-0.6, 0.5, -0.6], [0.0, 0.2, -1.0]),
                  ([0.05, -0.10, 0.13], [-0.8, 0.3, -0.5], [0.1, 0.2, -1.0]),
                  ([-0.01, -0.13, 0.11], [-0.4, 0.7, -0.6], [-0.1, 0.2, -1.0]),
                  ([0.06, -0.08, 0.12], [-0.6, 0.6, -0.5], [0.1, 0.2, -1.0]))
    else:
        # From the head (the user's photos, 2026-11-24): the C lies on the mask's rim, not over it. The thumb along
        # the nose part of the rim, the index finger along the chin part, the web of the thumb at the mask's edge on
        # the hand's side; the palm beside the mask over the cheek, facing in and down, so the mask stays in view;
        # the E's fingers down the side of the face to the jaw's edge.
        rim = [Pb_outline(ph) for ph in (0.62, 0.75, 0.88, 1.0, 1.12, 1.22)]   # the chin part of the cushion, past the middle
        targets["index"] = (G.Line([face.at([x * s, y, 0.0215 + G.PAD]) for x, y in rim]), 3.0)
        thumb = (face.at([-0.006 * s, 0.046, dome_z(0.006, 0.046) + G.PAD]), 1.5)
        extra = dict(web=(face.at([0.053 * s, 0.010, 0.032]), 1.5),
                     palm=(face.at([0.077 * s, 0.018, -0.005]), 1.5),
                     palm_up=(face.way([-0.35 * s, 0.0, -1.0]), 0.004))
        shapes = (([0.100, 0.070, 0.040], [-0.60, -0.70, -0.40], [-0.30, 0.0, -1.0]),
                  ([0.110, 0.050, 0.020], [-0.45, -0.75, -0.50], [-0.45, 0.0, -0.9]),
                  ([0.090, 0.085, 0.050], [-0.70, -0.60, -0.35], [-0.20, 0.1, -1.0]))
    grip = G.Grip(hand, targets, thumb, obstacles(face), J(p, hand + "arm"), *arm_lengths(hand), hint, keep_out=keep,
                  **extra)
    h = grip.h
    starts = []
    for dw, f_to, n_to in shapes:
        W = face.at([dw[0] * s, dw[1], dw[2]])
        starts.append((W, frame_to(h, face.way([f_to[0] * s, f_to[1], f_to[2]]),
                                   face.way([n_to[0] * s, n_to[1], n_to[2]]))))
    return grip.solve(starts[0][0], starts[0][1], restarts=starts[1:])


def solve_conn_hand(p, face, hand, s, hint, above=False):
    """With an airway in (no mask): the hand that held the mask steadies the airway by its stem, just under the bag's
    connector, as a provider holds an i-gel or a tube so the bag's weight and the squeeze do not pull it out.
    From the face's +x side (s = 1) or -x side (s = -1): the palm beside the stem facing it, the thumb behind it and
    the index finger round the front in a C, the middle finger below the index, the ring and little fingers curled.
    above: the hand reaches down to it from beside him and pinches it from above, the thumb on the shoulder's side,
    the index and middle fingertips side by side on the far side.
    (B405: before, the hand was put on the elbow's upright part, 19 mm over the connector; the valve housing comes
    down to 13 mm there, so the thumb had no room behind it and hung 15-17 mm off its place beside the housing.)"""
    u = face.u
    cdir = L.unit(face.conn)
    r = 0.014 + G.PAD                                   # the stem (radius 14 mm, obstacles) and a fingertip's pad
    if above:
        c = face.port - cdir * 0.024
        away = c - J(p, hand + "arm")
        away = L.unit(away - (away @ u) * u)            # level, from his shoulder to the stem
        side = np.cross(u, away)
        # each fingertip anywhere on its side of the stem: the two fingers round the far side, the thumb the near
        far = G.Arc(c, cdir, away, r, 1.1, -0.014, 0.006)
        targets = {"index": (far, 2.0), "middle": (far, 2.0),
                   "ring": (G.Curl(1.1, 0.0, 1.2), 1.0), "pinky": (G.Curl(1.2, 0.0, 1.2), 1.0)}
        thumb = (c - away * r, 2.0, G.Arc(c, cdir, -away, r, 0.9, -0.014, 0.006))
        grip = G.Grip(hand, targets, thumb, obstacles(face), J(p, hand + "arm"), *arm_lengths(hand), hint,
                      palm=(c + u * 0.060 - away * 0.025, 0.5), palm_up=(L.unit(-u + 0.3 * away), 0.02))
        starts = []
        for yaw in (0.0, 0.5, -0.5):
            aw = L.spin(u, yaw) @ away
            for up, back in ((0.09, 0.05), (0.07, 0.08)):
                starts.append((c + u * up - aw * back, frame_to(grip.h, L.unit(aw - u * 0.9), L.unit(-u + 0.3 * aw))))
        return grip.solve(starts[0][0], starts[0][1], restarts=starts[1:])
    hs = face.x * s
    hs = L.unit(hs - (hs @ u) * u)                      # level, toward the hand's side
    fwd = L.unit(np.cross(hs, cdir))                    # across the stem: the C's front
    c = face.port - cdir * 0.022
    k, kh = CONN_C
    front, back = fwd * k + hs * kh, -fwd * k + hs * kh
    targets = {
        "index": (G.Arc(c, cdir, front, r, 0.5, -0.004, 0.006), 2.0),
        "middle": (G.Arc(c, cdir, front, r, 0.6, -0.024, -0.012), 1.5),
        "ring": (G.Curl(1.1, 0.0, 1.2), 1.0),
        "pinky": (G.Curl(1.2, 0.0, 1.2), 1.0),
    }
    thumb = (c + back * r, 2.0, G.Arc(c, cdir, back, r, 0.7, -0.010, 0.006))
    grip = G.Grip(hand, targets, thumb, obstacles(face), J(p, hand + "arm"), *arm_lengths(hand), hint,
                  palm=(c + hs * 0.040, 1.0), palm_up=(-hs, 0.02))
    h = grip.h
    starts = []
    for dw, f_to, n_to in (((0.085, 0.00, 0.01), (0.0, 1.0, -0.3), (-1.0, 0.0, 0.0)),
                           ((0.080, 0.02, 0.03), (-0.3, 0.8, -0.4), (-1.0, 0.0, -0.3)),
                           ((0.090, -0.02, -0.01), (0.0, 1.0, -0.6), (-1.0, 0.1, 0.0))):
        W = c + hs * dw[0] + fwd * dw[1] + u * dw[2]
        starts.append((W, frame_to(h, hs * f_to[0] + fwd * f_to[1] + u * f_to[2],
                                   hs * n_to[0] + fwd * n_to[1] + u * n_to[2])))
    return grip.solve(starts[0][0], starts[0][1], restarts=starts[1:])


CONN_C = (0.82, 0.57)          # the C on the stem: the index and thumb this far round it (front/back, hand's side)
PINCH_EL =(math.radians(50), math.radians(80))   # the pinch's fingertips this high round the bag's sides
# the thumb down the near side, where the squeeze goes in (across): thumb and fingers close on each other by a third of
# the bag ("depress 1/3rd of the bag, basically pressing both fingers at the top of the bag together", 2026-11-26).
# Before it lay over the top (100-130 deg round), where the bag does not go in, and the hand hardly closed.
THUMB_EL = (math.radians(12), math.radians(48))
PALM_TH = math.radians(62)     # the ball of the palm lies on the bag this far round from its far side (90: the top)
PINCH_HOVER = 0.030            # the palm's middle this far over the bag's top: the palm resting on it
# the four fingertips this high round the bag's far side: below its middle, so the fingers wrap round it ("the fingers
# should be wrapped around the balloon, but also the fingers should be faced forward", 2026-11-26)
WRAP_EL = (math.radians(-28), math.radians(18))
FINGER_WAY = 0.03              # how much the fingers' pointing forward (and a little down) counts in the solve
FINGER_ALONG = (-0.027, -0.009, 0.009, 0.027)    # index, middle, ring and little fingers side by side along it


def solve_bag_hand(p, face, hand, q, hint, ways=((1, 1), (1, -1), (-1, 1), (-1, -1))):
    """The bag held as a teabag is dipped ("grip the upper 1/3rd of the bag almost like we are dipping a teabag into a
    cup of tea. it should be the index and middle finger and thumb", 2026-11-24): the hand over the level bag, the
    palm clear of it; the index and middle fingertips down one side and the thumb's down the other, all on the bag's
    upper third (above a third of its height over the axis), pinching it by q; the ring and little fingers tucked.
    The hand is flipped as most providers hold it ("most people hold the bvm with the inflation hand flipped so the
    main 4 fingers are facing forwards", 2026-11-25): the palm down over the bag, the four fingers pointing away from
    the provider (toward his feet from the head) and down the bag's far side, the thumb on the near side toward the
    provider. So only the way round with the fingers on the far side is kept. The palm rests on the bag's top and
    all four fingers wrap down its far side to about halfway ("lower the hand so the fingers wrap down the bag",
    2026-11-25), side by side along it, the index toward the valve or the tail, whichever fits the hand."""
    best = None
    bag = G.Bag(face.bag_o, face.axis, face.squeeze_dir(), q)
    g = GRIP_ALONG
    # from the provider's pelvis to the grip, level: "forward" for him. (Not from his shoulder: at the head he leans
    # over the face, the shoulder comes over the bag and a little past it, and the forward side read as his own; so
    # the fingers were put on the near side, pointing back at him: "the hand is still flipped the wrong way", B401.)
    away = face.bag(g) - J(p, "pelvis")
    away = L.unit(away - (away @ face.u) * face.u)
    for wrap, order in ways:
        # elevations round the side: the fingers' side theta = el (wrap 1, +x) or pi - el; the thumb's the other
        fl, fh = (PINCH_EL if wrap == 1 else (math.pi - PINCH_EL[1], math.pi - PINCH_EL[0]))
        tl, th_ = (math.pi - THUMB_EL[1], math.pi - THUMB_EL[0]) if wrap == 1 else THUMB_EL
        far = L.unit(bag.point(g, 0.5 * (fl + fh), 0) - face.bag(g))
        if len(ways) > 1 and far @ away <= 0:
            continue                       # the fingers would be on the provider's side: not the flipped hold
        wl, wh = (WRAP_EL if wrap == 1 else (math.pi - WRAP_EL[1], math.pi - WRAP_EL[0]))
        targets = {}
        for nm, d in zip(("index", "middle", "ring", "pinky"), FINGER_ALONG):
            c = g + order * d
            targets[nm] = (G.BagPatch(bag, c - 0.008, c + 0.008, wl, wh, G.PAD), 2.0)
        tmid = 0.5 * (tl + th_)
        # the thumb lies down the near side on the index finger's side of the hand, where a thumb is
        ts = sorted((g - order * 0.075, g - order * 0.010))
        thumb = (bag.point(0.5 * (ts[0] + ts[1]), tmid, G.PAD), 2.0, G.BagPatch(bag, ts[0], ts[1], tl, th_, G.PAD))
        fside = L.unit(bag.point(g, 0.5 * (fl + fh), 0) - face.bag(g))
        fside = L.unit(fside - (fside @ face.u) * face.u)
        # the hand lies on the bag: the ball of the palm on its skin over the far side's shoulder, the palm facing
        # the bag's middle there, the fingers and the thumb laid on the skin round it (B403: before, the palm
        # hovered 3 cm over the top and the fingers stood arched on their tips, a claw over the bag)
        pth = PALM_TH if wrap == 1 else math.pi - PALM_TH
        ball = bag.point(g, pth, 0.002)
        radial = L.unit(math.cos(pth) * bag.x + math.sin(pth) * bag.y)
        palm = bag.point(g, math.pi / 2, 0.0) + face.u * PINCH_HOVER
        grip = G.Grip(hand, targets, thumb, obstacles(face, q), J(p, hand + "arm"), *arm_lengths(hand), hint,
                      palm_ball=(ball, 2.0), palm_up=(-radial, 0.05), hug=(bag, 3.0, G.PAD + 0.003),
                      finger_way=(L.unit(fside - 0.35 * face.u), FINGER_WAY))
        # the flipped hold: the palm down, the fingers reaching forward over the bag and down its far side, the wrist
        # on the provider's side of it; turned a little about the upright either way
        starts = []
        for yaw in (0.0, -0.5, 0.5, -1.0, 1.0):
            fw = L.spin(face.u, yaw) @ fside
            for back, down in ((0.03, 0.6), (0.0, 0.3), (0.06, 0.9)):
                starts.append((palm - fside * back, frame_to(grip.h, L.unit(fw - face.u * down), -face.u)))
        sol = grip.solve(starts[0][0], starts[0][1], restarts=starts[1:])
        tot = sum(sol.parts.values())
        if best is None or tot < best[0]:
            best = (tot, sol, (wrap, order))
    return best[1], best[2]


_GRIPS = {}
# Solved grips are kept on disk by what they were solved from (these two files' text and the place), so that
# `--jobs N` can solve every place at once in N processes and the build then only reads them.
CACHE = ROOT / ".hemttout" / "bvm_grips"


def _cache_path(key):
    import hashlib
    # the bag's shape and squeeze (build_pocket_bvm) shape the grips too; of this file only what is above the timing
    # part (below it: the squeeze's timing, the transitions and the writing, which the grips do not depend on)
    mark = ("# " + "-" * 66 + " timing").encode()             # (the heading of that part, further down)
    own = (HERE / "build_bvm_poses.py").read_bytes().split(bytes([10]) + mark)[0]
    src = own + b"".join((HERE / f).read_bytes() for f in ("bvm_grip.py", "build_pocket_bvm.py"))
    return CACHE / (hashlib.sha1(src + repr(key).encode()).hexdigest()[:20] + ".pkl")


def grips(key, p, face, mask_hand, s, bag_hand, mask_hint, bag_hint, across=False):
    """Both hands' grips for a place, solved once (the bag hand at no, half and full squeeze); with an airway in, the
    mask hand on the bag's elbow instead."""
    import pickle
    key = tuple(key) + (("aw",) if face.airway else ())
    if key not in _GRIPS:
        path = _cache_path(key)
        if path.exists():
            _GRIPS[key] = pickle.loads(path.read_bytes())
            return _GRIPS[key]
        if face.airway:
            m = solve_conn_hand(p, face, mask_hand, s, mask_hint, above=across)
        else:
            m = solve_mask_hand(p, face, mask_hand, s, mask_hint, across)
        b0, wrap = solve_bag_hand(p, face, bag_hand, 0.0, bag_hint)
        bags = [b0] + [solve_bag_hand(p, face, bag_hand, q, bag_hint, ways=(wrap,))[0] for q in (0.5, 1.0)]
        _GRIPS[key] = (m, bags)
        print("grips", key, json.dumps({"mask": m.report(), "bag": [b.report() for b in bags], "wrap": wrap}))
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(pickle.dumps(_GRIPS[key]))
    return _GRIPS[key]


def put_grips(p, gs, q):
    m, bags = gs
    G.apply(p, m, thumb_to)
    i, s = (0, q / 0.5) if q <= 0.5 else (1, (q - 0.5) / 0.5)
    b = G.blend_solved(bags[i], bags[i + 1], s)
    tgt = bags[i].grip.thumb[0] * (1 - s) + bags[i + 1].grip.thumb[0] * s
    G.apply(p, b, thumb_to, thumb_target=tgt)


# ------------------------------------------------------------------ the three places
def head_pose(base, q, raised, breath, airway=False):
    p = copy(base)
    face = Face([0, -HEAD_D, raised], [0, 1, 0])
    face.airway = airway
    face.set_bag(-face.x * math.cos(math.radians(20)) + np.array([0, 1.0, 0]) * math.sin(math.radians(20)))
    # Sitting back on his heels behind the head, the knees and feet where the kneel has them, reaching forward to the
    # face with bent arms. (B403: before he knelt high in the CPR lean, 6 cm back: his head was 14 cm past the mask,
    # over the chest and into the shoulder of the provider doing compressions ("the provider doing CPR clips with
    # the other person doing breaths", 2026-11-26), and his shoulder stood right over the bag, so the bag hand came
    # straight down on it as a claw.)
    knee_r, foot_r, knee_l, foot_l = (J(p, b).copy() for b in ("rightleg", "rightfoot", "leftleg", "leftfoot"))
    move_body(p, [0, HEAD_SIT_BACK, 0])
    thigh = np.linalg.norm(L.PIV["rightleg"] - L.PIV["rightupleg"])
    hip = J(p, "rightupleg")
    hz = knee_r[2] + math.sqrt(max(thigh ** 2 - (hip[0] - knee_r[0]) ** 2 - (hip[1] - knee_r[1]) ** 2, 0.0))
    move_body(p, [0, 0, hz - hip[2]])
    L.limb(p, "rightupleg", "rightleg", "rightfoot", foot_r, knee_r - J(p, "rightupleg"))
    L.limb(p, "leftupleg", "leftleg", "leftfoot", foot_l, knee_l - J(p, "leftupleg"))
    # leaning forward more the lower the face, so the mask hand reaches the jaw's angle with the elbow bent
    lean = float(np.interp(raised, [0.177, 0.235, 0.235 + RAISED], [4.0, -4.0, -18.0]))
    turn_trunk(p, twist=0.0, lean=math.radians(lean + 1.5 * breath), bend=0.0)
    gs = grips(("head", raised), p, face, "left", 1, "right",
               face.way([0.7, 0.5, 0.2]), face.way([-0.8, 0.3, -0.5]))
    put_grips(p, gs, q)
    look(p, face.at([0, -0.03, 0.02]))
    return p, face


PRONE_LEAN = -8.0              # prone: the back bent up this much (degrees) from the game's prone idle
PRONE_D = 1.00                 # prone place: the mask this far in front of the provider's body as it lies bagging
# The game's prone idle has the hands folded in front of the face, fingertips 1.04 m ahead of the origin: at
# PRONE_D that is inside the casualty's head. So he stops this much further back and shuffles forward onto his
# elbows as the arms come up (the body moves this far forward in the model, in the way in and for the whole loop).
PRONE_CRAWL = 0.22


def prone_base():
    """The game's own unarmed prone idle (AmovPpneMstpSnonWnonDnon, binarized in anims_f_data.pbo), read with the
    Hang Bag tool's reader and composed into our files' model space (checked: the kneel read this way is exactly the
    first frame of acme_cpr_in.rtm)."""
    import os
    import tempfile
    import build_hangbag_arm_gesture as Hg
    par = dict(L.PARENT)
    par.update({"camera": "head", "weapon": "spine3", "launcher": "spine3", "pelvis": None})
    Hg.PARENT.update(par)
    _, frames = Hg.read_bmtr(Hg.pbo_file(Hg.IDLE_PBO, r"Anim\sdr\mov\pne\stp\non\non\AmovPpneMstpSnonWnonDnon.rtm"))
    pose = {b: Hg.glob(frames[0], b) for b in frames[0] if b in Hg.PARENT}
    path = os.path.join(tempfile.gettempdir(), "acme_prone_idle_%d.rtm" % os.getpid())   # (one per process: --jobs)
    Hg.write_rtm(path, Hg.rtm_names(), [0.0, 1.0], [pose, pose])
    return load(path, 0)[1]


def prone_pose(base, q, raised, breath, airway=False):
    """Lying on his front behind the casualty's head (under fire: "ensure that there is the ability to provide rescue
    breaths while prone as well", 2026-11-23): the chest raised on the elbows, the elbows on the ground, the same
    grips as kneeling at the head."""
    p = copy(base)
    face = Face([0, -PRONE_D, raised], [0, 1, 0])
    face.airway = airway
    face.set_bag(-face.x * math.cos(math.radians(20)) + np.array([0, 1.0, 0]) * math.sin(math.radians(20)))
    # the upper body comes up on the forearms: the back bends up (a negative lean) from the hips
    turn_trunk(p, twist=0.0, lean=math.radians(PRONE_LEAN + 1.0 * breath), bend=0.0)
    gs = grips(("prone", raised), p, face, "left", 1, "right", np.array([0.5, 0.2, -1.0]),
               np.array([-0.5, 0.2, -1.0]))
    put_grips(p, gs, q)
    look(p, face.at([0, -0.03, 0.02]))
    # (the grips are solved with the body at the origin; then the whole of it goes forward with the face)
    move_body(p, [0, -PRONE_CRAWL, 0])
    face = Face([0, -(PRONE_D + PRONE_CRAWL), raised], [0, 1, 0])
    face.airway = airway
    face.set_bag(-face.x * math.cos(math.radians(20)) + np.array([0, 1.0, 0]) * math.sin(math.radians(20)))
    return p, face


def side_pose(base, q, raised, breath, step=0.30, airway=False, base_name="cpr"):
    p = copy(base)
    sx, sy = CPR_HANDS
    face = Face([sx + SIDE_ALONG, sy, raised], [1, 0, 0])
    face.airway = airway
    face.set_bag(np.array([1.0, 0, 0]) + 0.8 * -face.x)      # toward his head and the provider's side (his right)
    knee_r = J(p, "rightleg").copy()
    foot_r = J(p, "rightfoot").copy()
    knee_l = J(p, "leftleg").copy()
    foot_l = J(p, "leftfoot").copy()
    # the left knee steps toward the head; the hips go half as far; the right knee and foot stay
    move_body(p, [step * 0.5, 0.02, 0.0])
    # the hips settle until the right thigh reaches its knee where it was
    thigh = np.linalg.norm(L.PIV["rightleg"] - L.PIV["rightupleg"])
    lo, hi = -0.12, 0.05
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if np.linalg.norm(knee_r - (J(p, "rightupleg") + [0, 0, mid])) > thigh:
            hi = mid
        else:
            lo = mid
    move_body(p, [0, 0, mid])
    L.limb(p, "rightupleg", "rightleg", "rightfoot", foot_r, knee_r - J(p, "rightupleg"))
    L.limb(p, "leftupleg", "leftleg", "leftfoot", foot_l + [step, 0, 0], (knee_l + [step, 0, 0]) - J(p, "leftupleg"))
    turn_trunk(p, twist=math.radians(50), lean=math.radians(2 + 1.5 * breath), bend=math.radians(10))
    # at the side the hands change: the bag lies beyond the face toward the head, on his left, so the left hand
    # squeezes it and the right hand holds the mask ("you may need to swap hands. the left hand can bag if needed",
    # 2026-11-23); mirrored (_l) for a head on his right
    # the mask hand's elbow out to his right (toward the casualty's feet), not back: aimed back toward him it went
    # 12 cm into his own chest and belly as he reached across to the face ("the arm clipping through the body when
    # 1 provider is doing both CPR/BVM", 2026-11-26)
    gs = grips(("side", raised, base_name), p, face, "right", -1, "left",
               face.way([0.0, -1.0, 0.0]), face.way([-0.8, 0.3, -0.5]), across=True)
    put_grips(p, gs, q)
    look(p, face.at([0, 0.0, 0.02]))
    return p, face


# ------------------------------------------------------------------ timing
def squeeze_at(t):
    """How far the bag is pressed at t seconds into the 6 s breath: in over SQUEEZE (eased), out over REFILL."""
    if t < SQUEEZE:
        return 0.5 - 0.5 * math.cos(math.pi * t / SQUEEZE)
    if t < SQUEEZE + REFILL:
        return 0.5 + 0.5 * math.cos(math.pi * (t - SQUEEZE) / REFILL)
    return 0.0


def breath_sway(t):
    return math.sin(2 * math.pi * t / PERIOD)


def mirror(p):
    """Left and right exchanged: the same pose for a casualty on the other side."""
    out = {}
    S = np.diag([-1.0, 1, 1, 1])
    for b, m in p.items():
        o = b.replace("left", "#").replace("right", "left").replace("#", "right")
        out[o] = S @ m @ S
    # The rifle and the launcher are not a left/right pair ("my gun floats when switching from CPR to BVM",
    # 2026-11-27): their bones carry the weapon from where it is in the rest pose, at the right hand, and reflected
    # they carried it 2.56 m off the body. They ride the mirrored chest as they ride the chest in the pose mirrored.
    if "spine3" in p:
        ride = out["spine3"] @ np.linalg.inv(p["spine3"])
        for b in ("weapon", "launcher"):
            if b in p:
                out[b] = ride @ p[b]
    return out


def blend(a, b, s, lift=None, lift_bones=(), arc=0.0, skew=1.0, hand_lead=1.0):
    """A pose between two: each bone's turn by slerp, its joint kept on its parent's bone, down from the pelvis (whose
    place goes straight from one to the other); lift raises a leg's subtree on the way.
    (B404: before, each bone's turn and its matrix's offset were blended apart. A bone that turns far between the two
    poses, as the hand does from the sternum round onto the bag, then left its joint: the fingers flew off the hand
    halfway, "the left hand explodes when transitioning into the BVM", 2026-11-26.)
    arc: both wrists go this much higher at the middle of the way, the hands keeping their turn: they lift off what
    they lay on and come down on the other thing, and do not slide through the chest or the face on a straight way.
    arc may be one height or one per hand ({"left": m, "right": m}). skew > 1 puts the top of the arc later, so the
    hands come down on the mask and the bag from above at the end of the way, not into their sides; skew < 1 puts
    it earlier: up first, then over. hand_lead > 1: the hands and fingers turn to their new way that much sooner
    than the arms carry them there (a hand that hung, fingers down, is level before it is over the bag)."""
    out = {}

    def jp(pose, k):
        return (pose[k] @ np.append(L.PIV[k], 1.0))[:3]

    for k, parent in L.H:
        if k not in a or k not in L.PIV:
            continue
        sk = min(1.0, s * hand_lead) if "hand" in k else s
        R = L.slerp(a[k][:3, :3], b[k][:3, :3], sk)
        if parent in out and parent in L.PIV:
            # where the parent's bone carries this joint, plus what the two poses themselves have it off that
            on = (out[parent] @ np.append(L.PIV[k], 1.0))[:3]
            ra = jp(a, k) - (a[parent] @ np.append(L.PIV[k], 1.0))[:3]
            rb = jp(b, k) - (b[parent] @ np.append(L.PIV[k], 1.0))[:3]
            at = on + (1 - s) * ra + s * rb
        else:
            at = (1 - s) * jp(a, k) + s * jp(b, k)
        m = np.eye(4)
        m[:3, :3] = R
        m[:3, 3] = at - R @ L.PIV[k]
        out[k] = m
    for k in a:
        if k not in out:
            m = np.eye(4)
            m[:3, :3] = L.slerp(a[k][:3, :3], b[k][:3, :3], s)
            m[:3, 3] = (1 - s) * a[k][:3, 3] + s * b[k][:3, 3]
            out[k] = m
    for side in ("left", "right"):
        off = arc.get(side, 0.0) if isinstance(arc, dict) else arc
        # (one height, or a whole offset at the top of the arc: up and, say, back toward him, in the pose's axes)
        off = np.array([0.0, 0.0, off]) if np.isscalar(off) else np.asarray(off, float)
        off = off * math.sin(math.pi * s ** skew)
        if np.linalg.norm(off) > 1e-4:
            Rh = out[side + "hand"][:3, :3].copy()
            sh, el, wr = (L.joint(out, side + b_) for b_ in ("arm", "forearm", "hand"))
            hint = el - 0.5 * (sh + wr)
            if np.linalg.norm(hint) < 1e-3:
                hint = np.array([0.0, 0.3, -1.0])
            L.limb(out, side + "arm", side + "forearm", side + "hand", wr + off, hint)
            L.swing(out, side + "hand", L.joint(out, side + "hand"), Rh @ out[side + "hand"][:3, :3].T)
    if lift:
        h = lift * math.sin(math.pi * s)
        for bone in lift_bones:
            # the thigh swings up about the hip, so the knee comes off the ground by h and the leg stays on the body
            # (B405: before, the whole leg was moved straight up, 7 cm out of the hip at the middle of the step)
            piv = L.joint(out, bone)
            knee = L.joint(out, bone.replace("upleg", "leg"))
            L.swing(out, bone, piv, L.turn(knee - piv, knee + np.array([0.0, 0.0, h]) - piv))
    return out


def ease(s):
    return 0.5 - 0.5 * math.cos(math.pi * s)


def open_hand(p, side, amount):
    """Straighten a hand's fingers and thumb by this much (0: as they are, 1: as the skeleton rests), each joint
    kept on its bone."""
    hand = side + "hand"
    old = copy(p)
    for k, parent in L.H:
        if k == hand or not k.startswith(hand) or k not in p or parent not in p or k not in L.PIV:
            continue
        rel = old[parent][:3, :3].T @ old[k][:3, :3]
        R = p[parent][:3, :3] @ L.slerp(rel, np.eye(3), amount)
        at = (p[parent] @ np.append(L.PIV[k], 1.0))[:3]
        m = np.eye(4)
        m[:3, :3] = R
        m[:3, 3] = at - R @ L.PIV[k]
        p[k] = m


def pregrasp(b, hands):
    """b with the hands off what they hold, as a hand is just before it takes something: {side: (up, back, open)},
    the wrist lifted `up` and drawn `back` level toward its own shoulder, the fingers opened by `open`, the hand's
    turn kept. (B405: reaching straight for the bag from the kneel, the fingers, already bent round it, were
    dragged through it from the provider's side: 6 cm deep on the way, whatever the height of the arc.)"""
    m = copy(b)
    for side, (up, back, opn) in hands.items():
        open_hand(m, side, opn)
        Rh = m[side + "hand"][:3, :3].copy()
        sh, el, wr = (L.joint(m, side + x) for x in ("arm", "forearm", "hand"))
        away = sh - wr
        away[2] = 0.0
        away = L.unit(away) if np.linalg.norm(away) > 1e-6 else np.zeros(3)
        L.limb(m, side + "arm", side + "forearm", side + "hand", wr + np.array([0.0, 0.0, up]) + away * back,
               el - 0.5 * (sh + wr))
        L.swing(m, side + "hand", L.joint(m, side + "hand"), Rh @ m[side + "hand"][:3, :3].T)
    return m


BAG_PRE = (0.10, 0.03, 0.85)      # the bag hand before it takes the bag: this far up, back, and open
MASK_PRE = (0.08, 0.04, 0.7)      # the mask hand at the head, before it takes the mask
CONN_PRE = (0.04, 0.10, 0.7)      # and before it takes an airway's stem: drawn back from under the valve housing
REACH_AT = 0.74          # the hands are over the mask and the bag, open, by this part of the way
REACH_FROM = 0.46        # and start down onto them from this part: the two overlap, nothing stops between


def reach(a, m, b, s, **kw):
    """From a to b by way of m (b with the hands lifted and open, pregrasp): the body and arms go to m, then the
    hands come down and close on what they hold. s: time 0..1 (eased inside)."""
    x = blend(a, m, ease(min(1.0, s / REACH_AT)), **kw)
    e2 = ease(max(0.0, (s - REACH_FROM) / (1 - REACH_FROM)))
    return blend(x, b, e2) if e2 > 1e-6 else x


REACH_N = int(1.4 * FPS)        # a reach's frames after the first: 1.4 s
# The Talon reaches: no joint faster than this share of its top speed in the ground reach. (Their way is a little
# longer: up to 4% faster at the hands without this. The forearms of the standing reaches, which are made from these,
# go up to 6% faster than here, so this stays under 1.)
TALON_PACE = 0.94


def side_reach(base, held):
    """The way from the compressions `base` to the hold `held` at the side place: a pose for each time 0..1."""
    pre = pregrasp(held, {"left": BAG_PRE, "right": (0.05, 0.03, 0.5)})
    return lambda s: reach(base, pre, held, s, lift=0.07, lift_bones=("leftupleg",), arc=0.12, skew=0.6, hand_lead=1.7)


def top_steps(poses):
    """How far each joint goes at most from one frame to the next."""
    at = {b: np.array([J(p, b) for p in poses]) for b in poses[0] if b in L.PIV}
    return {b: float(np.linalg.norm(np.diff(v, axis=0), axis=1).max()) for b, v in at.items()}


def pace(way, limit, n=REACH_N, fine=4):
    """The times of a reach's n + 1 frames at which no joint goes further in a frame than `limit` ({joint: metres}).
    Where one would, the reach slows down, and it is a little quicker everywhere else. A joint that hardly moves
    (under 1 mm a frame) sets no pace."""
    m = n * fine
    poses = [way(i / m) for i in range(m + 1)]
    need = np.zeros(m)
    for b, most in limit.items():
        if most > 0.001:
            need = np.maximum(need, np.linalg.norm(np.diff([J(p, b) for p in poses], axis=0), axis=1) * fine / most)
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if np.maximum(need, mid).sum() > m else (mid, hi)
    at = np.concatenate([[0.0], np.cumsum(np.maximum(need, lo))])
    return np.interp(np.linspace(0, 1, n + 1), at / at[-1], np.linspace(0, 1, m + 1))


def talon_limit(aw, left):
    """The steps a Talon reach keeps to: from the ground reach's file for the same side, for the provider's way round
    of side_reach()."""
    name = "acme_bvm_side%s%s_in.rtm" % ("_aw" if aw else "", "_l" if left else "")
    names, mats = L.read_rtm(OUT / name)
    ground = [{n.lower(): m for n, m in zip(names, fr)} for fr in mats]
    steps = top_steps([mirror(p) for p in ground] if left else ground)
    return {b: TALON_PACE * v for b, v in steps.items()}


def frames_loop(build):
    n = int(PERIOD * FPS)
    return [build(squeeze_at(i / FPS), breath_sway(i / FPS))[0] for i in range(n + 1)]


def write(name, names, poses):
    mats = [np.stack([pp[n.lower()] for n in names]) for pp in poses]
    L.write_rtm(OUT / name, names, mats)
    print("wrote", name, len(poses), "frames")


def _solve_job(job):
    """One place's grips (a worker of --jobs): solved and kept on disk by grips()."""
    place, tag, raised, aw = job
    import contextlib
    import io
    names, cpr = load(CPR / "acme_cpr_loop.rtm", 0)
    _, cpr_t = load(CPR / "acme_cpr_loop_t.rtm", 0)
    with contextlib.redirect_stdout(io.StringIO()):
        if place == "head":
            head_pose(cpr, 0.0, raised, 0, airway=aw)
        elif place == "side":
            side_pose(cpr_t if tag == "_t" else cpr, 0.0, raised, 0, airway=aw, base_name="cpr" + tag)
        else:
            prone_pose(prone_base(), 0.0, raised, 0, airway=aw)
    return job


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--jobs", type=int, default=0, help="solve every place's grips first in this many processes")
    ap.add_argument("--only", choices=[pl + tag for tag, _ in HEIGHTS for pl in ("head", "side", "prone")
                                       if not (pl == "prone" and tag == "_t")],
                    help="build this one place at this height (without and with an airway) and leave the other files alone")
    args = ap.parse_args()

    def wanted(place, tag):
        return not (place == "prone" and tag == "_t") and args.only in (None, place + tag)

    if args.jobs:
        from multiprocessing import Pool
        jobs = [(pl, tag, raised, aw) for tag, raised in HEIGHTS for aw in (False, True)
                for pl in ("head", "side", "prone") if wanted(pl, tag)]
        with Pool(args.jobs) as pool:
            for job in pool.imap_unordered(_solve_job, jobs):
                print("solved", job, flush=True)
    names, cpr = load(CPR / "acme_cpr_loop.rtm", 0)
    _, cpr_t = load(CPR / "acme_cpr_loop_t.rtm", 0)
    _, kneel = load(CPR / "acme_cpr_in.rtm", 0)          # the game's kneel, where acme_cpr_in starts
    # the left side's compressions are their own loop, not this one reflected (4.9 cm apart at the hands): the _l
    # reach starts from that loop's first frame, reflected to this side, so that CPR_L and the _l sets meet with no
    # jump (r3 smoothing, 2026-12-14)
    _, cpr_l = load(CPR / "acme_cpr_loop_l.rtm", 0)
    _, cpr_l_t = load(CPR / "acme_cpr_loop_l_t.rtm", 0)
    report = {}
    times = [i / REACH_N for i in range(REACH_N + 1)]
    for tag, raised in HEIGHTS:
        for aw in (False, True):
            t = tag + ("_aw" if aw else "")
            report[t or "ground"] = rep = {}
            # reaching for the mask and the bag: the hands go up and over them, open, and come down on them
            # (measured offline, B405: nothing of either hand in the casualty, the mask or the bag on the way)
            if wanted("head", tag):
                head = frames_loop(lambda q, b: head_pose(cpr, q, raised, b, airway=aw))
                write("acme_bvm_head%s_loop.rtm" % t, names, head)
                hpre = pregrasp(head[0], {"right": BAG_PRE, "left": CONN_PRE if aw else MASK_PRE})
                hin = [reach(kneel, hpre, head[0], s, arc={"right": (0.0, 0.16, 0.26)}, skew=0.7, hand_lead=2.4)
                       for s in times]
                write("acme_bvm_head%s_in.rtm" % t, names, hin)
                write("acme_bvm_head%s_out.rtm" % t, names, hin[::-1])
                hp, hf = head_pose(cpr, 0, raised, 0, airway=aw)
                rep.update({"head_mask": hf.o.round(4).tolist(), "head_lefthand": J(hp, "lefthand").round(3).tolist(),
                            "head_righthand": J(hp, "righthand").round(3).tolist()})
            if wanted("side", tag):
                base_side = cpr_t if tag == "_t" else cpr
                bn = "cpr" + tag
                side = frames_loop(lambda q, b: side_pose(base_side, q, raised, b, airway=aw, base_name=bn))
                write("acme_bvm_side%s_loop.rtm" % t, names, side)
                write("acme_bvm_side%s_l_loop.rtm" % t, names, [mirror(x) for x in side])
                for left, base in ((False, base_side), (True, mirror(cpr_l_t if tag == "_t" else cpr_l))):
                    way = side_reach(base, side[0])
                    sin_ = [way(s) for s in (pace(way, talon_limit(aw, left)) if tag == "_t" else times)]
                    if left:
                        sin_ = [mirror(x) for x in sin_]
                    write("acme_bvm_side%s%s_in.rtm" % (t, "_l" if left else ""), names, sin_)
                    write("acme_bvm_side%s%s_out.rtm" % (t, "_l" if left else ""), names, sin_[::-1])
                sp, sf = side_pose(base_side, 0, raised, 0, airway=aw, base_name=bn)
                rep.update({"side_mask": sf.o.round(4).tolist(),
                            "side_rightknee_moved": float(np.linalg.norm(J(sp, "rightleg") - J(base_side, "rightleg"))),
                            "side_leftknee_moved": float(np.linalg.norm(J(sp, "leftleg") - J(base_side, "leftleg")))})
            if wanted("prone", tag):
                pbase = prone_base()
                prone = frames_loop(lambda q, b: prone_pose(pbase, q, raised, b, airway=aw))
                write("acme_bvm_prone%s_loop.rtm" % t, names, prone)
                ppre = pregrasp(prone[0], {"right": BAG_PRE, "left": MASK_PRE if aw else (0.05, 0.03, 0.5)})
                pin = [reach(pbase, ppre, prone[0], s, arc={"right": (0.0, 0.10, 0.26), "left": 0.26},
                             skew=0.45, hand_lead=1.7) for s in times]
                write("acme_bvm_prone%s_in.rtm" % t, names, pin)
                write("acme_bvm_prone%s_out.rtm" % t, names, pin[::-1])
    print(json.dumps(report, indent=1))
    if args.preview:
        preview(names, cpr)


def preview(names, cpr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = Path(__import__('os').environ.get('BVM_PREVIEW', '.'))
    for label, build in (("head", lambda q: head_pose(cpr, q, MASK_H, 0)), ("side", lambda q: side_pose(cpr, q, MASK_H, 0))):
        fig = plt.figure(figsize=(16, 8))
        for col, q in enumerate((0.0, 1.0)):
            p, face = build(q)
            for row, view in enumerate(((20, -60), (75, -90))):
                ax = fig.add_subplot(2, 2, row * 2 + col + 1, projection="3d")
                for child, parent in L.H:
                    if parent and child in p and parent in p and child in L.PIV and parent in L.PIV:
                        a, b = J(p, parent), J(p, child)
                        ax.plot([a[0], b[0]], [a[1], b[1]], [a[2], b[2]], "k-", lw=1)
                for side, col_ in (("left", "b"), ("right", "r")):
                    for name in FINGERS + ("thumb",):
                        bones = [side + "hand" + name + str(k) for k in (1, 2, 3)]
                        pts = [J(p, side + "hand")] + [J(p, b) for b in bones] + [tip(p, side, name) if name != "thumb" else J(p, bones[2]) + (J(p, bones[2]) - J(p, bones[1])) * 0.9]
                        pts = np.array(pts)
                        ax.plot(pts[:, 0], pts[:, 1], pts[:, 2], col_ + "-", lw=1.5)
                # mask and bag
                ts = np.linspace(0, 2 * math.pi, 24)
                ring = np.array([face.at([0.047 * math.cos(t), 0.057 * math.sin(t), 0]) for t in ts])
                ax.plot(ring[:, 0], ring[:, 1], ring[:, 2], "g-")
                for s in np.linspace(0.05, 0.245, 9):
                    u = (s - 0.045) / 0.2
                    r = 0.019 + (BAG_R - 0.019) * math.sin(math.pi * u) ** 0.6
                    pr = q * SQUEEZE_DEPTH * math.sin(math.pi * u) ** 2
                    yv = np.cross(face.axis, face.x)
                    c = face.bag(s)
                    rr = np.array([c + face.x * (r - pr) * math.cos(t) + yv * r * math.sin(t) for t in ts])
                    ax.plot(rr[:, 0], rr[:, 1], rr[:, 2], "c-", lw=0.7)
                ax.view_init(*view)
                ax.set_box_aspect((1, 1, 1))
                c = face.o
                ax.set_xlim(c[0] - 0.55, c[0] + 0.55)
                ax.set_ylim(c[1] - 0.05, c[1] + 1.05)
                ax.set_zlim(-0.05, 1.05)
                ax.set_title("%s q=%.0f" % (label, q))
        fig.tight_layout()
        fig.savefig(out / ("bvm_pose_%s.png" % label), dpi=80)
        print("preview", out / ("bvm_pose_%s.png" % label))


if __name__ == "__main__":
    main()
