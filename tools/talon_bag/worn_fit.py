"""The worn pose for the game model (layout.worn()): where the carrier's loose parts run when it is slung on its
LEFT shoulder strap on the game's soldier.

    python tools/talon_bag/worn_fit.py [variant=talon_carry_bag]

The body fit is the bag builder's (tools/build_talon_carry_bag.py: PATH over the shoulder and under the arm from the
scan of B_Soldier_F, the slouch, the two models' places); this only moves the strap's two ends to the new
carrier's anchors, wraps the run back to the bottom corner over the scan again (as _review/talon-bag-shots/v7/
tools/fit7.py did), and writes everything in the carrier's own frame to <layout.WORK>/poses/<variant>.npz. The
tracked poses (tools/assets/talon_poses) are never written here: copy a new fit over them once it is right, without
its "body" (the scan's own points, for looking at clearances) and "down", which nothing else reads.

The scan (measured off the game's own soldier, so not kept in the source) is read through its helper, body.py with
scan.py beside it: ACME_TALON_SCAN names their folder. Only a new fit needs it.
"""
import math
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_talon_carry_bag as B          # noqa: E402
import frame as F                          # noqa: E402
import layout as L                         # noqa: E402

HARDWARE_GAP = 0.012        # the panel stands this much further off him than v9's: the spare strap's hardware lies between
V9_CENTRE = {name: v["z_in"] + 0.115 + 0.008 for name, v in B.VARIANTS.items()}


def patch():
    """The builder's bag as the new carrier: its size, where its straps are anchored, where it is worn."""
    B.WIDTH, B.DEPTH, B.RADIUS, B.BULGE = 2 * L.HALF_W, L.DEPTH, L.CORNER_R, 0.0
    B.TOP = B.BOTTOM - L.PANEL_H
    B.TALON_TOP = B.BOTTOM - L.KNUCKLE_TOP_H
    B.STRAP_Z, B.STRAP_TOP, B.STRAP_FOOT = L.STRAP_A, 0.0, 0.006
    v = B.VARIANTS["talon_carry_bag"]
    v["z_in"] = V9_CENTRE["talon_carry_bag"] - L.HALF_W          # its middle stays where v9's was
    v["panel_y"] = -0.232 - HARDWARE_GAP
    B.VARIANTS["talon_carry_bag_pack"]["panel_y"] = -0.190 - HARDWARE_GAP   # z_in kept: 1.5 cm off the Kitbag


def to_spec(P, N=None):
    S = F.spec_from_bag(B.to_bag_frame(P), B)
    if N is None:
        return S
    return S, F.dir_spec_from_bag(np.asarray(N, float) @ B.bag_rotation())


def from_spec(p):
    bag = B.Bag()
    q = F.bag_from_spec(np.asarray(p, float), B)
    return np.array(B.placed({"points": [tuple(q)], "normals": [(0, 0, 0)]}, bag)["points"][0])


def scan_helper():
    """The body scan's reader (body.py) from the folder ACME_TALON_SCAN names."""
    folder = os.environ.get("ACME_TALON_SCAN")
    if not folder or not (Path(folder) / "body.py").is_file():
        raise SystemExit("Fitting the straps again needs the body scan's helper, which is not in the source: set "
                         "ACME_TALON_SCAN to the folder that holds body.py and scan.py (it is %s)" % (folder or "not set"))
    sys.path.insert(0, folder)
    try:
        import body
    except (IndexError, OSError) as e:          # scan.py finds its RPT by a fixed path of its own
        raise SystemExit("The body scan's helper in %s did not find its recording (%s): correct the RPT path in its "
                         "scan.py" % (folder, e))
    return body


def fit(name):
    from numpy.linalg import norm, eigh
    body = scan_helper()
    B.use_variant(name)
    poses = ["stand_raised#0", "stand_lowered#0"]
    SC = {t: body.load(t) for t in poses}
    T, S, arm = SC["stand_raised#0"]
    torso = T[~arm]

    def surf(p, pts, k=18):
        d = norm(pts - p, axis=1)
        Q = pts[np.argsort(d)[:k]]
        c = Q.mean(0)
        w, v = eigh(np.cov((Q - c).T))
        n = v[:, 0]
        if (p - c) @ n < 0:
            n = -n
        return c, n, (p - c) @ n

    def wrap(line, off, pts, it=60):
        Ln = line.copy()
        for _ in range(it):
            for i in range(1, len(Ln) - 1):
                c, n, h = surf(Ln[i], pts)
                if h < off:
                    Ln[i] += n * (off - h) * 0.5
            Ln[1:-1] = Ln[1:-1] * 0.6 + (Ln[:-2] + Ln[2:]) * 0.2
        return Ln, np.array([surf(p, pts)[1] for p in Ln])

    def clear(a, b, pts):
        h = []
        for f in np.linspace(0.1, 1.0, 12):
            p = a + (b - a) * f
            d = norm(pts - p, axis=1)
            h.append(d.min() if d.min() > 0.06 else surf(p, pts)[2])
        return min(h)

    raw = np.array(B.PATH, float)
    for i in range(len(raw)):
        raw[i, :3] -= B.unit(raw[i, 3:]) * (B.FLUSH_IN[0] if i < 10 else B.FLUSH_IN[1] if i < 19 else B.FLUSH_IN[2])
        raw[i, :3] += B.unit(raw[i, 3:]) * B.SHOULDER_LIFT * B.shoulder_lift(i)
    # the strap's two ends on the carrier (carrier frame -> torso)
    a = from_spec((L.STRAP_A, -0.0015, L.PANEL_H))
    b = from_spec((L.CORNER_LOOP_A, -0.004, 0.006))
    toward = from_spec((L.STRAP_A, -1.0, L.PANEL_H)) - from_spec((L.STRAP_A, 0.0, L.PANEL_H))   # -D: toward him
    an = B.unit(toward)
    a1 = a + an * 0.006 + B.unit(from_spec((L.STRAP_A, 0, 1)) - from_spec((L.STRAP_A, 0, 0))) * 0.004
    # where the straight run from the ladder-lock lands on the shoulder: v9's point for this model (the strap then
    # wraps the top of the shoulder from there), or the nearest one before it the straight line reaches clear
    best = 3
    for k in range(0, B.STRAP_FIT[name]["k"] + 1):
        c = min(clear(a1, raw[k, :3], SC[t][0]) for t in poses)
        if c >= 0.010:
            best = k
    e = 20
    ep = raw[e, :3]
    b1 = b + an * 0.008
    n2 = max(3, int(norm(b1 - ep) / 0.012))
    bot = np.array([ep + (b1 - ep) * f for f in np.linspace(0, 1, n2 + 1)])
    off_e = surf(ep, torso)[2]
    bot, bnn = wrap(bot, max(off_e, 0.022), torso)
    mid = raw[best:e + 1]
    n_run = max(3, int(norm(mid[0, :3] - a1) / 0.03))
    fr = np.linspace(0, 1, n_run + 1)[:-1]
    run = np.array([a1 + (mid[0, :3] - a1) * f for f in fr])
    run_n = np.array([B.unit(an * (1 - f) + mid[0, 3:] * f) for f in fr])
    pts = np.vstack([a, run, mid[:, :3], bot[1:], b])
    nrm = np.vstack([an, run_n, mid[:, 3:], bnn[1:], bnn[-1]])
    nrm = np.array([B.unit(n) for n in nrm])
    print("%s: top run meets the shoulder at PATH[%d] (%.3f m), run back to the corner %.3f m, clear of the scan %.3f" % (
        name, best, norm(mid[0, :3] - a1), norm(np.diff(bot, axis=0), axis=1).sum(),
        min(surf(p, torso)[2] for p in bot[1:-2])))
    # smooth and even
    from tbl import geo as G
    dense = G.catmull(pts, 0.006)
    s0, s1 = G.arclen(pts), G.arclen(dense)
    dn = np.stack([np.interp(s1 / s1[-1], s0 / s0[-1], nrm[:, k]) for k in range(3)], 1)
    sp, sn = to_spec(dense, dn)
    return sp, G.unit(sn), SC, float(norm(mid[0, :3] - a1))


def spare(side=-1):
    """The strap that is not worn: down the panel as in the studio, a little slack, sagging toward the low side."""
    hs = np.linspace(L.PANEL_H, 0.006, 60)
    f = (L.PANEL_H - hs) / L.PANEL_H
    a = np.interp(hs, [L.BODY_H[0], L.BODY_H[1]], [L.BODY_A_BOTTOM, L.BODY_A_TOP]) + 0.005 * np.sin(math.pi * f) ** 1.5
    d = -0.0015 - 0.0035 * np.sin(math.pi * f) ** 1.2
    pts = np.stack([side * a, d, hs], 1)
    return pts, np.repeat([[0.0, -1.0, 0.0]], len(hs), 0)


def hanging_belt(side, down, length=0.31):
    """A belt half hanging free from its slider. It leaves the slider downward and a little outward and bends flat
    to plumb within 7 cm, and it does not twist: its face stays as the slider holds it, looking sideways, so the
    strap is its full width all the way and the padded wing hangs edge-on to anyone behind him and face-on from his
    side, as a limp belt half does. (Before this its face was brought round to look straight back within 6 cm, to
    hang the wing flat in the plane of the back panel: seen from behind, the webbing pinched to a point at the
    slider and the two wings splayed below the corners like legs.)"""
    n = 46
    s = np.linspace(0.0, length, n)
    start = np.array([side * L.SLIDER_A, -0.004, L.BELT_H])
    out0 = np.array([side * 1.0, 0.0, 0.0])
    h0 = G.unit(np.array([side * 0.38, 0.04, -0.92]))
    pts, outs = [], []
    p = start.copy()
    for k in range(n):
        f = min(1.0, s[k] / 0.07)
        f = f * f * (3 - 2 * f)
        d = G.unit(h0 * (1 - f) + down * f)
        if k:
            p = p + d * (s[k] - s[k - 1])
        sway = side * 0.004 * math.sin(math.pi * s[k] / length)
        pts.append(p + np.array([sway, 0.0, 0.0]))
        outs.append(G.unit(out0 - d * (out0 @ d)))
    return np.array(pts), np.array(outs)


def hanging_tail(side, down, length=0.060):
    """The loose tail at the slider. The belt leaves the slider downward and outward, so the tail comes out of it
    upward and toward the carrier: it bends flat onto the pocket's side and lies up along it, 3 mm off the PALS
    rows there. (Steered out into the air it stood off the corner like a wire; laid down along the belt it had to
    turn back on itself, which webbing this stiff does not do in 6 cm.)"""
    t = np.linspace(0.0, length, 22)
    side_a = L.HALF_W + L.POCKET_BULGE + 0.0065                       # the pocket's side, its PALS rows, 3 mm of air
    a = side_a + (L.SLIDER_A - side_a) * np.exp(-t / 0.022)
    pts = np.stack([side * a, -0.004 + 0.10 * t, L.BELT_H + 0.004 + 0.93 * t], 1)
    return pts, np.repeat([[side * 1.0, 0.0, 0.0]], len(t), 0)


def make(name="talon_carry_bag", folder=None):
    """Fit the worn pose of one model and write it into `folder` (default: poses in layout.WORK); returns the file."""
    global G
    from tbl import geo as G
    patch()
    sp, sn, SC, run = fit(name)
    down = F.dir_spec_from_bag(B.bag_rotation().T @ B.world_down(B.BELT_SWING))
    down = G.unit(down)
    total = float(G.arclen(sp)[-1])
    # the wide strap starts 4 cm before the line lands on the shoulder, so it carries over the shoulder and down
    # the chest; the 1 in adjuster webbing bridges from the ladder-lock on the panel to it
    adjuster = max(0.10, run - 0.04)
    lower = total - adjuster - 0.041 - L.BODY_LEN - 0.012 - L.HW_SR_1[0] - 0.010
    out = dict(shoulder_l_pts=sp, shoulder_l_out=sn, adjuster_l=adjuster, lower_l=lower, down=down)
    rp, rn = spare(-1)
    out.update(shoulder_r_pts=rp, shoulder_r_out=rn, adjuster_r=L.PANEL_H - (L.LADDER_H + 0.012) + 0.010, lower_r=0.075)
    for side, key in ((1, "l"), (-1, "r")):
        bp, bo = hanging_belt(side, down)
        tp, to = hanging_tail(side, down)
        out.update({"belt_%s_pts" % key: bp, "belt_%s_out" % key: bo, "tail_%s_pts" % key: tp, "tail_%s_out" % key: to})
    # the scan itself in the carrier's frame, to look at clearances
    T, S, arm = SC["stand_raised#0"]
    out["body"] = to_spec(T)
    folder = Path(folder or L.WORK / "poses")
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / (name + ".npz")
    np.savez_compressed(f, **out)
    print("worn strap %.3f m: adjuster %.3f, lower %.3f; plumb in the carrier's frame (A, D, H) = %s" % (
        total, adjuster, lower, np.round(down, 3)))
    print("strap from", np.round(sp[0], 3), "to", np.round(sp[-1], 3), "; reaches D %.3f, H %.3f" % (sp[:, 1].min(), sp[:, 2].max()))
    body_d = out["body"]
    near = body_d[(np.abs(body_d[:, 0]) < 0.11) & (body_d[:, 2] > 0.0) & (body_d[:, 2] < L.PANEL_H)]
    if len(near):
        print("his back behind the panel: nearest scan point at D %.3f (the panel's face is D 0; hardware reaches D -0.014)" % near[:, 1].max())
    return f


if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "talon_carry_bag")
