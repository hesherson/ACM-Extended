"""B439: standing versions of the kneeling CPR and BVM animations, for a casualty on a Talon II docked on the wheeled
litter carrier: addons/circulation/anim/acme_cpr_{in,loop,loop_l,out}_s.rtm and
addons/acm_extended/animations/acme_bvm_{head,side,side_l}[_aw]_s_{in,loop,out}.rtm.

("ensure that there is a CPR animation for when the litter is on a litter carrier so that it does not make the provider
go to the floor CPR animation", 2026-12-12.)

No CPR or BVM animation of the game or of the loaded mods stands (searched every addon's animation names: only the
kneeling vanilla revive CPR and ACME's own sets). So these are made from ACME's Talon II sets (_t, for the r3 Talon's
bed 0.124 m up; build these again whenever the _t sets change: build_cpr_raised.py, then build_bvm_poses.py, then this),
whose hands are raised once more by RISE, the height of
a Talon's own ground over the carrier's (the clamps' seat 0.894 m, tools/build_wheeled_carrier.py SEAT_Y, less the
Talon's 0.119 m under its poles, fn_cartSeat.sqf). fn_bvmPose.sqf's SEAT_ST is the _T sets' mask seat plus RISE.

What is kept of a frame of the kneeling set: the hands (where they are, raised by RISE, and how they are turned: the
stroke, the C grip, the squeeze), the shape of the back and the head on it (the compressions' wave, the breath, the
looks). What is new: the provider stands, his legs straight under his hips (feet flat, a little bent at the knee),
his trunk turned up to a lean of LEAN (its shape kept), the head turned back down by HEAD_KEEP of that, and both arms
solved again from the shoulders to the hands (two bones, the elbows out and back).

The hands of the carrier's casualty are 1.15 m up: about a standing man's elbows. Straight locked arms are not
possible there (his shoulders would have to be 1.71 m up); his elbows stay bent and he leans in, as at a high bed.

The entry and the exit of the compressions and of the head place are made, not converted (the kneeling ones go down to
the knees): from a standing rest, arms hanging, the hands go up and forward to the first frame of the loop in IN_FRAMES
frames; the exit is the same, back.

The side places' reach starts from the standing compressions, so it is the Talon II set's own reach (_t_in, which starts
from the compressions), made to stand frame by frame. The hands take the path they take there. The trunk's turn, the
feet and the elbows go from those of the standing compressions to those of the standing hold. So the first frame is the
compressions' first frame and the last one is the hold's.
(Until 2026-12-24 every frame of it had the hold's trunk, already turned to the face: the far hand began 17 cm short
of the chest and the head 32 cm off its place.)

Run: python tools/build_standing_poses.py [--check]   (writes the files above; --check only prints the measures)

RTM_0101 as in build_cpr_raised.py: per frame and bone the 3x3 and the translation taking the bind pose (p' = R p + t),
y up, the provider facing -z.
"""
import math
import os
import sys

import numpy as np

import build_cpr_raised as C
import build_litter_poses as L

HERE = os.path.dirname(os.path.abspath(__file__))
CPR = os.path.join(HERE, "..", "addons", "circulation", "anim")
BVM = os.path.join(HERE, "..", "addons", "acm_extended", "animations")

RISE = 0.894 - 0.119            # a Talon's ground on the carrier, over the carrier's ground
FOOT_Y = 0.125                  # the ankle joints over the ground, feet flat
HIP_Y = 0.97                    # the hips' joints over the ground: knees bent a little (0.99: straight)
IN_FRAMES = 37                  # the entry and the exit: 1.2 s at ACME_CPR_In's speed
STAND = 0.04                    # the lean of the rest pose the entry starts from (radians)
# Where an elbow goes from the line between shoulder and wrist, for the left arm (the right one mirrored): out and back.
ELBOW = (0.6, -0.25, 0.75)
# The mask arm at the side place: out and down, over the casualty toward his feet, as in the kneeling set. (With ELBOW
# this elbow bent 74 to 84 degrees sideways of the way an elbow bends, and lay 11 cm nearer his own trunk.)
MASK_ELBOW = (0.79, -0.45, -0.38)

# bind positions of the joints, in the files' axes
PIV = {k: np.array([v[0], v[2], v[1]]) for k, v in L.PIV.items()}
LEGS = {"leftupleg", "leftuplegroll", "leftleg", "leftlegroll", "leftfoot", "lefttoebase",
        "rightupleg", "rightuplegroll", "rightleg", "rightlegroll", "rightfoot", "righttoebase"}
HEAD = {"neck", "neck1", "head"}


def tree(bone):
    return set(L.tree(bone.lower()))


class Pose:
    """One frame: R[k], T[k] by bone index, with the joints and the subtree moves."""

    def __init__(self, names, R, T):
        self.names = names
        self.idx = {n.lower(): k for k, n in enumerate(names)}
        self.R = R.copy()
        self.T = T.copy()

    def j(self, bone):
        k = self.idx[bone]
        return self.R[k] @ PIV[bone] + self.T[k]

    def move(self, bones, M, pivot, shift=np.zeros(3)):
        for b in bones:
            k = self.idx.get(b)
            if k is None:
                continue
            self.R[k] = M @ self.R[k]
            self.T[k] = M @ (self.T[k] - pivot) + pivot + shift

    def hip(self, side):
        # (from the pelvis: the leg bones are put back under it afterwards)
        k = self.idx["pelvis"]
        return self.R[k] @ PIV[side + "upleg"] + self.T[k]

    def hips(self):
        return 0.5 * (self.hip("left") + self.hip("right"))

    def shoulders(self):
        return 0.5 * (self.j("leftarm") + self.j("rightarm"))


def lean(p):
    v = p.shoulders() - p.hips()
    return math.atan2(-v[2], v[1])


def two_bone(p, upper, lower, end, target, hint):
    a, b = p.j(upper), p.j(lower)
    l1 = np.linalg.norm(PIV[lower] - PIV[upper])
    l2 = np.linalg.norm(PIV[end] - PIV[lower])
    reach = target - a
    d = min(np.linalg.norm(reach), l1 + l2 - 1e-4)
    n = reach / np.linalg.norm(reach)
    along = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    side = hint - (hint @ n) * n
    side = side / np.linalg.norm(side)
    mid = a + along * n + math.sqrt(max(l1 * l1 - along * along, 0)) * side
    p.move(tree(upper), L.turn(b - a, mid - a), a)
    mid = p.j(lower)
    p.move(tree(lower), L.turn(p.j(end) - mid, a + d * n - mid), mid)


def stand(src, k, turn, hip_at, wrists, hands=None, hand_share=1.0, feet=None, head_keep=0.7, elbows=(ELBOW, ELBOW)):
    """Frame k of src standing: trunk turned by `turn` about the hips and its hips put at hip_at; hands' wrists to
    `wrists` (left, right); hands turned to `hands` (their world 3x3, left, right) by hand_share; feet at `feet`;
    elbows toward `elbows` (left, right; each as for a left arm)."""
    p = Pose(src["names"], src["R"][k], src["T"][k])
    upper = [n.lower() for n in src["names"] if n.lower() not in LEGS]
    hips = p.hips()
    u = p.hip("left") - p.hip("right")
    G = C.rot_axis(u, turn)
    p.move(upper, G, hips)
    p.move(upper, np.eye(3), np.zeros(3), hip_at - p.hips())
    # the head turned back down by most of the trunk's turn, about the neck
    p.move(HEAD, C.rot_axis(u, -head_keep * turn), p.j("neck"))
    # the arms from the shoulders to the wrists; the hands as they were in the world (or blended)
    for side, sign, w, way in (("left", 1, wrists[0], elbows[0]), ("right", -1, wrists[1], elbows[1])):
        keep = p.R[p.idx[side + "hand"]].copy() if hands is None else None
        two_bone(p, side + "arm", side + "forearm", side + "hand", w, np.array([sign * way[0], way[1], way[2]]))
        want = keep if hands is None else hands[0 if side == "left" else 1]
        now = p.R[p.idx[side + "hand"]].copy()
        if hand_share < 1.0:
            want = L.slerp(now, want, hand_share)
        p.move(tree(side + "hand"), want @ now.T, p.j(side + "hand"))
    # the legs: the bind leg hung from each hip joint, then bent to the foot, the foot flat as in the bind pose
    for side in ("left", "right"):
        hip = p.hip(side)
        for b in tree(side + "upleg"):
            k2 = p.idx.get(b)
            if k2 is not None:
                p.R[k2] = np.eye(3)
                p.T[k2] = hip - PIV[side + "upleg"]
        two_bone(p, side + "upleg", side + "leg", side + "foot", feet[side], np.array([0.0, 0.1, -1.0]))
        ankle = p.j(side + "foot")
        now = p.R[p.idx[side + "foot"]].copy()
        p.move(tree(side + "foot"), now.T, ankle)
    return p


def elbow(p, side):
    a, b, c = p.j(side + "arm"), p.j(side + "forearm"), p.j(side + "hand")
    u, v = a - b, c - b
    return math.degrees(math.acos(float(u @ v) / np.linalg.norm(u) / np.linalg.norm(v)))


def wrists_of(src, k):
    p = Pose(src["names"], src["R"][k], src["T"][k])
    return p.j("lefthand"), p.j("righthand"), p.R[p.idx["lefthand"]].copy(), p.R[p.idx["righthand"]].copy()


def solve_turn(src, target):
    p = Pose(src["names"], src["R"][0], src["T"][0])
    u = p.hip("left") - p.hip("right")
    lo, hi = -1.5, 1.5
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        q = Pose(src["names"], src["R"][0], src["T"][0])
        q.move([n.lower() for n in src["names"] if n.lower() not in LEGS], C.rot_axis(u, mid), q.hips())
        if lean(q) > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def reach(src, start, end):
    """The kneeling reach `src` standing: from the pose `start` to the pose `end` (what build() returns as "pose")."""
    n = len(src["times"])
    out = {"disp": src["disp"], "names": src["names"], "times": src["times"].copy(),
           "R": src["R"].copy(), "T": src["T"].copy()}
    rise = np.array([0.0, RISE, 0.0])
    worst = 0.0
    for k in range(n):
        s = C.smooth(k / (n - 1))

        def between(key):
            a, b = start[key], end[key]
            return {f: (1 - s) * a[f] + s * b[f] for f in a} if isinstance(a, dict) else (1 - s) * a + s * b

        wl, wr, hl, hr = wrists_of(src, k)
        p = stand(src, k, between("turn"), between("hips"), (wl + rise, wr + rise), hands=(hl, hr), feet=between("feet"),
                  elbows=between("elbows"))
        out["R"][k], out["T"][k] = p.R, p.T
        worst = max(worst, np.linalg.norm(p.j("lefthand") - (wl + rise)), np.linalg.norm(p.j("righthand") - (wr + rise)))
    return out, worst


def build(src_path, dst_loop, dst_in, dst_out, *, lean_deg, hip_at=None, back=0.47, write=True, start=None, src_in=None,
          mask_arm=None):
    """The standing loop of a kneeling loop, and its entry and exit: made from the standing rest, or with `start` (the
    "pose" of the standing compressions) the kneeling reach src_in made to stand. mask_arm: the side place's arm that
    holds the mask, "left" or "right"."""
    src = C.read(src_path)
    n = len(src["times"])
    turn = solve_turn(src, math.radians(lean_deg))
    wl0, wr0, hl0, hr0 = wrists_of(src, 0)
    elbows = np.array([MASK_ELBOW if side == mask_arm else ELBOW for side in ("left", "right")])
    if hip_at is None:
        hands0 = 0.5 * (wl0 + wr0)
        hip_at = np.array([0.0, HIP_Y, hands0[2] + back])
    hip_at = np.asarray(hip_at, float)
    rise = np.array([0.0, RISE, 0.0])
    # the feet: under the hips of the first frame, a little apart
    p0 = stand(src, 0, turn, hip_at, (wl0 + rise, wr0 + rise), feet={"left": np.zeros(3) + [0.13, FOOT_Y, hip_at[2] + 0.02],
                                                                    "right": np.zeros(3) + [-0.13, FOOT_Y, hip_at[2] + 0.02]})
    feet = {"left": np.array([p0.hip("left")[0] + 0.03, FOOT_Y, hip_at[2] + 0.03]),
            "right": np.array([p0.hip("right")[0] - 0.03, FOOT_Y, hip_at[2] + 0.03])}
    out = {"disp": src["disp"], "names": src["names"], "times": src["times"].copy(),
           "R": src["R"].copy(), "T": src["T"].copy()}
    # (the hips follow the kneeling set's own sway and rock: moved with them, as found in each frame)
    hip_src0 = Pose(src["names"], src["R"][0], src["T"][0]).hips()
    worst = 0.0
    for k in range(n):
        wl, wr, hl, hr = wrists_of(src, k)
        sway = Pose(src["names"], src["R"][k], src["T"][k]).hips() - hip_src0
        p = stand(src, k, turn, hip_at + sway, (wl + rise, wr + rise), hands=(hl, hr), feet=feet, elbows=elbows)
        out["R"][k], out["T"][k] = p.R, p.T
        worst = max(worst, np.linalg.norm(p.j("lefthand") - (wl + rise)), np.linalg.norm(p.j("righthand") - (wr + rise)))
    first = Pose(src["names"], out["R"][0], out["T"][0])
    pose = {"turn": turn, "hips": hip_at, "feet": feet, "elbows": elbows}
    if start is not None:
        ent, miss = reach(C.read(src_in), start, pose)
        worst = max(worst, miss)
    else:
        # the entry: from the rest pose (upright, arms hanging) to the loop's first frame
        turn_rest = solve_turn(src, STAND)
        hang = [np.array([first.j("leftarm")[0] + 0.07, first.j("leftarm")[1] - 0.53, first.j("leftarm")[2] + 0.03]),
                np.array([first.j("rightarm")[0] - 0.07, first.j("rightarm")[1] - 0.53, first.j("rightarm")[2] + 0.03])]
        ent = {"disp": src["disp"], "names": src["names"], "times": np.linspace(0, 1, IN_FRAMES),
               "R": np.zeros((IN_FRAMES,) + src["R"].shape[1:]), "T": np.zeros((IN_FRAMES,) + src["T"].shape[1:])}
        for i in range(IN_FRAMES):
            s = C.smooth(i / (IN_FRAMES - 1))
            arc = np.array([0.0, 0.10, -0.06]) * math.sin(math.pi * s)
            w = [hang[0] + ((wl0 + rise) - hang[0]) * s + arc, hang[1] + ((wr0 + rise) - hang[1]) * s + arc]
            p = stand(src, 0, turn_rest + (turn - turn_rest) * s, hip_at, w, hands=(hl0, hr0), hand_share=s, feet=feet)
            ent["R"][i], ent["T"][i] = p.R, p.T
    ext = {"disp": src["disp"], "names": src["names"], "times": ent["times"],
           "R": ent["R"][::-1].copy(), "T": ent["T"][::-1].copy()}
    if write:
        C.write(dst_loop, out)
        C.write(dst_in, ent)
        C.write(dst_out, ext)
    return {"frames": n, "turn_deg": math.degrees(turn), "hips": first.hips(), "shoulders": first.shoulders(),
            "hands": 0.5 * (first.j("lefthand") + first.j("righthand")), "worst_hand_miss": worst,
            "feet": (first.j("leftfoot"), first.j("rightfoot")), "head": first.j("head"),
            "elbow": elbow(first, "left"), "loop_closes": float(np.abs(out["T"][0] - out["T"][-1]).max()),
            "pose": pose}


SETS_CPR = [("acme_cpr_loop_t.rtm", "acme_cpr_loop_s.rtm"), ("acme_cpr_loop_l_t.rtm", "acme_cpr_loop_l_s.rtm")]
# (source, out-stem, lean in degrees; at the side place, whose hips stay where the standing compressions have them: the
# compressions its reach starts from and the arm that holds the mask)
SETS_BVM = [("head_t", "head_st", 12, None, None), ("head_t_aw", "head_st_aw", 12, None, None),
            ("side_t", "side_st", 15, "acme_cpr_loop_s.rtm", "right"),
            ("side_t_l", "side_st_l", 15, "acme_cpr_loop_l_s.rtm", "left"),
            ("side_t_aw", "side_st_aw", 15, "acme_cpr_loop_s.rtm", "right"),
            ("side_t_aw_l", "side_st_aw_l", 15, "acme_cpr_loop_l_s.rtm", "left")]
CPR_LEAN = 22
CPR_BACK = 0.57                 # the hips this far behind the hands: the arms nearly straight, angled in


def main():
    write = "--check" not in sys.argv
    res = {}
    for src, dst in SETS_CPR:
        r = build(os.path.join(CPR, src), os.path.join(CPR, dst), os.path.join(CPR, "acme_cpr_in_s.rtm"),
                  os.path.join(CPR, "acme_cpr_out_s.rtm"), lean_deg=CPR_LEAN, back=CPR_BACK, write=write)
        res[dst] = r
    cpr_hips = res["acme_cpr_loop_s.rtm"]["hips"]
    for src, dst, lean_deg, cpr, mask_arm in SETS_BVM:
        r = build(os.path.join(BVM, "acme_bvm_%s_loop.rtm" % src), os.path.join(BVM, "acme_bvm_%s_loop.rtm" % dst),
                  os.path.join(BVM, "acme_bvm_%s_in.rtm" % dst), os.path.join(BVM, "acme_bvm_%s_out.rtm" % dst),
                  lean_deg=lean_deg, hip_at=None if cpr is None else cpr_hips, write=write,
                  start=None if cpr is None else res[cpr]["pose"],
                  src_in=os.path.join(BVM, "acme_bvm_%s_in.rtm" % src), mask_arm=mask_arm)
        res[dst] = r
    for k, r in res.items():
        print("%-26s frames %5d turn %6.1f hips %s shoulders %s hands %s elbow %.0f miss %.4f closes %.5f" % (
            k, r["frames"], r["turn_deg"], r["hips"].round(3), r["shoulders"].round(3), r["hands"].round(3),
            r["elbow"], r["worst_hand_miss"], r["loop_closes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
