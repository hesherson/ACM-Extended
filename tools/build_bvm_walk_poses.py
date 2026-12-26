"""The bagger who walks beside a moving litter (B451): "having someone doing breaths en route", asked for by players.

He goes at the casualty's head, the litter on his left, facing the way it moves. The near hand holds the mask down from
above (or the airway's stem, _AW), the far hand squeezes the bag, which points back past him.

  A  the head end leads (the operator pulls)      B  the feet lead (the operator pushes, or carries feet first)
  _80 _93 _106 _118  the face's height over the ground in cm (SKED carried at its sides, Talon carried, wheeled carrier
                     parked, wheeled carrier wheeled); fn_bvmWalk picks the nearest
  _S stands, _F walks, _B steps back, _R runs       _L  mirrored, for the litter on his right

Everything above the hips is held still on the face: the unit is kept on its place beside the litter by fn_bvmWalk, so
the mask, the bag and both hands stay together whatever the feet do. The legs are the game's own unarmed walk, run and
backward walk (read from the installed game), closed into a loop and put under these hips.

  python tools/build_bvm_walk_poses.py --jobs 4          the grips are solved once and kept in .hemttout/bvm_grips
  python tools/build_bvm_walk_poses.py --preview DIR     pictures instead of files
Axes: z up; he faces -y, his left is +x (as build_bvm_poses).
"""
import argparse
import hashlib
import json
import math
import os
import pickle
import struct
import tempfile
from pathlib import Path

import numpy as np

import build_bvm_poses as B
import build_hangbag_arm_gesture as H
import build_litter_poses as L
import bvm_grip as G

HERE = Path(__file__).resolve().parent
OUT = B.OUT
FX, FY = 0.62, -0.10             # the mask from his place: to his left, and ahead (fn_bvmWalk has the same two numbers)
BAGWAY = (-0.72, -0.69)          # the bag's way from the mask: back to him and ahead (fn_bvmVisualTick, "walk")
H0 = 1.0                         # the face's height the grips are solved at: they hang on the face, not on the ground
HEIGHTS = (0.80, 0.93, 1.06, 1.18)
# the trunk for each height: the lower the litter, the further he bends down to it
TRUNK = {0.80: dict(lean=26, bend=16, hip_z=0.850, twist=34), 0.93: dict(lean=17, bend=10, hip_z=0.880, twist=31),
         1.06: dict(lean=10, bend=6, hip_z=0.885, twist=30), 1.18: dict(lean=6, bend=3, hip_z=0.890, twist=30)}
STRIDE = 0.8                     # shorter steps than the game's: he keeps pace with people who carry
WALKS = {"F": ("erc\\wlk\\non\\non\\AmovPercMwlkSnonWnonDf", 0, 32, 2),
         "B": ("erc\\wlk\\non\\non\\AmovPercMwlkSnonWnonDb", 0, 30, 2),
         "R": ("erc\\run\\non\\non\\AmovPercMrunSnonWnonDf", 0, 22, 2)}
MASK_HINT = np.array([0.1, 0.35, -0.9])
BAG_HINT = np.array([-0.5, -0.35, -0.75])
FEET = ("leftfoot", "rightfoot", "lefttoebase", "righttoebase")


# ------------------------------------------------------------------ the place, the trunk and the grips
def face_for(kind, airway, h=H0):
    f = B.Face([FX, FY, h], [0, -1, 0] if kind == "A" else [0, 1, 0])
    f.airway = airway
    f.set_bag([BAGWAY[0], BAGWAY[1], 0])
    return f


def body(h, hip_z=0.90, pelvis=22, twist=30, lean=12, bend=8, reach=(12, 6)):
    """Hips and trunk for a face h over the ground, drawn where the face is at H0. The hips turn a little to the litter,
    the back more; he leans the way his chest faces and to his left."""
    p = B.load(B.CPR / "acme_cpr_in_s.rtm", 0)[1]
    hips = 0.5 * (B.J(p, "leftupleg") + B.J(p, "rightupleg"))
    B.move_body(p, np.array([0.0, 0.0, hip_z + H0 - h]) - hips)
    pivot, turn = B.J(p, "pelvis"), L.spin([0, 0, 1], math.radians(pelvis))
    for b in p:
        p[b] = L.about(pivot, turn) @ p[b]
    B.turn_trunk(p, twist=math.radians(twist), lean=0, bend=0)
    ahead = p["spine3"][:3, :3] @ np.array([0, -1.0, 0])
    ahead[2] = 0
    ahead = L.unit(ahead)
    left = np.cross([0, 0, 1.0], ahead)
    for bone, share in (("spine", 0.35), ("spine1", 0.35), ("spine2", 0.30)):
        L.swing(p, bone, B.J(p, bone), L.spin(left, math.radians(lean * share)) @ L.spin(ahead, -math.radians(bend * share)))
    for side, deg, sign in (("right", reach[0], 1), ("left", reach[1], -1)):      # both shoulders come round forward
        L.swing(p, side + "shoulder", B.J(p, side + "shoulder"), L.spin([0, 0, 1], math.radians(sign * deg)))
    return p


def mask_from_above(p, face, hand, hint, kind):
    """The mask held down from above: thumb and index finger round the connector, the other three down the dome's far
    wall (as build_bvm_poses.solve_mask_hand across the face, with the thumb the way he walks)."""
    s = 1 if face.x @ np.array([-1.0, 0, 0]) > 0 else -1          # the face's side toward him
    fl = 1 if kind == "A" else -1                                 # which way along the face is ahead

    def dome(x, y):
        return B.dome_pt(face, x * s, y * fl, G.PAD)
    stem = L.unit(face.conn)
    c, r = face.port - stem * 0.011, 0.0111 + G.PAD
    near = face.x * s
    near = L.unit(near - (near @ stem) * stem)
    fore = np.cross(stem, near)
    fore = L.unit(fore) * (1 if fore @ np.array([0, -1.0, 0]) > 0 else -1)
    targets = {"index": (G.Arc(c, stem, -near + 0.5 * fore, r, 0.7, -0.006, 0.006), 2.0),
               "middle": (G.Point(dome(-0.041, -0.012)), 1.5), "ring": (G.Point(dome(-0.038, -0.032)), 1.5),
               "pinky": (G.Point(dome(-0.026, -0.050)), 1.0)}
    ta = G.Arc(c, stem, near + 0.5 * fore, r, 0.7, -0.006, 0.006)
    grip = G.Grip(hand, targets, (ta.nearest(c + (near + 0.5 * fore) * r), 2.0, ta), B.obstacles(face),
                  B.J(p, hand + "arm"), *B.arm_lengths(hand), hint, keep_out=10.0)

    def start(dw, f_to, n_to):
        g = [np.array([v[0] * s, v[1] * fl, v[2]]) for v in (dw, f_to, n_to)]
        return face.at(g[0]), B.frame_to(grip.h, face.way(g[1]), face.way(g[2]))
    st = [start(*v) for v in (([0.02, -0.12, 0.12], [-0.6, 0.5, -0.6], [0.0, 0.2, -1.0]),
                              ([0.05, -0.10, 0.13], [-0.8, 0.3, -0.5], [0.1, 0.2, -1.0]),
                              ([0.08, -0.06, 0.12], [-0.9, 0.1, -0.5], [0.1, 0.1, -1.0]),
                              ([0.06, -0.08, 0.12], [-0.6, 0.6, -0.5], [0.1, 0.2, -1.0]))]
    return grip.solve(st[0][0], st[0][1], restarts=st[1:])


def _mark(name):
    """This file's part that shapes the grips (from the place to the end of solve_grip) and the solver's own sources."""
    own = (HERE / "build_bvm_walk_poses.py").read_bytes().replace(b"\r\n", b"\n")
    own = own.split(b"# ------------------------------------------------------------------ the legs")[0].split(b"HERE = ")[1]
    src = own + b"".join((HERE / f).read_bytes().replace(b"\r\n", b"\n") for f in ("bvm_grip.py", "build_pocket_bvm.py"))
    return B.CACHE / ("walk_" + hashlib.sha1(src + name.encode()).hexdigest()[:20] + ".pkl")


def solve_grip(job):
    kind, airway, part = job
    path = _mark("%s_%d_%s" % (kind, airway, part))
    if path.exists():
        return pickle.loads(path.read_bytes())
    p, face = body(H0), face_for(kind, airway)
    if part == "bag":
        first, wrap = B.solve_bag_hand(p, face, "right", 0.0, BAG_HINT)
        out = [first] + [B.solve_bag_hand(p, face, "right", q, BAG_HINT, ways=(wrap,))[0] for q in (0.5, 1.0)]
        report = [b.report() for b in out]
    else:
        side = 1 if face.x @ np.array([-1.0, 0, 0]) > 0 else -1
        out = (B.solve_conn_hand(p, face, "left", side, MASK_HINT, above=True) if airway
               else mask_from_above(p, face, "left", MASK_HINT, kind))
        report = out.report()
    print("grip", job, json.dumps(report), flush=True)
    B.CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(out))
    return out


_GRIPS = {}


def grips(kind, airway):
    if (kind, airway) not in _GRIPS:
        _GRIPS[(kind, airway)] = (solve_grip((kind, airway, "mask")), solve_grip((kind, airway, "bag")))
    return _GRIPS[(kind, airway)]


# ------------------------------------------------------------------ the legs: the game's own steps
def read_game(name):
    """A binarized animation of the installed game: each frame's bones in the RTM's own frame, and its way."""
    b = H.pbo_file(H.IDLE_PBO, "Anim\\sdr\\mov\\" + name + ".rtm")
    assert b[:4] == b"BMTR"
    way = struct.unpack_from("<3f", b, 9)
    frames, _, bones, _ = struct.unpack_from("<4I", b, 21)
    o, names = 37, []
    for _ in range(bones):
        e = b.index(b"\0", o)
        names.append(b[o:e].decode().lower())
        o = e + 1
    events = struct.unpack_from("<I", b, o + 4)[0]
    o += 8
    if events:
        while 0 <= b.find(b"StepSound\0", o, o + 16):
            o = b.find(b"StepSound\0", o, o + 16) + 14
        while struct.unpack_from("<I", b, o)[0] != frames:
            o += 1
    _, _, o = H.carray(b, o, 4)
    out = []
    for _ in range(frames):
        _, data, o = H.carray(b, o, 14)
        f = {}
        for k in range(bones):
            q = np.array(struct.unpack_from("<4h", data, k * 14)) / 16384.0
            f[names[k]] = (H.quat(q), np.frombuffer(data[k * 14 + 8:k * 14 + 14], "<f2").astype(float))
        out.append(f)
    parents = dict(L.PARENT)
    parents.update({"camera": "head", "weapon": "spine3", "launcher": "spine3", "pelvis": None})
    H.PARENT.update(parents)
    path = os.path.join(tempfile.gettempdir(), "acme_walk_%d.rtm" % os.getpid())
    H.write_rtm(path, H.rtm_names(), list(np.linspace(0, 1, frames)), [{b: H.glob(f, b) for b in f if b in H.PARENT} for f in out])
    bone_names, mats = L.read_rtm(path)
    os.remove(path)
    return way, [{n.lower(): mats[k][i] for i, n in enumerate(bone_names)} for k in range(frames)]


def steps(gait):
    """One whole step cycle against the hips' mean place, closed into a loop: [frames], metres for each cycle."""
    name, first, last, every = WALKS[gait]
    way, fr = read_game(name)
    last = min(last, len(fr) - 1)
    P = fr[first:last + 1]
    n = len(P) - 1
    hips = [0.5 * (L.joint(p, "leftupleg") + L.joint(p, "rightupleg")) for p in P]
    mean = np.mean(hips[:-1], 0)
    out = []
    for p, h in zip(P, hips):
        o = {"hip": h - mean}
        for b in FEET:
            o[b] = L.joint(p, b) - [mean[0], mean[1], 0]
            o["R" + b] = p[b][:3, :3].copy()
        out.append(o)
    for key in list(out[0]):
        if key[0] == "R":
            gap = out[0][key] @ out[-1][key].T
            for k in range(n + 1):
                out[k][key] = L.slerp(np.eye(3), gap, k / n) @ out[k][key]
        else:
            gap = out[-1][key] - out[0][key]
            for k in range(n + 1):
                out[k][key] = out[k][key] - gap * k / n
    for o in out:
        for b in FEET:
            o[b][1] *= STRIDE
    return out[::every] + ([] if n % every == 0 else [out[-1]]), abs(way[2]) * n / (len(fr) - 1) * STRIDE, n


STAND = {"hip": np.zeros(3), "leftfoot": np.array([0.10, -0.10, 0.118]), "rightfoot": np.array([-0.11, 0.12, 0.118]),
         "Rleftfoot": np.eye(3), "Rrightfoot": L.spin([0, 0, 1], -0.25), "Rlefttoebase": np.eye(3),
         "Rrighttoebase": L.spin([0, 0, 1], -0.25)}


# ------------------------------------------------------------------ a whole pose
def swivelled(p, solved, deg):
    """The solved hand, its elbow turned about the line from shoulder to wrist: 0 hangs straight down."""
    side = solved.grip.side
    a = B.J(p, side + "arm")
    n = L.unit(solved.W - a)
    down = np.array([0, 0, -1.0])
    solved.grip.hint = L.spin(n, math.radians(deg)) @ L.unit(down - (down @ n) * n)
    return solved


def wrist_bend(p, side):
    a, w = B.J(p, side + "forearm"), B.J(p, side + "hand")
    f = B.hand_frame(p, side)[1]
    return math.degrees(math.acos(np.clip(f @ L.unit(w - a), -1, 1)))


_ELBOW = {}


def elbows(kind, airway, h):
    """Where each elbow goes: the wrist bent little, the elbow not lifted over the shoulder and out of the trunk."""
    key = (kind, airway, h)
    if key not in _ELBOW:
        mask, bags = grips(kind, airway)
        best = {}
        for side, solved in (("left", mask), ("right", bags[0])):
            rows = []
            for deg in range(-180, 180, 10):
                p = body(h, **TRUNK[h])
                G.apply(p, swivelled(p, solved, deg), B.thumb_to)
                bend = wrist_bend(p, side)
                shoulder, elbow = B.J(p, side + "arm"), B.J(p, side + "forearm")
                chest = B.J(p, "spine3")
                out = np.linalg.norm((elbow - chest)[:2])
                cost = (bend / 40) ** 2 + (max(0, elbow[2] - shoulder[2] + 0.10) / 0.10) ** 2 + (max(0, 0.24 - out) / 0.06) ** 2
                rows.append((cost, deg, round(bend)))
            best[side] = min(rows)
        _ELBOW[key] = best
    return _ELBOW[key]


def pose(kind, airway, h, foot, q=0.0, bob=0.3, breath=0.0):
    """He at one moment: the hands on the face at h, the feet where the step has them. Returns the pose and by how much
    a foot misses its place (0: the leg reaches)."""
    trunk = dict(TRUNK[h])
    trunk["hip_z"] += foot["hip"][2] * bob
    trunk["lean"] += breath
    p = body(h, **trunk)
    face, el = face_for(kind, airway), elbows(kind, airway, h)
    mask, bags = grips(kind, airway)
    swivelled(p, mask, el["left"][1])
    for b in bags:
        swivelled(p, b, el["right"][1])
    B.put_grips(p, (mask, bags), q)
    eye = B.J(p, "head")
    B.look(p, eye + L.unit(face.o - eye) * 0.6 + np.array([0, -1.0, -0.15]) * 0.4, share=1.0)
    toe_in, pel, miss = L.spin([0, 0, 1], math.radians(8)), p["pelvis"][:3, :3].copy(), 0.0
    for side in ("left", "right"):
        hip = B.J(p, side + "upleg").copy()
        M = np.eye(4)
        M[:3, :3] = pel
        M[:3, 3] = hip - pel @ L.PIV[side + "upleg"]
        for b in L.tree(side + "upleg"):
            if b in p:
                p[b] = M.copy()
        at = foot[side + "foot"] + [0, 0, H0 - h]
        knee = toe_in @ np.array([0, -1.0, 0]) * 0.75 + pel @ np.array([0, -1.0, 0]) * 0.25 + [0, 0, 0.1]
        L.limb(p, side + "upleg", side + "leg", side + "foot", at, knee)
        miss = max(miss, float(np.linalg.norm(B.J(p, side + "foot") - at)))
        for b in ("foot", "toebase"):
            want = toe_in @ foot["R" + side + b]
            L.swing(p, side + b, B.J(p, side + b), want @ p[side + b][:3, :3].T)
    B.move_body(p, [0, 0, h - H0])
    return p, miss


def clip(kind, airway, h, gait):
    if gait == "S":        # he breathes, 4 s a loop
        n = 8
        poses = [pose(kind, airway, h, STAND, breath=0.7 * math.sin(2 * math.pi * k / n)) for k in range(n)]
        poses.append(poses[0])
    else:
        poses = [pose(kind, airway, h, foot) for foot in _STEPS[gait][0]]
    return [p for p, _ in poses], max(m for _, m in poses)


_STEPS = {}


def file_name(kind, airway, h, gait, left):
    return "acme_bvm_walk_%s%d%s_%s%s.rtm" % (kind.lower(), round(h * 100), "_aw" if airway else "", gait.lower(), "_l" if left else "")


SQUEEZE_SECONDS = 1.2            # pressed over 0.63 s and refilled by 1.2 s (fn_bvmVisualTick, the bag's own squeeze)


def squeeze(kind, airway):
    """The bag hand closing and opening once, for the finger gestures (only the finger bones of it are shown)."""
    n = 12
    out = []
    for k in range(n + 1):
        phase = k / n * SQUEEZE_SECONDS * 6 * 0.263889
        q = 0.5 - 0.5 * math.cos(math.pi * phase) if phase < 1 else 0.5 + 0.5 * math.cos(math.pi * min(1, (phase - 1) / 0.9))
        out.append(pose(kind, airway, 1.06, STAND, q=q)[0])
    return out


# how fast the clips play: the step cycles for the pace at which people carry (measured 1.27 m/s wheeling and 1.18 m/s
# carrying, 1.03 m/s going back), the run for a jog
WHERE = "\\acm_extended\\animations\\"
PACE = {"F": 1.27, "B": 1.03, "R": 3.0}


def config():
    """The move and gesture classes of these clips, with speeds that fit their step lengths."""
    rate = {g: PACE[g] / _STEPS[g][1] for g in PACE}
    rate["S"] = 0.25
    head = ["// Written by tools/build_bvm_walk_poses.py: the bagger who walks beside a moving litter (fn_bvmWalk.sqf).",
            "// ACME_BVM_Walk_<A head leads, B feet lead><height, cm>[_AW]_<S stands, F walks, B steps back, R runs>[_L]"]
    moves = head + ["class ACME_BVM_Walk_Base: ACME_BVM_Base { looped = 1; soundEnabled = 1; soundOverride = \"walk\"; soundEdge[] = {0.5, 1};",
                    "    // (the shape of the game's own scripted walks: the default one, a standing man with a rifle held out, touches the",
                    "    // casualty and the litter he leans over, and he was shoved 0.1 to 0.4 m away from the face on his own machine)",
                    "    collisionShape = \"A3\\Anims_F\\Data\\Geom\\Sdr\\geom_empty.p3d\";",
                    "    interpolateTo[] = {\"Unconscious\", 0.02, \"AmovPercMstpSnonWnonDnon\", 0.1}; };"]
    for kind in "AB":
        for h in HEIGHTS:
            for airway in (False, True):
                for gait in "SFBR":
                    for left in (False, True):
                        f = file_name(kind, airway, h, gait, left)
                        name = "ACME_BVM_Walk_%s%d%s_%s%s" % (kind, round(h * 100), "_AW" if airway else "", gait, "_L" if left else "")
                        # (one who stands makes no steps to be heard)
                        quiet = " soundEnabled = 0;" if gait == "S" else ""
                        moves.append('class %s: ACME_BVM_Walk_Base { file = "%s%s"; speed = %.6f;%s };' % (name, WHERE, f, rate[gait], quiet))
    gest = head[:1] + ["// The fingers of the bag hand press it once: the right hand's, and the left hand's for the mirrored clips (_L)."]
    for kind in "AB":
        for airway in (False, True):
            for left in (False, True):
                tail = "%s%s%s" % (kind, "_AW" if airway else "", "_L" if left else "")
                gest.append('class ACME_BvmWalkSqueeze_%s: ACME_BvmWalkSqueeze%s { file = "%sacme_bvm_walk_squeeze_%s.rtm"; };'
                            % (tail, "L" if left else "R", WHERE, tail.lower()))
    for name, rows in (("BvmWalkMoves.hpp", moves), ("BvmWalkGestures.hpp", gest)):
        (HERE.parent / "addons/acm_extended" / name).write_bytes(("\r\n".join(rows) + "\r\n").encode())
        print("wrote", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=0, help="solve the grips first in this many processes")
    ap.add_argument("--preview")
    ap.add_argument("--config", action="store_true", help="only write the classes again")
    args = ap.parse_args()
    if args.jobs:
        from multiprocessing import Pool
        with Pool(args.jobs) as pool:
            pool.map(solve_grip, [(k, a, part) for k in "AB" for a in (False, True) for part in ("mask", "bag")], chunksize=1)
    for g in WALKS:
        _STEPS[g] = steps(g)
    print(json.dumps({g: {"frames": len(s[0]), "metres": round(s[1], 3), "seconds": round(s[2] / 30, 3)} for g, s in _STEPS.items()}))
    if args.config:
        return config()
    if args.preview:
        return preview(Path(args.preview))
    names = B.load(B.CPR / "acme_cpr_loop.rtm", 0)[0]
    report = {}
    for kind in "AB":
        for airway in (False, True):
            for h in HEIGHTS:
                for gait in "SFBR":
                    poses, miss = clip(kind, airway, h, gait)
                    report[(kind, airway, h, gait)] = miss
                    B.write(file_name(kind, airway, h, gait, False), names, poses)
                    B.write(file_name(kind, airway, h, gait, True), names, [B.mirror(p) for p in poses])
        for airway in (False, True):
            clips = squeeze(kind, airway)
            tail = "%s%s" % (kind.lower(), "_aw" if airway else "")
            B.write("acme_bvm_walk_squeeze_%s.rtm" % tail, names, clips)
            B.write("acme_bvm_walk_squeeze_%s_l.rtm" % tail, names, [B.mirror(p) for p in clips])
    config()
    print("furthest foot from its place, mm:", round(1000 * max(report.values()), 1))


def preview(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True, exist_ok=True)
    for airway in (False, True):
        fig = plt.figure(figsize=(20, 11))
        n = 0
        for kind in "AB":
            for h in HEIGHTS:
                p, miss = pose(kind, airway, h, _STEPS["F"][0][2])
                el = elbows(kind, airway, h)
                hands = [round(1000 * float(np.linalg.norm(B.J(p, s + "hand") - (g.W + [0, 0, h - H0])))) for s, g in
                         (("left", grips(kind, airway)[0]), ("right", grips(kind, airway)[1][0]))]
                print(kind, airway, h, "elbow, wrist bend", {s: v[1:] for s, v in el.items()}, "hands off mm", hands, "foot off mm", round(1000 * miss))
                n += 1
                ax = fig.add_subplot(2, 4, n, projection="3d")
                draw(ax, p, kind, airway, h)
                ax.view_init(12, -125)
                ax.set_title("%s %.2f wrists %d %d" % (kind, h, el["left"][2], el["right"][2]), fontsize=9)
        plt.subplots_adjust(0, 0, 1, .96, 0, .04)
        fig.savefig(out / ("bvm_walk%s.png" % ("_aw" if airway else "")), dpi=70)
        plt.close(fig)


def draw(ax, p, kind, airway, h):
    """Limbs as thick lines, near side dark: enough to see what is bent wrong."""
    for c, q in L.H:
        if q and c in p and q in p and c in L.PIV and q in L.PIV:
            a, b = B.J(p, q), B.J(p, c)
            col = "b" if c.startswith("left") else ("r" if c.startswith("right") else "k")
            ax.plot([a[0], b[0]], [a[1], b[1]], [a[2], b[2]], col + "-", lw=1.0 if "hand" in c and c[-4:] != "hand" else 3)
    hd, f = B.J(p, "head"), p["head"][:3, :3] @ np.array([0, -1.0, 0])
    ts = np.linspace(0, 2 * math.pi, 16)
    ax.plot(*np.array([hd + [0, 0, .1] + 0.1 * np.array([math.cos(t), 0, math.sin(t)]) for t in ts]).T, "k-", lw=1)
    ax.plot(*np.array([hd + [0, 0, .1], hd + [0, 0, .1] + f * .22]).T, "m-", lw=2)
    fc, y = face_for(kind, airway, h), 1 if kind == "A" else -1
    for x in (-0.3, 0.3):
        ax.plot([fc.o[0] + x] * 2, [fc.o[1] - .3 * y, fc.o[1] + 1.6 * y], [h - .2] * 2, "g-", lw=1)
    ax.plot(*np.array([fc.at([.047 * math.cos(t), .057 * math.sin(t), 0]) for t in ts]).T, "g-", lw=1.5)
    ax.plot(*np.array([fc.port, fc.bag(0.0), fc.bag(0.29)]).T, "c-", lw=7, alpha=.5)
    ax.plot([-.4, 1], [0, 0], [0, 0], "0.8", lw=1)
    ax.set_box_aspect((1, 1, 1))
    ax.set_xlim(-.6, 1.0)
    ax.set_ylim(-.8, .8)
    ax.set_zlim(0.1, 1.7)
    ax.set_axis_off()


if __name__ == "__main__":
    main()
