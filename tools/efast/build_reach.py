"""eFAST proof: the test addon @efp (addons/efp.pbo), built without touching the mod source.

  probe.p3d            a 3 x 5 x 12 cm box (placeholder probe), contact face at the model origin, long axis up
  r0..r8.rtm           right arm reaching to a 3 x 3 grid over the casualty's chest + left arm holding a phone
  phone.rtm            left arm holding a phone only (the right arm stays in the kneel pose)
  config.cpp           CfgGesturesMale states EFP_Reach0..8, EFP_Phone and their ManActions

The provider kneels in ACME_CPR_Hold (frame 0 of acme_cpr_loop.rtm) at the CPR place: sternum 0.733 m in front,
0.021 m to his right. All gestures are made against that pose's torso (a gesture's arm follows the torso it plays on).
Axes here: x his right, y up, z forward (the p3d's and the binarized RTMs' own); RTM_0101 files have x and z negated.

Reads the mod source and the game's own animations; writes only inside _review/efast-proof.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

SRC = Path("F:/ACM-Extended/_review/sked-field/source")
sys.path.insert(0, str(SRC / "tools"))
import build_hangbag_arm_gesture as H      # noqa: E402  (read_bmtr, pbo_file, glob, write_rtm, rtm_names)
from build_pocket_bvm import PModel, col, write, RES_PROPS      # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MOD = ROOT / "@efp"
F = H.FLIP
ANIM = SRC / "addons/circulation/anim"

# ---- the chest as the gestures expect it (provisional; the mission logs the real points) ------------------------
CPR_FRONT, CPR_RIGHT, STERNUM_DOWN = 0.733, 0.021, 0.063
TH_MAX = 90.0                    # the box wraps this far round the chest axis on each side (mid-axillary line)
V_TOP, V_BOT = 0.067, -0.233     # along the trunk from spine3: clavicles .. costal margin (30 cm)
GRID_U = (-0.72, 0.0, 0.72)      # -: the casualty's left (far side), +: his right (the provider's side)
GRID_V = (0.027, -0.083, -0.193)
ELL_A, ELL_B, TOP = 0.155, 0.12, 0.205   # half width, half depth, height of the chest's top over the ground
GRIP_UP = 0.075                  # the hand holds the probe this far up from its contact face


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def rot(axis, ang):
    a = unit(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def rot_to(a, b):
    a, b = unit(a), unit(b)
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    if s < 1e-9:
        return np.eye(3) if a @ b > 0 else rot(np.cross(a, [1.0, 0.3, 0.2]), np.pi)
    return rot(c, np.arctan2(s, a @ b))


def read_rtm(path, maxframes=None, step=1):
    b = Path(path).read_bytes()
    assert b[:8] == b"RTM_0101"
    nf, nb = struct.unpack_from("<ii", b, 20)
    names = [b[28 + 32 * i:60 + 32 * i].split(b"\0")[0].decode().lower() for i in range(nb)]
    o = 28 + 32 * nb
    fsz = 4 + nb * 80
    frames = []
    for f in range(0, nf, step):
        p = o + f * fsz + 4
        fr = {}
        for k in range(nb):
            v = np.array(struct.unpack_from("<12f", b, p + 32))
            p += 80
            fr[names[k]] = (F @ v[:9].reshape(3, 3).T @ F, F @ v[9:])
        frames.append(fr)
        if maxframes and len(frames) >= maxframes:
            break
    return frames


def joint(parent, child, frames):
    A = np.vstack([fr[parent][0] - fr[child][0] for fr in frames])
    B = np.concatenate([fr[child][1] - fr[parent][1] for fr in frames])
    return np.linalg.lstsq(A, B, rcond=None)[0]


def ap(M, p):
    return M[0] @ p + M[1]


FINGERS = ["handring", "handring1", "handring2", "handring3", "handpinky1", "handpinky2", "handpinky3",
           "handmiddle1", "handmiddle2", "handmiddle3", "handindex1", "handindex2", "handindex3",
           "handthumb1", "handthumb2", "handthumb3"]


def surface(u, v):
    """Expected skin point and outward normal in the provider's axes for box coordinates (u, v)."""
    th = np.radians(u * TH_MAX)
    r = ELL_A * ELL_B / np.hypot(ELL_B * np.sin(th), ELL_A * np.cos(th))
    lat, h = r * np.sin(th), r * np.cos(th)          # toward the casualty's right (= toward the provider), up
    yc = TOP - ELL_B
    p = np.array([CPR_RIGHT - (v + STERNUM_DOWN), yc + h, CPR_FRONT - lat])
    n = unit([0.0, h / ELL_B ** 2, -lat / ELL_A ** 2])
    return p, n


def main():
    cpr_in = read_rtm(ANIM / "acme_cpr_in.rtm")
    loop = read_rtm(ANIM / "acme_cpr_loop.rtm", maxframes=40, step=5)
    base = loop[0]
    frames = cpr_in + loop
    # the game's rifle pose: its hands hold a grip (right) and cradle the fore end (left)
    for b, p in list(H.PARENT.items()):
        if b.startswith("right"):
            H.PARENT["left" + b[5:]] = ("left" + p[5:]) if p.startswith("right") else p
    grip_fr = H.read_bmtr(H.pbo_file(H.IDLE_PBO, H.GRIP))[1][0]

    J = {}
    for side in ("right", "left"):
        J[side] = dict(
            C=joint("spine3", side + "shoulder", frames), S=joint(side + "shoulder", side + "arm", frames),
            E=joint(side + "arm", side + "forearm", frames), W=joint(side + "forearm", side + "hand", frames),
            I=joint(side + "hand", side + "handindex1", frames), P=joint(side + "hand", side + "handpinky1", frames),
            M1=joint(side + "hand", side + "handmiddle1", frames),
            M2=joint(side + "handmiddle1", side + "handmiddle2", frames),
            M3=joint(side + "handmiddle2", side + "handmiddle3", frames))

    def rotvec_scale(R, c):
        """The turn R made a fraction c of the way (about its own axis)."""
        ang = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
        if ang < 1e-6:
            return np.eye(3)
        ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(ang))
        return rot(ax, ang * c)

    def solve(side, pose, centre, h_pref, blend, palm_pref, pole_pref, curl, along, off):
        """Arm to a hand that holds something whose centre is at `centre`: the hand lies along h (between the
        forearm's own line and h_pref), its palm turned toward palm_pref, fingers curled a fraction of the rifle
        grip's curl. The held thing's centre is `along` down the hand from the wrist and `off` out of the palm."""
        j = J[side]
        sgn = 1.0 if side == "right" else -1.0
        L1 = np.linalg.norm(j["E"] - j["S"])
        L2 = np.linalg.norm(j["W"] - j["E"])
        g_b = unit(j["M1"] - j["W"])                       # bind: wrist -> knuckles
        k_b = unit(j["P"] - j["I"])                        # bind: index -> little finger
        k_b = unit(k_b - g_b * (k_b @ g_b))
        p_b = -sgn * np.cross(g_b, k_b)                    # bind: out of the palm
        s0, e0, w0 = ap(base[side + "arm"], j["S"]), ap(base[side + "forearm"], j["E"]), ap(base[side + "hand"], j["W"])
        m0 = unit(np.cross(e0 - s0, w0 - e0))
        jc = ap(base["spine3"], j["C"])

        def frame(a, hinge):
            a = unit(a)
            hinge = unit(hinge - a * (hinge @ a))
            return np.column_stack([a, hinge, np.cross(a, hinge)])

        Wt = centre + np.array([0.0, 0.1, 0.0])
        for _ in range(12):
            Msh = pose[side + "shoulder"]
            s = ap(Msh, j["S"])
            short = np.linalg.norm(Wt - s) - (L1 + L2) * 0.985
            if short > 0:                                   # collar bone toward the target, at most 25 degrees
                ang = min(np.radians(25), short / np.linalg.norm(s - jc) * 1.6)
                Rr = rot(np.cross(s - jc, Wt - jc), ang)
                Msh = (Rr @ Msh[0], Rr @ (Msh[1] - jc) + jc)
                s = ap(Msh, j["S"])
            d = Wt - s
            dist = np.linalg.norm(d)
            reach = (L1 + L2) * 0.995
            miss = max(0.0, dist - reach)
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
            h = fa if h_pref is None else unit(blend * unit(h_pref) + (1 - blend) * fa)
            # the hand: first laid along h (bind knuckle line carried by the forearm's turn), then its palm turned
            Rh = rot_to(Rf @ g_b, h) @ Rf
            p0 = Rh @ p_b
            want = np.asarray(palm_pref, float)
            want = want - h * (want @ h)
            tau = np.arctan2(h @ np.cross(p0, want), p0 @ want)
            Rh = rot(h, tau) @ Rh
            p = Rh @ p_b
            Wt_new = centre - (along * h + off * p)
            if np.linalg.norm(Wt_new - Wt) < 1e-5:
                Wt = Wt_new
                break
            Wt = Wt_new
        out = {side + "shoulder": Msh}
        out[side + "arm"] = out[side + "armroll"] = (Ra, s - Ra @ j["S"])
        out[side + "forearm"] = (Rf, e - Rf @ j["E"])
        Mh = (Rh, Wk - Rh @ j["W"])
        out[side + "hand"] = Mh
        G = {b: H.glob(grip_fr, side + b) for b in ["hand"] + FINGERS}
        for b in FINGERS:                                   # parents come first in FINGERS
            par = H.PARENT[side + b][len(side):]
            Rp, tp = G[par]
            Rb, tb = G[b]
            A = Rp - Rb
            Jpb = np.linalg.lstsq(A, tb - tp, rcond=None)[0]       # a point on this joint's axis (bind)
            Lb = rotvec_scale(Rp.T @ Rb, curl)
            Mp = out[side + par]
            Rn = Mp[0] @ Lb
            out[side + b] = (Rn, ap(Mp, Jpb) - Rn @ Jpb)
        D = Rh @ Rf.T                                       # the roll bone takes the hand's twist about the forearm
        pp = unit(np.cross(fa, [0.3, 0.9, 0.2]))
        q = D @ pp
        q = q - fa * (q @ fa)
        tw = np.arctan2(fa @ np.cross(pp, q), pp @ q)
        Rr = rot(fa, tw) @ Rf
        out[side + "forearmroll"] = (Rr, e - Rr @ j["E"])
        bend = np.degrees(np.arccos(np.clip(fa @ h, -1, 1)))
        flex = 180 - np.degrees(np.arccos(np.clip(unit(e - s) @ unit(e - Wk), -1, 1)))
        return out, dict(miss=miss + np.linalg.norm(Wk - Wt), wrist_bend=bend, twist=np.degrees(tw), elbow_flex=flex,
                         grip=Wk + along * h + off * p, wrist=Wk, elbow=e, shoulder=s, hand_dir=h, palm=p)

    ls = ap(base["leftshoulder"], J["left"]["S"])
    phone_at = ls + np.array([0.05, -0.25, 0.10])
    left, ln = solve("left", base, phone_at, None, 0.0, [0.15, 0.80, 0.25], [-0.8, -0.3, -0.5], 0.30, 0.08, 0.02)
    print("left shoulder", np.round(ls, 3), "phone", np.round(ln["grip"], 3), "wrist", np.round(ln["wrist"], 3),
          "elbow", np.round(ln["elbow"], 3), "flex %.0f twist %.0f palm %s miss %.3f" % (
              ln["elbow_flex"], ln["twist"], np.round(ln["palm"], 2), ln["miss"]))

    names = H.rtm_names()
    MOD.joinpath("addons").mkdir(parents=True, exist_ok=True)
    work = ROOT / "tools" / "out"
    work.mkdir(exist_ok=True)
    files = []

    def emit(name, overrides):
        pose = dict(base)
        pose.update(overrides)
        path = work / name
        H.write_rtm(str(path), names, [0.0, 1.0], [pose, pose])
        files.append((name, path.read_bytes()))

    emit("phone.rtm", left)
    report = {"grid": [], "base_right_wrist": ap(base["righthand"], J["right"]["W"]).round(4).tolist(),
              "left_grip": ln["grip"].round(4).tolist()}
    k = 0
    for v in GRID_V:
        for u in GRID_U:
            p, n = surface(u, v)
            target = p + n * GRIP_UP
            right, rn = solve("right", base, target, -n, 0.5, [-1.0, 0.0, 0.2], [0.8, -0.2, -0.6], 0.6, 0.085, 0.035)
            both = dict(left)
            both.update(right)
            emit("r%d.rtm" % k, both)
            print("r%d u %+.2f v %+.3f skin %s grip %s miss %.3f wrist bend %2.0f twist %4.0f flex %3.0f elbow %s wrist %s" % (
                k, u, v, np.round(p, 3), np.round(rn["grip"], 3), rn["miss"], rn["wrist_bend"], rn["twist"],
                rn["elbow_flex"], np.round(rn["elbow"], 3), np.round(rn["wrist"], 3)))
            report["grid"].append(dict(i=k, u=u, v=v, skin=p.round(4).tolist(), normal=n.round(4).tolist(),
                                       grip=rn["grip"].round(4).tolist(), wrist=rn["wrist"].round(4).tolist(),
                                       elbow=rn["elbow"].round(4).tolist(), shoulder=rn["shoulder"].round(4).tolist(),
                                       miss=round(float(rn["miss"]), 4), wrist_bend=round(float(rn["wrist_bend"]), 1)))
            k += 1
    (ROOT / "tools" / "reach_expected.json").write_text(json.dumps(report, indent=1))

    # ---- the probe ------------------------------------------------------------------------------------------
    m = PModel()
    m.roundbox([0, 0.0675, 0], [0, 1, 0], [0, 0, 1], 0.0525, 0.025, 0.015, col(0.33, 0.34, 0.36), sides=16, power=6.0)
    m.roundbox([0, 0.0075, 0], [0, 1, 0], [0, 0, 1], 0.0075, 0.025, 0.015, col(0.03, 0.10, 0.32), sides=16, power=6.0)
    # orientation mark on one narrow side (the probe's index mark)
    m.roundbox([0.0255, 0.095, 0], [0, 1, 0], [0, 0, 1], 0.012, 0.002, 0.004, col(0.45, 0.25, 0.02), sides=8, power=4.0)
    p3d = work / "probe.p3d"
    write(p3d, [m.level(1.0, RES_PROPS)])
    files.append(("probe.p3d", p3d.read_bytes()))

    arms = lambda side: ", ".join('"%s%s", 1' % (side, b) for b in (        # noqa: E731
        "Shoulder", "Arm", "ArmRoll", "ForeArm", "ForeArmRoll", "Hand", "HandRing", "HandPinky1", "HandPinky2",
        "HandPinky3", "HandRing1", "HandRing2", "HandRing3", "HandMiddle1", "HandMiddle2", "HandMiddle3",
        "HandIndex1", "HandIndex2", "HandIndex3", "HandThumb1", "HandThumb2", "HandThumb3"))
    states = ["EFP_Reach%d" % i for i in range(9)]
    acts = "".join('        %s[] = {"%s", "Gesture"};\n' % (s, s) for s in states + ["EFP_Phone"])
    st = ""
    for i, s in enumerate(states):
        others = ", ".join('"%s", 0.02' % o for o in states if o != s)
        st += ('        class %s: EFP_Phone {\n            file = "\\efp\\r%d.rtm";\n            mask = "EFP_Arms";\n'
               '            interpolateTo[] = {%s, "EFP_Phone", 0.02, "GestureEmpty", 0.1};\n        };\n' % (s, i, others))
    cfg = '''class CfgPatches {
    class efp {
        units[] = {}; weapons[] = {}; requiredVersion = 2.0;
        requiredAddons[] = {"ACM_Extended"};
    };
};
class CfgMovesBasic {
    class ManActions {
%s    };
};
class CfgGesturesMale {
    class Default;
    class BlendAnims {
        EFP_ArmL[] = {%s};
        EFP_Arms[] = {%s, %s};
    };
    class States {
        class GestureFreezeStand;
        class EFP_Phone: GestureFreezeStand {
            file = "\\efp\\phone.rtm";
            mask = "EFP_ArmL";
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
''' % (acts, arms("Left"), arms("Right"), arms("Left"), ", ".join('"%s", 0.02' % s for s in states), st)
    (ROOT / "tools" / "config_src.cpp").write_text(cfg)
    files.insert(0, ("config.cpp", cfg.encode()))

    import hashlib
    out = b"\x00" + struct.pack("<5I", 0x56657273, 0, 0, 0, 0) + b"prefix\x00efp\x00\x00"
    for n, d in files:
        out += n.encode() + b"\x00" + struct.pack("<5I", 0, len(d), 0, 0, len(d))
    out += b"\x00" + struct.pack("<5I", 0, 0, 0, 0, 0)
    for n, d in files:
        out += d
    (MOD / "addons" / "efp.pbo").write_bytes(out + b"\x00" + hashlib.sha1(out).digest())
    (MOD / "mod.cpp").write_text('name = "eFAST proof (test only)";\nhideName = 1;\nhidePicture = 1;\n')
    print("wrote", MOD / "addons" / "efp.pbo", len(out), "bytes,", len(files), "files")


if __name__ == "__main__":
    main()
