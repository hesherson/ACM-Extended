"""The nitrile gloves' hand gestures: addons/acme_gloves/anim/acme_gloves_{on,off}{,_k}.rtm (2026-12-06, mavis:
"there should also be an animation of essentially just touching each hand as to put on gloves as well, and when
leaving a patient ... it should play the animation of ripping the gloves off").

Both arms only (mask ACME_GlovesArms), made against each stance's idle torso (the game's AmovPercMstpSnonWnonDnon, and
AmovPknlMstpSnonWnonDnon for the _k files), as tools/build_hangbag_arm_gesture.py does. Each arm is placed by two-bone
IK: the wrist goes to a target in front of the chest and the hand takes a target orientation; the elbow bends down
and out; the fingers keep their idle curl relative to the hand. Key poses (KEYS below, in the man's own axes: x his
right, y up, z forward, metres from the chest point in front of him) are blended into FRAMES frames; the first and
last frames are the idle arms, so the gesture eases in and out of whatever the arms were doing.

  on:  the left hand held out, the right pulls its cuff up the wrist; then the same the other way round.
  off: the right pinches the left glove at the cuff and rips it off forward; then the left the right's.

Run on the machine with the game: python tools/build_glove_gestures.py   (reads the game's anims_f_data.pbo)
Tune KEYS in game; the in-game check is by eye (hands meet at the wrists, no arm through the torso).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_hangbag_arm_gesture as hb  # noqa: E402  (pbo reader, BMTR reader, RTM writer, idle files)
import json  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "addons", "acme_gloves", "anim")
SKEL = json.load(open(os.path.join(HERE, "assets", "man_skeleton.json")))
FRAMES = 31

# the parent chain of both arms (hb.PARENT has the right arm and torso)
PARENT = dict(hb.PARENT)
for bone, parent in list(hb.PARENT.items()):
    if bone.startswith("right"):
        PARENT["left" + bone[5:]] = ("left" + parent[5:]) if parent and parent.startswith("right") else parent
hb.PARENT.update(PARENT)
ARM = {s: [b for b in PARENT if b.startswith(s) and b != s + "shoulder"] for s in ("left", "right")}
FINGERS = {s: [b for b in ARM[s] if b.startswith(s + "hand") and b != s + "hand"] for s in ("left", "right")}
TORSO = ["pelvis", "spine", "spine1", "spine2", "spine3", "leftshoulder", "rightshoulder"]


def bind(bone):
    """A bone's pivot in the animation's model space: x his right, y up, z forward (the skeleton json keeps x his
    left, backward, up)."""
    x, back, up = SKEL[bone]
    return np.array([-x, up, -back])


def unit(v):
    return v / np.linalg.norm(v)


def frame(axis, ref):
    """An orthonormal frame (columns) with its first axis along axis and its second toward ref."""
    a = unit(axis)
    b = unit(ref - a * (ref @ a))
    return np.stack([a, b, np.cross(a, b)], axis=1)


def hand_frame(side, R=np.eye(3)):
    """The hand's own frame (fingers, out of the back of the hand) for a turn R of the bind pose."""
    w = bind(side + "hand")
    f = R @ (bind(side + "handmiddle1") - w)
    across = R @ (bind(side + "handindex1") - bind(side + "handpinky1"))
    # cross(f, across) is the palm normal on the right hand (the bind fingers and thumb curl that way), so the back of
    # the hand is its negative there and the cross itself on the left
    back = np.cross(f, across) * (-1 if side == "right" else 1)
    return frame(f, back)


def wanted(side, fingers, back):
    """The hand turn that points its fingers along fingers with the back of the hand toward back."""
    return frame(fingers, back) @ hand_frame(side).T


def slerp(R0, R1, t):
    """Turn part way from R0 to R1."""
    D = R0.T @ R1
    ang = np.arccos(np.clip((np.trace(D) - 1) / 2, -1, 1))
    if ang < 1e-6:
        return R0
    k = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / (2 * np.sin(ang))
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    a = ang * t
    return R0 @ (np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K)


def twist_about(R, axis):
    """The part of the turn R that is a turn about axis (swing and twist: R = swing @ twist)."""
    w = np.sqrt(max(0.0, 1.0 + np.trace(R))) / 2
    if w < 1e-6:                                            # a half turn: its own axis
        vals, vecs = np.linalg.eigh((R + np.eye(3)) / 2)
        v = vecs[:, -1]
    else:
        v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (4 * w)
    p = v @ axis
    n = np.hypot(w, p)
    if n < 1e-9:
        return np.eye(3)
    ang = 2 * np.arctan2(p / n, w / n)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def ik(side, shoulder, R_shoulder, wrist, R_hand, idle):
    """The arm's bones (global turn and move) placing its wrist at wrist with the hand turned R_hand."""
    S0, E0, W0 = bind(side + "arm"), bind(side + "forearm"), bind(side + "hand")
    L1, L2 = np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0)
    d = wrist - shoulder
    dist = min(np.linalg.norm(d), (L1 + L2) * 0.999)
    d = unit(d)
    out = np.array([1.0 if side == "right" else -1.0, 0, 0])
    pole = unit(np.array([0, -1.0, -0.2]) + 0.6 * out)
    pole = unit(pole - d * (pole @ d))
    a = (L1 * L1 + dist * dist - L2 * L2) / (2 * dist)
    h = np.sqrt(max(L1 * L1 - a * a, 0))
    elbow = shoulder + d * a + pole * h
    wrist = shoulder + d * dist
    pose = {}
    # upper arm and forearm: their bind direction turned onto the new one, the bend toward the pole
    bind_pole = np.array([0, -1.0, 0])
    Ru = frame(elbow - shoulder, pole) @ frame(E0 - S0, bind_pole).T
    Rf = frame(wrist - elbow, pole) @ frame(W0 - E0, bind_pole).T
    for b in (side + "arm", side + "armroll"):
        pose[b] = (Ru, shoulder - Ru @ S0)
    pose[side + "forearm"] = (Rf, elbow - Rf @ E0)
    # the forearm's roll bone carries the hand's turn about the forearm's own line, as in the game's animations
    # (2026-12-06: with all of it on the hand bone the wrist wrung thin and the arm no longer matched what is worn)
    Rr = twist_about(R_hand @ Rf.T, unit(wrist - elbow)) @ Rf
    pose[side + "forearmroll"] = (Rr, elbow - Rr @ E0)
    pose[side + "hand"] = (R_hand, wrist - R_hand @ W0)
    # the fingers keep their idle hold, relative to the hand
    Rh_i, th_i = idle[side + "hand"]
    for b in FINGERS[side]:
        Rb, tb = idle[b]
        R = R_hand @ Rh_i.T @ Rb
        t = R_hand @ Rh_i.T @ (tb - th_i) + (wrist - R_hand @ W0)
        pose[b] = (R, t)
    return pose


def keys(kind):
    """Key poses: (time 0..1, {side: (wrist offset from the chest point, fingers direction, back-of-hand direction)})
    or None for the idle arms. x his right, y up, z forward."""
    X, Y, Z = np.eye(3)
    held_l = (np.array([-0.06, 0.0, 0.10]), unit(Z + 0.5 * X), Y)           # left hand out, palm down
    held_r = (np.array([0.06, 0.0, 0.10]), unit(Z - 0.5 * X), Y)
    # the other hand at the held hand's cuff: fingers across the wrist, back of the hand up and out
    at_l_cuff = (np.array([-0.02, 0.015, 0.0]), unit(-X + 0.3 * Z), unit(Y + 0.4 * X))
    at_r_cuff = (np.array([0.02, 0.015, 0.0]), unit(X + 0.3 * Z), unit(Y - 0.4 * X))
    pulled_l = (np.array([0.0, 0.02, -0.06]), unit(-X + 0.2 * Z), unit(Y + 0.4 * X))   # drawn back up the wrist
    pulled_r = (np.array([0.0, 0.02, -0.06]), unit(X + 0.2 * Z), unit(Y - 0.4 * X))
    if kind == "on":
        return [(0.0, None),
                (0.18, {"left": held_l, "right": at_l_cuff}),
                (0.36, {"left": held_l, "right": pulled_l}),
                (0.50, {"left": at_r_cuff, "right": held_r}),
                (0.70, {"left": pulled_r, "right": held_r}),
                (1.0, None)]
    ripped_l = (np.array([0.14, -0.10, 0.20]), unit(Z - 0.3 * Y), unit(Y + 0.4 * X))   # yanked off forward and down
    ripped_r = (np.array([-0.14, -0.10, 0.20]), unit(Z - 0.3 * Y), unit(Y - 0.4 * X))
    return [(0.0, None),
            (0.20, {"left": held_l, "right": at_l_cuff}),
            (0.34, {"left": held_l, "right": ripped_l}),
            (0.52, {"left": at_r_cuff, "right": held_r}),
            (0.66, {"left": ripped_r, "right": held_r}),
            (1.0, None)]


def build(kind, idle_name, out):
    idle = hb.read_bmtr(hb.pbo_file(hb.IDLE_PBO, idle_name))[1][0]
    g = {b: hb.glob(idle, b) for b in TORSO + ARM["left"] + ARM["right"]}
    shoulders = {s: g[s + "arm"][0] @ bind(s + "arm") + g[s + "arm"][1] for s in ("left", "right")}
    chest = (shoulders["left"] + shoulders["right"]) / 2 + np.array([0, -0.26, 0.21])
    idle_hand = {s: (g[s + "hand"][0] @ bind(s + "hand") + g[s + "hand"][1], g[s + "hand"][0]) for s in ("left", "right")}
    ks = keys(kind)
    # each key as wrist place and hand turn, per side
    solved = []
    for t, k in ks:
        per = {}
        for s in ("left", "right"):
            if k is None:
                per[s] = idle_hand[s]
            else:
                off, fingers, back = k[s]
                # an offset relative to the other hand's held place where that hand is held out
                base = chest
                other = "right" if s == "left" else "left"
                if np.linalg.norm(off) < 0.05 and k[other][0][2] > 0.05:
                    base = chest + k[other][0] - unit(k[other][1]) * 0.085    # the other glove's cuff
                per[s] = (base + off, wanted(s, fingers, back))
        solved.append((t, per))
    times = np.linspace(0, 1, FRAMES)
    poses = []
    for t in times:
        j = max(i for i, (tk, _) in enumerate(solved) if tk <= t + 1e-9)
        j = min(j, len(solved) - 2)
        (t0, a), (t1, b) = solved[j], solved[j + 1]
        f = (t - t0) / (t1 - t0)
        f = f * f * (3 - 2 * f)
        pose = dict(g)
        if not (f == 0 and ks[j][1] is None) and not (f == 1 and ks[j + 1][1] is None):
            for s in ("left", "right"):
                wrist = a[s][0] * (1 - f) + b[s][0] * f
                R = slerp(a[s][1], b[s][1], f)
                pose.update(ik(s, shoulders[s], g[s + "shoulder"][0], wrist, R, g))
        poses.append(pose)
    hb.write_rtm(out, hb.rtm_names(), list(times), poses)
    return chest


def main():
    os.makedirs(OUT, exist_ok=True)
    for suffix, idle_name in hb.IDLE.items():
        for kind in ("on", "off"):
            out = os.path.join(OUT, "acme_gloves_%s%s.rtm" % (kind, suffix))
            chest = build(kind, idle_name, out)
            print(os.path.basename(out), FRAMES, "frames; chest point", np.round(chest, 3))


if __name__ == "__main__":
    sys.exit(main())
