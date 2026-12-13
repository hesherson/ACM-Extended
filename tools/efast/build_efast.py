"""ACME eFAST (dev only): builds the addon acme_efast from _review/efast-dev/source/acme_efast.

Made from _review/efast-proof/tools/build_reach2.py (proof 2). It writes into source/acme_efast/data:
  r0..r23.rtm, phone.rtm   right arm reaching to 6 x 4 places over the chest box + left arm holding the phone
                           LOW AND TO THE LEFT of the medic's view (proof 2 held it over the chest)
  probe.p3d                placeholder probe (contact face at the origin, orange ridge = index marker)
  nodes.sqf                the chest box, the reach places, the phone's place, the rib map tables
  img/*_co.paa             placeholder ultrasound tiles, loaded by key view_state_frame
  ui/ultrasound_ca.paa     inventory picture
and source/acme_efast/CfgGestures.hpp, then packs source/acme_efast into
@acme_efast_dev/addons/acme_efast.pbo (plain PBO, config not binarized, #include lines put in place by this tool),
together with web/efast_panel.html (the panel's live renderer, made by web/build_panel.py) as ui/efast_panel.html.

Axes here: x his right, y up, z forward (the binarized RTMs' own). The provider's SQF model axes are [x, z, y].
Reads the mod source and the game's files (run with python -B: nothing is written there); writes only inside
_review/efast-dev.
"""
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROOF = Path("F:/ACM-Extended/_review/efast-proof/tools")
sys.path.insert(0, str(PROOF))
import build_reach as B      # noqa: E402
H = B.H
unit, rot, rot_to, ap = B.unit, B.rot, B.rot_to, B.ap

MOD = ROOT / "@acme_efast_dev"
WORK = HERE / "out"
SRCDIR = ROOT / "source" / "acme_efast"
DATA = SRCDIR / "data"
PFX = "acme_efast"
# the medic's view: the camera sits CAM_ALONG m from his head point toward the box centre, CAM_UP m higher
HEAD_SQF = (0.063, 0.826, 0.737)      # his head point in ACME_CPR_Hold, his own axes (proof 2 log)
CAM_ALONG, CAM_UP, CAM_FOV = 0.16, 0.04, 0.8
PHONE_SQF = (-0.26, 0.63, 0.36)       # where the left hand holds the phone, his own axes (tools/layout2.py)
GAME = Path("F:/Program Files (x86)/Steam/steamapps/common/Arma 3")
IMG2PAA = Path("F:/Program Files (x86)/Steam/steamapps/common/Arma 3 Tools/ImageToPAA/ImageToPAA.exe")

# ---- the box and its landmarks (PROVISIONAL), cm along the trunk from the sternal notch, toward the feet -------
V_NOTCH = 0.110                  # sternal notch, m toward the head from spine3 (read off proof 1's stills: collar)
TOP_DROP = 1.5                   # the box's top edge: just below the clavicles' inner ends
MARGIN = [(0, 17.0), (8, 17.5), (25, 21.0), (45, 24.5), (65, 27.5), (80, 29.0), (90, 29.0), (105, 27.5), (180, 27.5)]
TH_MAX = 105.0                   # degrees round the trunk axis to each side: the posterior axillary line
COLS = (-70.0, -42.0, -14.0, 14.0, 42.0, 70.0)   # over the part of the chest the lying arms leave free (about +-84)
ROWF = (0.875, 0.625, 0.375, 0.125)       # fraction of the box's local height, row 0 at the top
GRIP_UP = 0.075
TAIL = 0.12                      # the probe's length; its tail stays 1.5 cm over the ground
AXIS_R, AXIS_N = 0.014, 0.025    # the trunk axis (pelvis-neck line) from spine3: toward his right, toward the front
SKIN = -0.008                    # the skin against the fire geometry along the normal (calibrated in the run)

# the "righthand" memory point on the hand bone (bind space), fitted by diag_handpoint.py
HAND_POINT = np.array([0.6944, -0.0392, -0.0203])


def margin(th):
    a = abs(th)
    for (t0, d0), (t1, d1) in zip(MARGIN, MARGIN[1:]):
        if a <= t1:
            return d0 + (d1 - d0) * (a - t0) / (t1 - t0)
    return MARGIN[-1][1]


def v_top(th):
    return V_NOTCH - TOP_DROP / 100


def v_bot(th):
    return V_NOTCH - margin(th) / 100


# ---- the chest as proof 1 measured it, in the provider's SQF axes [right, forward, up] -----------------------------
def chest_model():
    res = (PROOF.parent / "results.txt").read_text().splitlines()
    fr = next(ln for ln in res if "frame|origin" in ln)
    vec = lambda key: np.array([float(x) for x in re.search(key + r" \[([^\]]+)\]", fr).group(1).split(",")])  # noqa: E731
    rw, upw, nw = vec("right"), vec(r"\|up"), vec("normal")
    upw = unit(upw)
    rw = unit(rw - upw * (rw @ upw))
    nw = np.cross(upw, rw)
    rh = unit([rw[0], rw[1], 0.0])
    face = -rh
    right = np.array([face[1], -face[0], 0.0])
    to_p = lambda v: np.array([v @ right, v @ face, v[2]])       # noqa: E731
    r, up, n = to_p(rw), to_p(upw), to_p(nw)
    stern = np.array([0.038, 0.739, 0.176])                     # spine3 + up * -0.063 + n * 0.12
    O = stern + up * 0.063 - n * 0.12
    prof = [155, 155, 147, 138, 133, 129, 128, 122, 115, 112, 111, 112, 117, 124, 135, 139, 145, 154, 168, 173, 171]
    prof = np.array(prof) / 1000.0
    prof = np.convolve(np.pad(prof, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
    pth = np.arange(-90, 91, 9.0)
    pts = {}
    for ln in res:
        m = re.search(r"gridm\|fixed\|(\d)\|skin \[([^\]]+)\]", ln)
        if m:
            pts[int(m.group(1))] = np.array([float(x) for x in m.group(2).split(",")])
    rows = (0.027, -0.083, -0.193)
    ratio = np.zeros((3, 3))
    for i, p in pts.items():
        v = rows[i // 3]
        a1 = O + up * v + n * 0.005
        d = p - a1
        th = np.degrees(np.arctan2(d @ r, d @ n))
        rho = np.hypot(d @ r, d @ n)
        ratio[i // 3, i % 3] = rho / np.interp(th, pth, prof)
    print("chest model: radius of proof 1's 9 points against the mid-row profile\n", np.round(ratio, 3))

    def rho1(th, v):
        k_rows = [np.interp(th, (-64.8, 0.0, 64.8), ratio[j]) for j in range(3)]
        vv = np.clip(v, -0.26, 0.10)
        if vv >= -0.083:
            k = k_rows[1] + (k_rows[0] - k_rows[1]) * (vv + 0.083) / 0.11
        else:
            k = k_rows[1] + (k_rows[2] - k_rows[1]) * (-0.083 - vv) / 0.11
        return np.interp(th, pth, prof) * np.clip(k, 0.75, 1.25)

    th1 = np.arange(-150, 150.01, 0.5)

    def point(th2, v):
        """Skin point at the angle th2 round the trunk axis (the pelvis-neck line), v along it."""
        a1 = O + up * v + n * 0.005
        a2 = O + up * v + r * AXIS_R + n * AXIS_N
        P = np.array([a1 + (n * np.cos(np.radians(t)) + r * np.sin(np.radians(t))) * rho1(t, v) for t in th1])
        ang = np.degrees(np.unwrap(np.arctan2((P - a2) @ r, (P - a2) @ n)))
        return np.array([np.interp(th2, ang, P[:, k]) for k in range(3)])

    def normal(th2, v):
        a2 = O + up * v + r * AXIS_R + n * AXIS_N
        N = np.cross(point(th2 + 5, v) - point(th2 - 5, v), point(th2, v + 0.02) - point(th2, v - 0.02))
        N = unit(N)
        return N if N @ (point(th2, v) - a2) > 0 else -N

    return dict(O=O, r=r, up=up, n=n, point=point, normal=normal)


def chest_measured():
    """The chest as pass 2's first run measured it (tools/run1_surface.txt) and as fn.sqf fits it (tools/run1_fit.txt,
    written by tools/dryrun.py), in the provider's SQF axes. The same formulas as EFP_pt / EFP_surfAt."""
    fr = next(ln for ln in (PROOF / "run1_surface.txt").read_text().splitlines() if "frame|origin" in ln)
    vec = lambda key: np.array([float(x) for x in re.search(key + r" \[([^\]]+)\]", fr).group(1).split(",")])  # noqa: E731
    ow, rw, upw = vec("ASL"), vec("right"), unit(vec(r"\|up"))
    rw = unit(rw - upw * (rw @ upw))
    nw = np.cross(upw, rw)
    rh = unit([rw[0], rw[1], 0.0])
    face = -rh
    right = np.array([face[1], -face[0], 0.0])
    med = ow + upw * -0.063 + rh * 0.733 - right * 0.021
    med[2] = 5.0                                               # the VR ground
    to_p = lambda v: np.array([v @ right, v @ face, v[2]])       # noqa: E731
    r, up, n = to_p(rw), to_p(upw), to_p(nw)
    O = to_p(ow - med)
    rows = {}
    for ln in (PROOF / "run1_fit.txt").read_text().splitlines():
        m = re.search(r"fitted\|(\d+)\|\[(.*)\]", ln)
        if m:
            rows[int(m.group(1))] = [float(x) / 10000 for x in m.group(2).split(",")]
    G = np.array([rows[j] for j in range(len(rows))])
    nv, nth = G.shape
    print("chest measured: spine3 in the provider's axes", np.round(O, 3), "sternum point",
          np.round(O - up * 0.063 + n * 0.12, 3), "(proof 1: 0.038 0.739 0.176)")

    def rho(th, v):
        x = min(max((th + 125.0) / 5.0, 0.0), nth - 1.001)
        y = min(max((v + 0.28) / 0.02, 0.0), nv - 1.001)
        i, j = int(x), int(y)
        fx, fy = x - i, y - j
        return (G[j, i] * (1 - fx) + G[j, i + 1] * fx) * (1 - fy) + (G[j + 1, i] * (1 - fx) + G[j + 1, i + 1] * fx) * fy

    def point(th, v):
        q = rho(th, v)
        t = np.radians(th)
        return O + r * (AXIS_R + q * np.sin(t)) + n * (AXIS_N + q * np.cos(t)) + up * v

    def normal(th, v):
        N = unit(np.cross(point(th, v + 0.02) - point(th, v - 0.02), point(th + 5, v) - point(th - 5, v)))
        t = np.radians(th)
        return N if N @ (n * np.cos(t) + r * np.sin(t)) > 0 else -N

    return dict(O=O, r=r, up=up, n=n, point=point, normal=normal)


def probe_axis(P, N):
    """The probe's own axis: the skin normal, lifted where its tail would go under the ground."""
    s = (0.015 - P[2]) / TAIL
    if N[2] >= s:
        return N
    hz = unit([N[0], N[1], 0.0])
    return np.array([0.0, 0.0, s]) + hz * np.sqrt(max(1 - s * s, 0.0))


FINGERS = B.FINGERS
RIGID = {"handring"}             # never turns in the game's animations: rides on the hand


def main():
    WORK.mkdir(exist_ok=True)
    MOD.joinpath("addons").mkdir(parents=True, exist_ok=True)
    for d in (DATA, DATA / "img", DATA / "ui"):
        d.mkdir(parents=True, exist_ok=True)
    for b, p in list(H.PARENT.items()):
        if b.startswith("right"):
            H.PARENT["left" + b[5:]] = ("left" + p[5:]) if p.startswith("right") else p

    cpr_in = B.read_rtm(B.ANIM / "acme_cpr_in.rtm")
    loop = B.read_rtm(B.ANIM / "acme_cpr_loop.rtm", maxframes=40, step=5)
    base = loop[0]
    frames = cpr_in + loop
    game = [fr for k in ("in", "loop", "out") for fr in H.read_bmtr(H.pbo_file(H.PBO, H.SRC % k))[1]]
    grip_fr = H.read_bmtr(H.pbo_file(H.IDLE_PBO, H.GRIP))[1][0]

    # finger joints in bind space (right hand; the left hand's are their mirror image)
    piv = {}
    for b in FINGERS:
        if b in RIGID:
            continue
        A = np.vstack([np.eye(3) - fr["right" + b][0] for fr in game + [grip_fr]])
        Bv = np.concatenate([fr["right" + b][1] for fr in game + [grip_fr]])
        sol, _res, _rk, sv = np.linalg.lstsq(A, Bv, rcond=None)
        assert sv[1] > 1.0, (b, sv)
        piv[b] = sol

    J = {}
    for side in ("right", "left"):
        J[side] = dict(
            C=B.joint("spine3", side + "shoulder", frames), S=B.joint(side + "shoulder", side + "arm", frames),
            E=B.joint(side + "arm", side + "forearm", frames), W=B.joint(side + "forearm", side + "hand", frames),
            I=B.joint(side + "hand", side + "handindex1", frames), P=B.joint(side + "hand", side + "handpinky1", frames),
            M1=B.joint(side + "hand", side + "handmiddle1", frames))

    def rotvec_scale(R, c):
        ang = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
        if ang < 1e-6:
            return np.eye(3)
        ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(ang))
        return rot(ax, ang * c)

    def finger_pose(side, Mh, curl, thumb=None, index_like_middle=False):
        """Finger bones on a hand: the rifle grip's joint turns made a fraction of the way, each about its own joint."""
        mir = np.eye(3) if side == "right" else H.MIRROR
        out = {side + "hand": Mh}
        for b in FINGERS:                                   # parents come first in FINGERS
            par = H.PARENT["right" + b][5:]
            Mp = out[side + par]
            if b in RIGID:
                out[side + b] = Mp
                continue
            src = b.replace("index", "middle") if index_like_middle else b
            Rl = grip_fr[side + src][0]
            if side == "left" and index_like_middle:
                Rl = mir @ grip_fr["right" + src][0] @ mir
            c = thumb if (thumb is not None and "thumb" in b) else curl
            Lb = rotvec_scale(Rl, c)
            pb = mir @ piv[b]
            Rn = Mp[0] @ Lb
            out[side + b] = (Rn, ap(Mp, pb) - Rn @ pb)
        return out

    # ---- the probe hold: finger pads flat on one broad face, thumb on the other (right hand, bind space) -----------
    Wb = J["right"]["W"]
    g_bind = unit(J["right"]["M1"] - Wb)
    k_bind = unit(J["right"]["P"] - J["right"]["I"])
    k_bind = unit(k_bind - g_bind * (k_bind @ g_bind))
    p_bind = -np.cross(g_bind, k_bind)
    HOLD_CURL, HOLD_THUMB = 0.2, 0.45
    fb = finger_pose("right", (np.eye(3), np.zeros(3)), HOLD_CURL, HOLD_THUMB, True)

    def tip_of(f):
        p3, p2 = piv["hand%s3" % f], piv["hand%s2" % f]
        return ap(fb["righthand%s3" % f], p3 + unit(p3 - p2) * 0.025)

    j2 = [ap(fb["righthand%s2" % f], piv["hand%s2" % f]) for f in ("index", "middle")]
    tips = [tip_of("index"), tip_of("middle")]
    a_bind = unit((tips[0] - j2[0]) + (tips[1] - j2[1]))                 # the way the finger ends point
    nf_bind = unit(p_bind - a_bind * (p_bind @ a_bind))                  # from the finger pads into the probe
    anchor = (j2[0] + j2[1]) / 2
    s_tip = max((t - anchor) @ a_bind for t in tips)
    def held_at(half):
        """The point of the hand that sits on the probe's axis 7.5 cm from its face, for a probe this thick."""
        hb = anchor + nf_bind * (0.008 + half) + a_bind * (s_tip + 0.03 - GRIP_UP)
        return hb + k_bind * (-0.016 - (hb - Wb) @ k_bind)

    held_bind = held_at(0.015)
    print("probe hold in the hand's frame (g, k, p) cm: held point %s, fingers point %s, thumb tip %s" % (
        np.round([(held_bind - Wb) @ g_bind * 100, (held_bind - Wb) @ k_bind * 100, (held_bind - Wb) @ p_bind * 100], 1),
        np.round([a_bind @ g_bind, a_bind @ k_bind, a_bind @ p_bind], 2),
        np.round([(tip_of("thumb") - held_bind) @ a_bind * 100, (tip_of("thumb") - held_bind) @ k_bind * 100,
                  (tip_of("thumb") - held_bind) @ nf_bind * 100], 1)))

    def solve(side, pose, centre, h_pref, blend, palm_pref, pole_pref, curl, along, off, probe=None):
        """Arm to a hand that holds something whose centre is at `centre` (as build_reach.py; fingers fixed).
        probe = (axis from the contact face to the tail, broad face normal): the pinch hold above is used."""
        j = J[side]
        sgn = 1.0 if side == "right" else -1.0
        mir = np.eye(3) if side == "right" else H.MIRROR
        L1 = np.linalg.norm(j["E"] - j["S"])
        L2 = np.linalg.norm(j["W"] - j["E"])
        g_b = unit(j["M1"] - j["W"])
        k_b = unit(j["P"] - j["I"])
        k_b = unit(k_b - g_b * (k_b @ g_b))
        p_b = -sgn * np.cross(g_b, k_b)
        s0, e0, w0 = ap(base[side + "arm"], j["S"]), ap(base[side + "forearm"], j["E"]), ap(base[side + "hand"], j["W"])
        m0 = unit(np.cross(e0 - s0, w0 - e0))
        jc = ap(base["spine3"], j["C"])

        def frame(a, hinge):
            a = unit(a)
            hinge = unit(hinge - a * (hinge @ a))
            return np.column_stack([a, hinge, np.cross(a, hinge)])

        Wt = centre + np.array([0.0, 0.1, 0.0])
        face_fix = [None]
        hb = None
        for _ in range(60):
            Msh = pose[side + "shoulder"]
            s = ap(Msh, j["S"])
            short = np.linalg.norm(Wt - s) - (L1 + L2) * 0.985
            if short > 0:
                ang = min(np.radians(25), short / np.linalg.norm(s - jc) * 1.6)
                Rr = rot(np.cross(s - jc, Wt - jc), ang)
                Msh = (Rr @ Msh[0], Rr @ (Msh[1] - jc) + jc)
                s = ap(Msh, j["S"])
            d = Wt - s
            dist = np.linalg.norm(d)
            reach = (L1 + L2) * 0.995
            Wk = s + d / dist * min(dist, reach)
            dist = min(dist, reach)
            dn = (Wk - s) / dist
            a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
            hh = np.sqrt(max(L1 * L1 - a * a, 0.0))
            perp = np.asarray(pole_pref, float)
            perp = perp - dn * (perp @ dn)
            e = s + dn * a + unit(perp) * hh
            fa = unit(Wk - e)
            m = unit(np.cross(e - s, Wk - e))
            Ra = frame(e - s, m) @ frame(j["E"] - j["S"], base[side + "arm"][0].T @ m0).T
            Rf = frame(Wk - e, m) @ frame(j["W"] - j["E"], base[side + "forearm"][0].T @ m0).T
            if probe is None:
                h = fa if h_pref is None else unit(blend * unit(h_pref) + (1 - blend) * fa)
                Rh = rot_to(Rf @ g_b, h) @ Rf
                p0 = Rh @ p_b
                want = np.asarray(palm_pref, float)
                want = want - h * (want @ h)
                tau = np.arctan2(h @ np.cross(p0, want), p0 @ want)
                Rh = rot(h, tau) @ Rh
                p = Rh @ p_b
                Wt_new = centre - (along * h + off * p)
            else:
                axis, broad, narrow, which = probe
                _sc, nf_t, half = [(0, broad, 0.015), (0, -broad, 0.015), (0, narrow, 0.026), (0, -narrow, 0.026)][which]
                face_fix[0] = (0, nf_t, half)
                hb = held_at(half)
                fa_ip = unit(fa - nf_t * (fa @ nf_t))
                bl = blend if (-axis) @ fa_ip > 0 else 0.15
                a_t = bl * (-axis) + (1 - bl) * fa_ip
                a_t = unit(a_t - nf_t * (a_t @ nf_t))
                Rh = np.column_stack([a_t, nf_t, np.cross(a_t, nf_t)]) @ np.column_stack([a_bind, nf_bind, np.cross(a_bind, nf_bind)]).T
                h = Rh @ g_b
                p = Rh @ p_b
                Wt_new = centre - Rh @ (hb - Wb)
            done = np.linalg.norm(Wt_new - Wt) < 1e-5
            Wt = Wt + 0.6 * (Wt_new - Wt)
            if done:
                break
        out = {side + "shoulder": Msh}
        out[side + "arm"] = out[side + "armroll"] = (Ra, s - Ra @ j["S"])
        out[side + "forearm"] = (Rf, e - Rf @ j["E"])
        Mh = (Rh, Wk - Rh @ j["W"])
        if probe is None:
            out.update(finger_pose(side, Mh, curl))
        else:
            out.update(finger_pose(side, Mh, HOLD_CURL, HOLD_THUMB, True))
        D = Rh @ Rf.T
        pp = unit(np.cross(fa, [0.3, 0.9, 0.2]))
        q = D @ pp
        q = q - fa * (q @ fa)
        tw = np.arctan2(fa @ np.cross(pp, q), pp @ q)
        Rr = rot(fa, tw) @ Rf
        out[side + "forearmroll"] = (Rr, e - Rr @ j["E"])
        held = Wk + along * h + off * p if probe is None else Wk + Rh @ (hb - Wb)
        bend = np.degrees(np.arccos(np.clip(fa @ h, -1, 1)))
        flex = 180 - np.degrees(np.arccos(np.clip(unit(e - s) @ unit(e - Wk), -1, 1)))
        # the worst finger joint: where the bone puts its joint against where its parent puts it
        gap = 0.0
        for b in FINGERS:
            if b in RIGID:
                continue
            par = H.PARENT["right" + b][5:]
            pb = mir @ piv[b]
            gap = max(gap, np.linalg.norm(ap(out[side + b], pb) - ap(out[side + par], pb)))
        return out, dict(miss=float(np.linalg.norm(held - centre)), wrist_bend=bend, twist=np.degrees(tw), elbow_flex=flex,
                         grip=held, wrist=Wk, elbow=e, shoulder=s, hand_dir=h, palm=p, joint_gap=gap,
                         face=None if probe is None else ("broad" if face_fix[0][2] < 0.02 else "narrow"),
                         hand_point=ap(Mh, mir @ HAND_POINT))

    sqf = lambda v: [round(float(v[0]), 4), round(float(v[2]), 4), round(float(v[1]), 4)]     # noqa: E731
    tool = lambda v: np.array([v[0], v[2], v[1]])                                             # noqa: E731

    # ---- the left arm and the phone: in view when the provider looks down at the chest ---------------------------
    head = tool(np.array(HEAD_SQF))                          # his head point in the kneel (proof 1's log)
    ls = ap(base["leftshoulder"], J["left"]["S"])
    phone_at = tool(PHONE_SQF)
    left, ln = solve("left", base, phone_at, None, 0.0, head - phone_at, [-0.8, -0.3, -0.5], 0.30, 0.08, 0.02)
    print("left shoulder", np.round(ls, 3), "phone", np.round(ln["grip"], 3), "miss %.3f" % ln["miss"],
          "flex %.0f twist %.0f palm %s hand %s joint gap %.4f" % (ln["elbow_flex"], ln["twist"], np.round(ln["palm"], 2),
                                                                  np.round(ln["hand_dir"], 2), ln["joint_gap"]))

    names = H.rtm_names()
    files = []

    def emit(name, overrides):
        pose = dict(base)
        pose.update(overrides)
        path = DATA / name
        H.write_rtm(str(path), names, [0.0, 1.0], [pose, pose])
        files.append(name)

    emit("phone.rtm", left)

    # ---- the right arm: 4 x 4 over the box ---------------------------------------------------------------------------
    C = chest_measured() if (PROOF / "run1_fit.txt").exists() else chest_model()
    nodes = []
    report = []
    k = 0
    for f in ROWF:
        for th in COLS:
            v = v_bot(th) + f * (v_top(th) - v_bot(th))
            P = C["point"](th, v)
            N = C["normal"](th, v)
            Na = probe_axis(P, N)
            Ps = P + N * SKIN
            grip = Ps + Na * GRIP_UP
            mk = unit(C["up"] - Na * (C["up"] @ Na))             # the marker side: toward his head (longitudinal)
            best = None
            for which in range(4):                               # the probe face the finger pads lie on
                cand = solve("right", base, tool(grip), None, 0.5, [0.0, -0.6, -0.8], [0.8, -0.2, -0.6], 0.0, 0.0, 0.0,
                             probe=(tool(Na), tool(np.cross(Na, mk)), tool(mk), which))
                palm_up = max(0.0, cand[1]["palm"] @ np.array([0.0, 1.0, 0.0]))
                tw = cand[1]["twist"]
                over = max(0.0, -30.0 - tw, tw - 140.0)            # the forearm cannot turn that far
                cost = cand[1]["miss"] * 10 + cand[1]["wrist_bend"] / 100 + (0.15 if which > 1 else 0.0) + palm_up + over / 40
                if best is None or cost < best[0]:
                    best = (cost, cand)
            right, rn = best[1]
            both = dict(left)
            both.update(right)
            emit("r%d.rtm" % k, both)
            print("r%-2d th %+6.1f v %+.3f skin %s n %s miss %.3f wrist bend %2.0f twist %4.0f flex %3.0f joint gap %.4f" % (
                k, th, v, np.round(P, 3), np.round(Na, 2), rn["miss"], rn["wrist_bend"], rn["twist"], rn["elbow_flex"],
                rn["joint_gap"]), rn["face"])
            assert rn["joint_gap"] < 0.002
            nodes.append("[%g, %.4f, %s, %s, %s, %.4f]" % (th, v, sqf(rn["grip"]), sqf(rn["hand_point"]),
                                                          [round(float(x), 4) for x in grip], rn["miss"]))
            report.append(dict(i=k, th=th, v=round(v, 4), skin=[round(float(x), 4) for x in P],
                               normal=[round(float(x), 4) for x in Na], miss=round(rn["miss"], 4),
                               wrist_bend=round(float(rn["wrist_bend"]), 1), elbow_flex=round(float(rn["elbow_flex"]), 1)))
            k += 1
    (WORK / "reach_expected.json").write_text(json.dumps(report, indent=1))

    # the same check proof 1 failed, on the files as written
    for name in ("r5.rtm", "r0.rtm", "phone.rtm"):
        fr = B.read_rtm(DATA / name)[0]
        for sd, mir in (("right", np.eye(3)), ("left", H.MIRROR)):
            worst = max(np.linalg.norm(ap(fr[sd + b], mir @ piv[b]) - ap(fr[sd + H.PARENT["right" + b][5:]], mir @ piv[b]))
                        for b in FINGERS if b not in RIGID)
            print("written", name, sd, "worst finger joint gap %.4f m" % worst)

    # ---- data for the scripts -----------------------------------------------------------------------------------------
    ph_c = ln["grip"] + ln["palm"] * 0.012
    S_RIB = {2: 5.0, 3: 7.7, 4: 10.4, 5: 13.0, 6: 15.3, 7: 17.0}                 # at the sternum, cm under the notch
    M_RIB = {2: 3.8, 3: 6.5, 4: 9.3, 5: 12.3, 6: 15.4, 7: 18.6, 8: 21.9, 9: 25.2, 10: 28.5}   # at the mid-axillary line
    P = "ACME_EFAST_"
    data = "// written by tools/build_efast.py: do not edit\n"
    data += "%svN = %g; %stopDrop = %g; %sthMax = %g; %saxisR = %g; %saxisN = %g; %sskinDefault = %g;\n" % (
        P, V_NOTCH, P, TOP_DROP / 100, P, TH_MAX, P, AXIS_R, P, AXIS_N, P, SKIN)
    data += "%smarginTab = %s;\n" % (P, [[a, d / 100] for a, d in MARGIN])
    data += "%sgripUp = %g; %stailLen = %g;\n" % (P, GRIP_UP, P, TAIL)
    data += "// per reach pose: angle, v, where the pose holds the probe, where it puts the hand's memory point (both in the\n"
    data += "// provider's own axes), the grip point it was built for, how far the arm falls short of it\n"
    data += "%snodes = [\n    " % P + ",\n    ".join(nodes) + "\n];\n"
    data += "%sphonePose = [%s, %s, %s];\n" % (P, sqf(ph_c), sqf(ln["hand_dir"]), sqf(ln["palm"]))
    data += "%sheadPoint = %s; %scamAlong = %g; %scamUp = %g; %scamFov = %g;\n" % (P, list(HEAD_SQF), P, CAM_ALONG, P, CAM_UP, P, CAM_FOV)
    data += "// PROVISIONAL rib map (proof 2, tools/build_overlay.py): cm under the sternal notch, index = rib number\n"
    data += "%sribS = %s;\n" % (P, [S_RIB.get(k, 0) for k in range(11)])
    data += "%sribM = %s;\n" % (P, [M_RIB.get(k, 0) for k in range(11)])
    (DATA / "nodes.sqf").write_text(data)

    # ---- the probe model (placeholder) ----------------------------------------------------------------------------------
    col, PModel = B.col, B.PModel
    m = PModel()
    m.roundbox([0, 0.0675, 0], [0, 1, 0], [0, 0, 1], 0.0525, 0.025, 0.015, col(0.33, 0.34, 0.36), sides=16, power=6.0)
    m.roundbox([0, 0.0075, 0], [0, 1, 0], [0, 0, 1], 0.0075, 0.025, 0.015, col(0.03, 0.10, 0.32), sides=16, power=6.0)
    orange = col(0.55, 0.20, 0.01)
    m.roundbox([0.0262, 0.066, 0], [0, 1, 0], [0, 0, 1], 0.052, 0.0022, 0.0055, orange, sides=8, power=4.0)   # the ridge
    m.roundbox([0.0165, 0.1208, 0], [0, 1, 0], [0, 0, 1], 0.0012, 0.0085, 0.0148, orange, sides=8, power=6.0)  # top, marker half
    B.write(DATA / "probe.p3d", [m.level(1.0, B.RES_PROPS)])

    # ---- placeholder tiles and the inventory picture ----------------------------------------------------------------------
    import tiles
    tiles.build(DATA, WORK, IMG2PAA)

    # ---- gestures config ------------------------------------------------------------------------------------------------
    arms = lambda side: ", ".join('"%s%s", 1' % (side, b) for b in (        # noqa: E731
        "Shoulder", "Arm", "ArmRoll", "ForeArm", "ForeArmRoll", "Hand", "HandRing", "HandPinky1", "HandPinky2",
        "HandPinky3", "HandRing1", "HandRing2", "HandRing3", "HandMiddle1", "HandMiddle2", "HandMiddle3",
        "HandIndex1", "HandIndex2", "HandIndex3", "HandThumb1", "HandThumb2", "HandThumb3"))
    states = ["ACME_EFAST_R%d" % i for i in range(len(COLS) * len(ROWF))]
    acts = "".join('        %s[] = {"%s", "Gesture"};\n' % (s, s) for s in states + ["ACME_EFAST_Phone"])
    st = ""
    for i, s in enumerate(states):
        others = ", ".join('"%s", 0.02' % o for o in states if o != s)
        st += ('        class %s: ACME_EFAST_Phone {\n            file = "\\%s\\data\\r%d.rtm";\n            mask = "ACME_EFAST_Arms";\n'
               '            interpolateTo[] = {%s, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};\n        };\n' % (s, PFX, i, others))
    cfg = '''// written by tools/build_efast.py: do not edit
class CfgMovesBasic {
    class ManActions {
%s    };
};
class CfgGesturesMale {
    class Default;
    class BlendAnims {
        ACME_EFAST_ArmL[] = {%s};
        ACME_EFAST_Arms[] = {%s, %s};
    };
    class States {
        class GestureFreezeStand;
        class ACME_EFAST_Phone: GestureFreezeStand {
            file = "\\%s\\data\\phone.rtm";
            mask = "ACME_EFAST_ArmL";
            looped = 1;
            speed = -1000000;
            disableWeapons = 1;
            enableOptics = 0;
            canPullTrigger = 0;
            leftHandIKCurve[] = {0};
            rightHandIKCurve[] = {0};
            connectTo[] = {};
            interpolateTo[] = {%s, "GestureEmpty", 0.1};
        };
%s    };
};
''' % (acts, arms("Left"), arms("Right"), arms("Left"), PFX, ", ".join('"%s", 0.02' % s for s in states), st)
    (SRCDIR / "CfgGestures.hpp").write_text(cfg)
    pack()


def pack():
    """source/acme_efast -> @acme_efast_dev/addons/acme_efast.pbo; #include lines of config.cpp are put in place."""
    def inline(path):
        out = []
        for ln in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r'\s*#include\s+"([^"]+)"', ln)
            out.append(inline(path.parent / m.group(1)) if m else ln)
        return "\n".join(out)

    files = [("config.cpp", (inline(SRCDIR / "config.cpp") + "\n").encode("utf-8"))]
    for p in sorted(SRCDIR.rglob("*")):
        rel = p.relative_to(SRCDIR).as_posix()
        # *.passN: earlier versions kept beside the files they were replaced by (pass 5), never packed
        if p.is_file() and rel != "config.cpp" and not rel.endswith(".hpp") and not rel.endswith(".png") \
                and not re.search(r"\.pass\d+$", rel):
            files.append((rel.replace("/", chr(92)), p.read_bytes()))
    # the scan panel's live picture (pass 4b): source/acme_efast/ui/efast_panel.html, a copy of the page
    # web/build_panel.py made (packed by the walk above); the web/ page only when that copy is missing
    if not (SRCDIR / "ui" / "efast_panel.html").is_file():
        files.append(("ui" + chr(92) + "efast_panel.html", (ROOT / "web" / "efast_panel.html").read_bytes()))
    out = b"\x00" + struct.pack("<5I", 0x56657273, 0, 0, 0, 0) + b"prefix\x00" + PFX.encode() + b"\x00\x00"
    for nm, d in files:
        out += nm.encode() + b"\x00" + struct.pack("<5I", 0, len(d), 0, 0, len(d))
    out += b"\x00" + struct.pack("<5I", 0, 0, 0, 0, 0)
    for nm, d in files:
        out += d
    MOD.joinpath("addons").mkdir(parents=True, exist_ok=True)
    (MOD / "addons" / (PFX + ".pbo")).write_bytes(out + b"\x00" + hashlib.sha1(out).digest())
    (MOD / "mod.cpp").write_text('name = "ACME eFAST (dev only)";\nhideName = 1;\nhidePicture = 1;\n'
                                 'description = "Handheld ultrasound chest scan, development build. Needs ACME.";\n')
    (WORK / "config_packed.cpp").write_bytes(files[0][1])
    print("wrote", MOD / "addons" / (PFX + ".pbo"), len(out), "bytes,", len(files), "files")
    for nm, d in files:
        print("   %7d  %s" % (len(d), nm))


if __name__ == "__main__":
    if "--pack" in sys.argv:
        WORK.mkdir(exist_ok=True)
        pack()
    else:
        main()
