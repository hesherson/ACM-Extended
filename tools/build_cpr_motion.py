"""The CPR loop's body motion (B406): addons/circulation/anim/acme_cpr_loop.rtm and acme_cpr_loop_l.rtm, made from
the loops as they were up to B405 (kept in tools/assets/cpr_source, the hands' strokes and the looks to the
casualty's face are theirs).

("improve the CPR and make it more realistic looking and less stiff. involve more parts of the body", 2026-11-27.)

Measured, the old loop moved the provider as one block hinged at the hips: every part of the trunk turned by the
same 8-12 degrees, the shoulders, the locked arms, the neck and the head rode on it, the legs stood still, and all
120 strokes were alike (depth within 1.3 mm). What a body does when it drives compressions with its weight:

  the trunk sinks between the shoulders   the locked arms prop the shoulder joints up; the ribcage goes on down a
                                          centimetre and more as the load comes on, and springs back: the
                                          collarbones turn up against the trunk (the shoulders rise to the ears)
  the spine bends as a wave               the low back gives first, the upper back after it, and it is late and
                                          overshoots a little on the way back
  the head follows late                   it hangs back as the trunk drops and nods after it
  the elbows are not rods                 they give some degrees under the load
  the hips shift                          slowly from knee to knee and a little round, never still for a minute,
                                          and sit back a little with every stroke
  breath                                  the upper chest lifts and falls, slower than the strokes
  no two strokes are alike                depth and effort wander by a few percent

The hands stay where the old loop has them on the sternum (but for the depth's wander), the knees and feet where
they kneel. Frame 0 (full recoil, also ACME_CPR_Hold and where the entry, the exit and the BVM sets start) is the
old frame 0 exactly: everything added is zero there, and so the loop still closes.

After this, tools/build_cpr_raised.py makes the Talon II set (_t) from these files again.

Run: python tools/build_cpr_motion.py [--check]
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

import build_litter_poses as L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ANIM = ROOT / "addons/circulation/anim"
SRC = HERE / "assets/cpr_source"
FILES = ("acme_cpr_loop.rtm", "acme_cpr_loop_l.rtm")
SECONDS = 67.0857               # the loop's length (CfgMoves ACME_CPR speed)

# ---- how much of each (at a full stroke's bottom, before the wander)
SINK_HIP = math.radians(0.9)        # the trunk's extra turn forward: about the hips,
SINK_LOW = math.radians(2.6)        # in the low back (leads),
SINK_MID = math.radians(2.2)        # the middle back,
SINK_TOP = math.radians(2.0)        # and under the neck (late)
ELBOW_GIVE = 0.0026                 # the shoulder joints come this much nearer the hands: the elbows give
SHOULDER_RIDE = 0.25                # the shoulder joints follow this share of the trunk's sinking (the rest is the shrug)
HEAD_LAG = math.radians(9.0)        # the head hangs back by this per unit the trunk is ahead of it
HEAD_NOD = math.radians(4.0)        # and nods this much with its own late swing
TWIST = math.radians(1.2)           # the trunk turns a little toward the stronger arm with each stroke
SWAY_SIDE = (0.012, 0.005)         # the hips' slow shift from knee to knee (two waves), metres
SWAY_ALONG = 0.006                  # and fore and aft
SWAY_TURN = (math.radians(2.0), math.radians(0.8))
HIP_ROCK = 0.010                    # with each stroke the hips sit back this much more as the weight goes onto the hands
BREATH = math.radians(1.1)          # the upper back's lift with each breath
BREATHS = 15                        # breaths in the loop (one in 4.5 s: he is working)
DEPTH_WANDER = (0.05, 0.03)         # the strokes' depth wanders by these shares (two waves)

THIGH = {s: float(np.linalg.norm(L.PIV[s + "leg"] - L.PIV[s + "upleg"])) for s in ("left", "right")}


def J(p, b):
    return L.joint(p, b)


def rot_x(axis, angle):
    return L.spin(axis, angle)


def second_order(u, hz, damping, dt, passes=3, sub=6):
    """u followed by a sprung mass (late, overshooting): the steady answer to u repeated for ever."""
    n = len(u)
    w = 2 * math.pi * hz
    x = v = 0.0
    out = np.zeros(n)
    h = dt / sub
    for _ in range(passes):
        for i in range(n):
            a, b = u[i], u[(i + 1) % n]
            for s in range(sub):
                tgt = a + (b - a) * s / sub
                v += (w * w * (tgt - x) - 2 * damping * w * v) * h
                x += v * h
            out[(i + 1) % n] = x
    return out


def load_source(name):
    f = SRC / (name[:-4] + ".npz")
    if not f.exists():
        # the loop as committed before this tool (ae1d3185 and earlier): read it once and keep it
        SRC.mkdir(parents=True, exist_ok=True)
        raw = subprocess.check_output(["git", "show", "ae1d3185:addons/circulation/anim/" + name], cwd=ROOT)
        tmp = SRC / ("_" + name)
        tmp.write_bytes(raw)
        names, mats = L.read_rtm(tmp)
        tmp.unlink()
        np.savez_compressed(f, names=np.array(names), mats=mats.astype(np.float32))
    z = np.load(f)
    return [str(n) for n in z["names"]], z["mats"].astype(float)


def signals(names, mats):
    """Per frame, from the old loop's own right hand: how far down the stroke is (0 top .. 1 bottom), which stroke,
    and the sprung answers of the trunk and the head."""
    low = [n.lower() for n in names]
    k = low.index("righthand")
    hz = np.array([(m[k][:3, :3] @ L.PIV["righthand"] + m[k][:3, 3])[2] for m in mats[:-1]])
    n = len(hz)
    bottoms = [i for i in range(n) if hz[i] < hz[i - 1] and hz[i] <= hz[(i + 1) % n] and hz[i] < hz.mean()]
    tops = []
    for a, b in zip(bottoms, bottoms[1:] + [bottoms[0] + n]):
        seg = [hz[j % n] for j in range(a, b)]
        tops.append((a + int(np.argmax(seg))) % n)
    top_z = float(np.median(hz[tops]))
    depth = top_z - float(np.median(hz[bottoms]))
    u = np.clip((top_z - hz) / depth, -0.1, 1.2)
    # which stroke a frame belongs to (from its top to the next)
    stroke = np.zeros(n, int)
    order = sorted(tops)
    for i in range(n):
        stroke[i] = max([j for j, t in enumerate(order) if t <= i] or [len(order) - 1])
    return dict(n=n, hz=hz, u=u, top_z=top_z, depth=depth, stroke=stroke, strokes=len(order))


def build(name):
    names, mats = load_source(name)
    low = [x.lower() for x in names]
    sg = signals(names, mats)
    n = sg["n"]
    dt = SECONDS / n
    t = np.arange(n) / n                                    # 0..1 round the loop
    # the depth's wander, per stroke (smooth round the loop)
    ks = sg["stroke"] / sg["strokes"]
    scale = 1 + DEPTH_WANDER[0] * np.sin(2 * math.pi * 3 * ks + 0.6) + DEPTH_WANDER[1] * np.sin(2 * math.pi * 7 * ks + 2.1)
    u = sg["u"] * scale
    lumbar = second_order(u, 6.0, 0.8, dt)
    trunk = second_order(u, 3.0, 0.5, dt)
    top = second_order(u, 2.6, 0.45, dt)
    head = second_order(u, 2.1, 0.38, dt)
    # slow things: whole waves round the loop, nothing at its start
    side = SWAY_SIDE[0] * np.sin(2 * math.pi * 5 * t) + SWAY_SIDE[1] * np.sin(2 * math.pi * 13 * t)
    along = SWAY_ALONG * np.sin(2 * math.pi * 7 * t)
    turn = SWAY_TURN[0] * np.sin(2 * math.pi * 4 * t) + SWAY_TURN[1] * np.sin(2 * math.pi * 11 * t)
    breath = BREATH * np.sin(2 * math.pi * BREATHS * t)
    # everything added comes in over the first frames and goes out over the last: frame 0 stays the old one
    edge = 9
    win = np.array([min(1.0, i / edge, (n - i) / edge) for i in range(n)])
    win = win * win * (3 - 2 * win)

    out = []
    worst = dict(hand=0.0, foot=0.0, knee=0.0, elbow=180.0, sink=0.0)
    for i in range(n):
        src = {b: mats[i][j].copy() for j, b in enumerate(low)}
        p = {b: m.copy() for b, m in src.items()}
        w = win[i]
        wrist = {s: J(src, s + "hand") for s in ("left", "right")}
        hand_R = {s: src[s + "hand"][:3, :3].copy() for s in ("left", "right")}
        foot = {s: J(src, s + "foot") for s in ("left", "right")}
        knee = {s: J(src, s + "leg") for s in ("left", "right")}
        foot_R = {s: src[s + "foot"][:3, :3].copy() for s in ("left", "right")}
        shoulder = {s: J(src, s + "arm") for s in ("left", "right")}
        elbow = {s: J(src, s + "forearm") for s in ("left", "right")}
        # the hands a little deeper or shallower with the stroke's own depth
        dz = -(scale[i] - 1) * sg["depth"] * max(0.0, sg["u"][i]) * w

        # ---- the hips' slow shift: the whole of him, then the legs back onto their knees and feet
        hip_mid = 0.5 * (J(p, "leftupleg") + J(p, "rightupleg"))
        hips0 = {s: J(p, s + "upleg") for s in ("left", "right")}
        fore = L.unit(np.cross([0, 0, 1.0], hips0["left"] - hips0["right"]))

        def shifted(roll, lift):
            mm = L.about(hip_mid, L.spin(fore, roll) @ L.spin([0, 0, 1.0], turn[i] * w))
            mm[:3, 3] += np.array([side[i] * w, (along[i] + HIP_ROCK * trunk[i]) * w, lift])
            return mm

        def miss(roll, lift):
            mm = shifted(roll, lift)
            return np.array([np.linalg.norm((mm @ np.append(hips0[s], 1.0))[:3] - knee[s]) - THIGH[s] for s in ("left", "right")])

        # the knees stay where they kneel: as the hips shift to one knee the pelvis rolls and rises just enough for
        # both thighs to reach (two unknowns, two thighs)
        x = np.zeros(2)
        base = miss(0.0, 0.0)
        for _ in range(5):
            e = miss(*x) - base * (1 - w)
            jac = np.stack([(miss(x[0] + 1e-5, x[1]) - miss(*x)) / 1e-5, (miss(x[0], x[1] + 1e-5) - miss(*x)) / 1e-5], 1)
            x = x - np.linalg.solve(jac, e)
        m = shifted(*x)
        for b in p:
            p[b] = m @ p[b]
        shoulder = {s: (m @ np.append(shoulder[s], 1.0))[:3] for s in shoulder}
        elbow = {s: (m @ np.append(elbow[s], 1.0))[:3] for s in elbow}
        for s in ("left", "right"):
            hip = J(p, s + "upleg")
            L.swing(p, s + "upleg", hip, L.turn(J(p, s + "leg") - hip, knee[s] - hip))
            for b in L.tree(s + "leg"):
                if b in src:
                    p[b] = src[b].copy()

        # ---- the trunk: sinking forward between the shoulders, as a wave up the back; a little twist; breath
        left = J(p, "leftarm") - J(p, "rightarm")
        left[2] = 0.0
        left = L.unit(left)
        before = {s: J(p, s + "shoulder") for s in ("left", "right")}
        hip_mid = 0.5 * (J(p, "leftupleg") + J(p, "rightupleg"))
        up_body = [b for b in L.tree("pelvis") if not any(b.startswith(s + x) for s in ("left", "right") for x in ("upleg", "leg", "foot", "toe"))]
        mh = L.about(hip_mid, L.spin(left, SINK_HIP * trunk[i] * w))
        for b in up_body:
            if b in p:
                p[b] = mh @ p[b]
        L.swing(p, "spine1", J(p, "spine1"), L.spin(left, SINK_LOW * lumbar[i] * w))
        L.swing(p, "spine2", J(p, "spine2"), L.spin(left, (SINK_MID * trunk[i] - breath[i] * 0.5) * w))
        L.swing(p, "spine3", J(p, "spine3"), L.spin(left, (SINK_TOP * top[i] - breath[i] * 0.5) * w) @ L.spin([0, 0, 1.0], TWIST * trunk[i] * w))
        sunk = 0.5 * sum(J(p, s + "shoulder") - before[s] for s in ("left", "right"))
        worst["sink"] = max(worst["sink"], float(np.linalg.norm(sunk)))

        # ---- the shoulders stay propped on the arms: the collarbones turn against the sunken trunk; the elbows give
        for s in ("left", "right"):
            # (never further from the hand than the old loop has it, so the hand always reaches its place; nearer by
            # no more than the elbow's give)
            wr = wrist[s] + [0, 0, dz]
            want = shoulder[s] + [0, 0, dz] + sunk * SHOULDER_RIDE
            d_old = np.linalg.norm(J(src, s + "arm") - wrist[s])
            d = float(np.clip(np.linalg.norm(want - wr), d_old - ELBOW_GIVE * max(0.0, trunk[i]) * w, d_old))
            root = J(p, s + "shoulder")
            # the collarbone's tip lies on a ball round its root and has to lie d from the hand: on the circle where
            # the two balls meet, at the point nearest to where it is wanted
            c = np.linalg.norm(J(p, s + "arm") - root)
            D = np.linalg.norm(wr - root)
            nrm = (wr - root) / D
            along_ = (c * c - d * d + D * D) / (2 * D)
            if c * c - along_ * along_ > 1e-10:
                centre = root + nrm * along_
                q = want - ((want - centre) @ nrm) * nrm
                want = centre + L.unit(q - centre) * math.sqrt(c * c - along_ * along_)
            else:
                want = wr + L.unit(want - wr) * d
            L.swing(p, s + "shoulder", root, L.turn(J(p, s + "arm") - root, want - root))
            sh = J(p, s + "arm")
            hint = elbow[s] - 0.5 * (shoulder[s] + wrist[s])
            L.limb(p, s + "arm", s + "forearm", s + "hand", wrist[s] + [0, 0, dz], hint)
            L.swing(p, s + "hand", J(p, s + "hand"), hand_R[s] @ p[s + "hand"][:3, :3].T)
            a, b_, c = J(p, s + "arm"), J(p, s + "forearm"), J(p, s + "hand")
            ang = math.degrees(math.acos(max(-1.0, min(1.0, L.unit(a - b_) @ L.unit(c - b_)))))
            worst["elbow"] = min(worst["elbow"], ang)
            worst["hand"] = max(worst["hand"], float(np.linalg.norm(c - (wrist[s] + [0, 0, dz]))))

        # ---- the head: hangs back while the trunk is ahead of it, then nods after it
        lag = (head[i] - trunk[i]) * HEAD_LAG + head[i] * HEAD_NOD
        L.swing(p, "neck", J(p, "neck"), L.spin(left, 0.45 * lag * w))
        L.swing(p, "head", J(p, "head"), L.spin(left, 0.55 * lag * w))

        for s in ("left", "right"):
            worst["foot"] = max(worst["foot"], float(np.linalg.norm(J(p, s + "foot") - foot[s])))
            worst["knee"] = max(worst["knee"], float(np.linalg.norm(J(p, s + "leg") - knee[s])))
        out.append(np.stack([p[b] for b in low]))
    out.append(out[0].copy())
    first = float(np.abs(out[0] - mats[0]).max())
    L.write_rtm(ANIM / name, names, out)
    print("%s: %d frames, %d strokes, depth %.0f mm (wander %.0f..%.0f)" % (name, len(out), sg["strokes"], sg["depth"] * 1000,
          sg["depth"] * scale.min() * 1000, sg["depth"] * scale.max() * 1000))
    print("  frame 0 against the old one: %.2g | hands off their place at most %.2f mm | feet %.2f mm, knees %.2f mm | "
          "elbows down to %.0f deg | the trunk sinks up to %.0f mm between the shoulders"
          % (first, worst["hand"] * 1000, worst["foot"] * 1000, worst["knee"] * 1000, worst["elbow"], worst["sink"] * (1 - SHOULDER_RIDE) * 1000))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-raised", action="store_true", help="do not run build_cpr_raised.py afterwards")
    args = ap.parse_args()
    for name in FILES:
        build(name)
    if not args.no_raised:
        print(subprocess.check_output([sys.executable, str(HERE / "build_cpr_raised.py")], text=True))


if __name__ == "__main__":
    main()
