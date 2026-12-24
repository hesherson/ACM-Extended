"""B443: a real TCCC card (DD Form 1380) on the worn HPMK shell, in place of the paper label drawn into the shell's
picture ("this TCCC card on the front needs to be a REAL TCCC card. we already have the model in the game, as the
TCCC card mod is already integrated with the mod", mavis 2026-12-13).

The card is the integrated TCCC card mod's own card (addons/card/data/ui/TCCC1.paa front, TCCC2.paa back), as a stiff
card 115 x 163 mm and 0.8 mm thick, with two strips of tape over its top corners. The drawn label was draped over the
creases of the shell and cut through by them in game (its edges jagged where the blanket came through). The card is
flat: it lies where the drawn label lay, turned as it was, on a plane fitted to the shell under it and lifted onto
the highest point of the shell under its whole outline, so that nothing of the shell comes through it.

Worked in the litter pose (acme_litter_side.rtm, as tools/fit_hpmk_worn.py lays the shell), then bound wholly to the
one bone that carried most of the drawn label, so that it stays flat: its rest position is that bone's pose undone.

  python tools/hpmk_tccc_card.py            writes addons/acme_hpmk/hpmk_worn*.p3d (in place: run once on the shell
                                            from fit_hpmk_worn.py; a shell that has the card already is left alone)
                                            and tools/assets/hpmk_tccc_co.png (ImageToPAA makes data/hpmk_tccc_co.paa)
  python tools/hpmk_tccc_card.py --look     only reports, writes nothing
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import fit_hpmk_worn as F  # noqa: E402
import build_hpmk_shell as H  # noqa: E402

ROOT = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else Path(__file__).resolve().parents[1]
HPMK = ROOT / "addons/acme_hpmk"
TEX = rb"acme_hpmk\data\hpmk_tccc_co.paa"
MAT = rb"acme_hpmk\data\hpmk_tccc.rvmat"
SIZE = (0.115, 0.163)      # across, along (m): the card art is 724 x 1024
THICK = 0.0008
CLEAR = 0.003              # over the highest point of the shell under it
MARGIN = 0.006             # the outline looked under, round the card
TAPE = (0.045, 0.018)
NX, NY = 8, 12             # the card's grid
REACH = 0.021              # round each grid point, the shell looked at (over a grid cell's diagonal)
STIFF = 25                 # smoothing passes: how stiffly it bridges the creases      # a strip of tape, long and wide, over each top corner

names, mats = H.poses.read_rtm(H.poses.OUTPUT / "acme_litter_side.rtm")
M = {n.lower(): m for n, m in zip(names, mats[0])}


def kind(vs, tex):
    if b"hpmk_co" not in tex:
        return None
    u = np.mean([v[2] for v in vs])
    w = np.mean([v[3] for v in vs])
    if u >= 0.75 and w >= 0.5:
        return "card"
    if u <= 0.125 and w >= 0.875:
        return "tape"
    return None


def bones_of(L):
    return [t for t, d in L["tags"] if not t.startswith("#")]


def posed(L):
    bones = bones_of(L)
    W = np.stack([F.selection(L, b) for b in bones], 1)
    P = L["pts"]
    T = np.c_[P[:, 0], P[:, 2], P[:, 1], np.ones(len(P))]
    out = np.zeros((len(P), 3))
    for j, b in enumerate(bones):
        out += W[:, j:j + 1] * (T @ M[b].T)[:, :3]
    return out, bones, W


def face_normal(A, vs):
    p = [A[v[0]] for v in vs]
    return np.cross(p[1] - p[0], p[2] - p[0])


def card_level(L, look=False, fixed=None):
    """fixed: the first level's placement (middle, n, across, along, lift), so that every level has the card where
    the first has it, lifted over whichever of them is higher there."""
    faces = L["faces"]
    kinds = [kind(vs, tex) for vs, fl, tex, mat in faces]
    if "card" not in kinds:
        return None, "no drawn label"
    if any(tex == TEX for vs, fl, tex, mat in faces):
        return None, "has the card already"
    A, bones, W = posed(L)
    card_pts = sorted({v[0] for (vs, fl, tex, mat), k in zip(faces, kinds) if k == "card" for v in vs})
    drop_pts = sorted({v[0] for (vs, fl, tex, mat), k in zip(faces, kinds) if k in ("card", "tape") for v in vs})
    C = A[card_pts]
    # its middle and its turn, from the drawn label: +u across the picture, +v down it (fit over its corners)
    uv = {}
    for (vs, fl, tex, mat), k in zip(faces, kinds):
        if k == "card":
            for v in vs:
                uv[v[0]] = (v[2], v[3])
    ids = list(uv)
    X = np.c_[np.array([uv[i] for i in ids]), np.ones(len(ids))]
    G, *_ = np.linalg.lstsq(X, A[ids], rcond=None)      # point = G0 * u + G1 * v + G2
    across = G[0] / np.linalg.norm(G[0])
    middle = G[2] + G[0] * 0.875 + G[1] * 0.75          # the drawn card's middle in the picture
    hood = F.selection(L, "head") + F.selection(L, "neck1")
    dropped = np.zeros(len(A), bool)
    dropped[drop_pts] = True
    look_out = np.mean([face_normal(A, vs) for (vs, fl, tex, mat), k in zip(faces, kinds) if k == "card"], 0)
    look_out /= np.linalg.norm(look_out)
    # the outer face of the shell, looking the way the label looked: the points the card may lie on
    skin = np.zeros(len(A), bool)
    for (vs, fl, tex, mat), k in zip(faces, kinds):
        if k is None and b"hpmk_out" in tex and face_normal(A, vs) @ look_out > 0:
            skin[[v[0] for v in vs]] = True
    skin &= hood < 0.5

    def place(centre):
        """The card's plane and lift with its middle over centre: (lift, centre, n, across, along, points under)."""
        near = skin & (np.linalg.norm(A - centre, axis=1) < 0.10)
        if near.sum() < 12:
            return None
        Pn = A[near]
        c = Pn.mean(0)
        _, _, vt = np.linalg.svd(Pn - c)
        n = vt[2] if vt[2] @ look_out > 0 else -vt[2]
        ac = across - n * (across @ n)
        ac /= np.linalg.norm(ac)
        al = np.cross(n, ac)
        if al @ G[1] > 0:          # +along to the card's top: in the picture v grows downward
            al = -al
        mid = centre - n * ((centre - c) @ n)
        rel = A - mid
        u, w, h = rel @ ac, rel @ al, rel @ n
        under = (~dropped) & (np.abs(u) <= SIZE[0] / 2 + MARGIN) & (np.abs(w) <= SIZE[1] / 2 + MARGIN) & (h > -0.15)
        return (h[under].max() if under.any() else 0.0), mid, n, ac, al, int(under.sum())

    # where the label was, or (on the opened shell, where its flap is turned back and the label runs into the fold)
    # the nearest place on the flap where the card lies within 12 mm of the shell's plane
    best = None
    if fixed is not None:
        middle, n, across, along, lift0 = fixed[:5]
        rel = A - middle
        u, w, h = rel @ across, rel @ along, rel @ n
        under = (~dropped) & (np.abs(u) <= SIZE[0] / 2 + MARGIN) & (np.abs(w) <= SIZE[1] / 2 + MARGIN) & (h > -0.15)
        best = (max(lift0, h[under].max() if under.any() else 0.0), middle, n, across, along, int(under.sum()))
    if "--map" in sys.argv and fixed is None:
        for r in np.arange(0.0, 0.301, 0.03):
            print("   r %.2f" % r, " ".join("%5.3f" % (place(middle + np.array([np.cos(np.radians(t)), np.sin(np.radians(t)), 0.0]) * r) or [9])[0] for t in range(0, 360, 30)))
    for r in (np.arange(0.0, 0.121, 0.01) if best is None else []):
        for t in (np.arange(0, 360, 30) if r else [0]):
            off = np.array([np.cos(np.radians(t)), np.sin(np.radians(t)), 0.0]) * r
            got = place(middle + off)
            if got is not None and got[0] <= 0.012 and (best is None or got[0] < best[0] - 0.002):
                best = got
        if best is not None:
            break
    if best is None:
        # (the opened shell: the label's flap is turned back under the fold there, and the card with it, out of
        # sight; the drawn label and its tape go, and no card is drawn)
        info = "no flat place: label and tape removed, no card (under the turned-back flap)"
        if look:
            return None, info
        return dict(new_pts=np.zeros((0, 3)), new_faces=[], bone=bones[0], drop=dropped, kinds=kinds, n=look_out,
                    A=A, place=None), info
    top, middle, n, across, along, n_under = best
    base = middle
    # the bone that carried most of the drawn label
    bone = bones[int(np.argmax(W[card_pts].sum(0)))]
    info = dict(bone=bone, under=n_under, lift=round(float(top), 4), tilt=round(float(np.degrees(np.arccos(abs(n[2])))), 1),
                moved=round(float(np.linalg.norm((middle - (G[2] + G[0] * 0.875 + G[1] * 0.75))[:2])), 3))
    if look:
        return None, info
    hx, hy = SIZE[0] / 2, SIZE[1] / 2
    # ---- how it lies: a card on a crumpled blanket rests on the tops of its creases and bends a little between
    # them, never into them. Its height over the plane at a grid of points: the highest point of the shell within
    # REACH of each (so that between grid points nothing comes through), smoothed upward only (a stiff card), then
    # CLEAR over that.
    relb = A - base
    pu, pw, ph = relb @ across, relb @ along, relb @ n
    shell = (~dropped) & (ph > -0.15)
    xs = np.linspace(-hx, hx, NX + 1)
    ys = np.linspace(-hy, hy, NY + 1)
    env = np.full((NX + 1, NY + 1), -1.0)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            m = shell & ((pu - x) ** 2 + (pw - y) ** 2 < REACH ** 2)
            if m.any():
                env[i, j] = ph[m].max()
    env[env < -0.5] = env[env >= -0.5].min() if (env >= -0.5).any() else 0.0
    z = env.copy()
    for _ in range(STIFF):
        q = np.pad(z, 1, mode="edge")
        z = np.maximum(env, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + 2 * z) / 6)
    z = z + CLEAR
    if fixed is not None and len(fixed) > 5:
        z = np.maximum(z, fixed[5])
    place_out = (middle, n, across, along, top, z)
    info["rest"] = "%.1f..%.1f mm" % (z.min() * 1000, z.max() * 1000)
    # ---- the new points (posed), and the card's and the tapes' faces
    new_pts = []
    new_faces = []   # (point ids into new_pts, uvs, side)

    def quad(corners, uvs, out):
        k = len(new_pts)
        new_pts.extend(corners)
        new_faces.append(([k, k + 1, k + 2, k + 3], uvs, out))

    def P(x, y, h):
        return base + across * x + along * y + n * h

    def card_z(x, y):
        """The card's underside over the plane at (x, y) on it: between its grid points, bilinear."""
        fi = np.clip((x + hx) / (2 * hx) * NX, 0, NX - 1e-9)
        fj = np.clip((y + hy) / (2 * hy) * NY, 0, NY - 1e-9)
        i, j = int(fi), int(fj)
        a_, b_ = fi - i, fj - j
        return (z[i, j] * (1 - a_) * (1 - b_) + z[i + 1, j] * a_ * (1 - b_) + z[i, j + 1] * (1 - a_) * b_
                + z[i + 1, j + 1] * a_ * b_)

    # the atlas: the front on the left half (724 x 1024 of 1024 x 1024, centred), the back on the right; its edge
    # takes the card's plain margin
    fu0, fu1 = (150 / 2048), (874 / 2048)
    bu0, bu1 = (1024 + 150) / 2048, (1024 + 874) / 2048
    for i in range(NX):
        for j in range(NY):
            x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
            # front (up): the picture's top at +along
            uf = lambda x: fu0 + (x + hx) / (2 * hx) * (fu1 - fu0)
            ub = lambda x: bu1 - (x + hx) / (2 * hx) * (bu1 - bu0)
            vv = lambda y: (hy - y) / (2 * hy)
            cs = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
            zz = {(x0, y0): z[i, j], (x1, y0): z[i + 1, j], (x0, y1): z[i, j + 1], (x1, y1): z[i + 1, j + 1]}
            quad([P(x, y, zz[x, y] + THICK) for x, y in cs], [(uf(x), vv(y)) for x, y in cs], 1)
            # back (down), the back of the card mirrored across
            cs = [(x1, y1), (x0, y1), (x0, y0), (x1, y0)]
            quad([P(x, y, zz[x, y]) for x, y in cs], [(ub(x), vv(y)) for x, y in cs], -1)
    # its four edges
    e = (fu0 + 0.002, 0.002)
    ring = [(x, ys[-1]) for x in xs] + [(xs[-1], y) for y in ys[::-1][1:]] + [(x, ys[0]) for x in xs[::-1][1:]] \
        + [(xs[0], y) for y in ys[1:]]
    for (x0, y0), (x1, y1) in zip(ring[:-1], ring[1:]):
        h0, h1 = card_z(x0, y0), card_z(x1, y1)
        quad([P(x0, y0, h0 + THICK), P(x1, y1, h1 + THICK), P(x1, y1, h1), P(x0, y0, h0)], [e, e, e, e], 0)
    # tape over the two top corners, across each corner at 45 degrees: on the card over it, and past its edges down
    # onto the shell (as tape is pressed down round a card's corner), a strip of 8 x 2 cells
    def ground(x, y):
        m = shell & ((pu - x) ** 2 + (pw - y) ** 2 < 0.010 ** 2) & (ph > -0.15)
        return (ph[m].max() + 0.0012) if m.any() else -CLEAR

    for sx in (-1, 1):
        cx, cy = sx * (hx - 0.006), hy - 0.006
        ux = np.array([sx * np.cos(np.radians(45)), -np.sin(np.radians(45))])
        uy = np.array([-ux[1], ux[0]])
        l, w = TAPE[0] / 2, TAPE[1] / 2
        grid = {}
        for i in range(9):
            for j in range(3):
                dx, dy = -l + 2 * l * i / 8, -w + 2 * w * j / 2
                x, y = cx + ux[0] * dx + uy[0] * dy, cy + ux[1] * dx + uy[1] * dy
                inside = abs(x) <= hx and abs(y) <= hy
                # (past the card's edge by more than 3 mm it is down on the shell; between, it bends over the edge)
                out = max(abs(x) - hx, abs(y) - hy, 0.0)
                cx_, cy_ = min(max(x, -hx), hx), min(max(y, -hy), hy)
                on_card = card_z(cx_, cy_) + THICK + 0.0004
                h = on_card if inside else on_card + (max(ground(x, y), on_card - 0.004) - on_card) * min(1.0, out / 0.004)
                grid[i, j] = (P(x, y, h), (0.002 + 0.121 * i / 8, 0.877 + 0.121 * j / 2))
        for i in range(8):
            for j in range(2):
                ks = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]
                quad([grid[k][0] for k in ks], [grid[k][1] for k in ks], 2)
    # (check: no point of the shell under the card comes up through it)
    under = shell & (np.abs(pu) <= hx) & (np.abs(pw) <= hy)
    worst = max((ph[k] - card_z(pu[k], pw[k]) for k in np.where(under)[0]), default=-1.0)
    info["through"] = "%.1f mm" % (worst * 1000)
    assert worst < 0, info
    return dict(new_pts=np.array(new_pts), new_faces=new_faces, bone=bone, drop=dropped, kinds=kinds,
                n=n, A=A, place=place_out, mid=base), info


def write_level(L, plan):
    old_n = len(L["pts"])
    # (the drawn label's and tape's points stay, unused, so that every point keeps its number: the tests compare
    # the shell point for point with the drawing, tools/assets/hpmk_worn_source.p3d; the card's come after them)
    keep = np.ones(old_n, bool)
    remap = -np.ones(old_n, int)
    remap[keep] = np.arange(int(keep.sum()))
    n_keep = int(keep.sum())
    # back to the model's rest position, through the one bone; then the file's axes (x, up, the third)
    inv = np.linalg.inv(M[plan["bone"]])
    rest_t = (np.c_[plan["new_pts"], np.ones(len(plan["new_pts"]))] @ inv.T)[:, :3]
    rest_f = np.c_[rest_t[:, 0], rest_t[:, 2], rest_t[:, 1]]
    pts = np.vstack([L["pts"][keep], rest_f])
    flags = np.concatenate([L["flags"][keep], np.zeros(len(rest_f), L["flags"].dtype)])
    # normals: the card's own, in file axes, through the bone's turn undone
    R = inv[:3, :3]
    nrm = [*L["nrm"]]
    faces = []
    face_keep = []
    flag_of = None
    for (vs, fl, tex, mat), k in zip(L["faces"], plan["kinds"]):
        if k in ("card", "tape"):
            flag_of = fl if flag_of is None else flag_of
            face_keep.append(False)
            continue
        if any(not keep[v[0]] for v in vs):
            face_keep.append(False)
            continue
        faces.append([[[int(remap[v[0]]), v[1], v[2], v[3]] for v in vs], fl, tex, mat])
        face_keep.append(True)
    # the drawn label's faces: which way round they are listed, for the new ones to look out the same way
    A = plan["A"]
    sign = np.sign(np.mean([face_normal(A, vs) @ plan["n"] for (vs, fl, tex, mat), k in zip(L["faces"], plan["kinds"]) if k == "card"]))
    tape_tex = next(tex for (vs, fl, tex, mat), k in zip(L["faces"], plan["kinds"]) if k == "tape")
    tape_mat = next(mat for (vs, fl, tex, mat), k in zip(L["faces"], plan["kinds"]) if k == "tape")
    n_new_faces = 0
    for ids, uvs, side in plan["new_faces"]:
        P = plan["new_pts"][ids]
        g = np.cross(P[1] - P[0], P[2] - P[0])
        if side == 0:
            want = P.mean(0) - plan["mid"]
            want = want - plan["n"] * (want @ plan["n"])
        else:
            want = g if (g @ plan["n"]) * (1 if side > 0 else -1) > 0 else -g
        order = [0, 1, 2, 3]
        if np.sign(g @ want) != sign:
            order = [0, 3, 2, 1]
        out_t = R @ np.array(want / np.linalg.norm(want))
        out_f = np.array([out_t[0], out_t[2], out_t[1]])
        ni = len(nrm)
        nrm.append(out_f / np.linalg.norm(out_f))
        tex, mat = (tape_tex, tape_mat) if side == 2 else (TEX, MAT)
        faces.append([[[n_keep + ids[o], ni, float(uvs[o][0]), float(uvs[o][1])] for o in order], flag_of, tex, mat])
        n_new_faces += 1
    # the selections: kept points and faces, and the new ones wholly in the one bone
    face_keep = np.array(face_keep)
    tags = []
    for name, data in L["tags"]:
        if name == "#SharpEdges#":
            pairs = np.frombuffer(data, "<u4").reshape(-1, 2)
            ok = keep[pairs[:, 0]] & keep[pairs[:, 1]]
            tags.append((name, remap[pairs[ok]].astype("<u4").tobytes()))
        elif name.startswith("#"):
            tags.append((name, data))
        else:
            raw = np.frombuffer(data, "u1")
            pb, fb = raw[:old_n], raw[old_n:]
            on = 1 if name == plan["bone"] else 0
            tags.append((name, bytes(pb[keep]) + bytes([on] * len(rest_f)) + bytes(fb[face_keep]) + bytes([on] * n_new_faces)))
    return dict(head=L.get("head"), pts=pts, flags=flags, nrm=np.array(nrm), faces=faces, tags=tags, res=L["res"])


def atlas(out):
    """The card's picture: its front (left half) and back (right half), from the TCCC card mod's own art, which
    ImageToPAA turns into tools/assets/tccc1.png and tccc2.png (from addons/card/data/ui/TCCC1.paa, TCCC2.paa)."""
    from PIL import Image
    assets = Path(__file__).resolve().parent / "assets"
    img = Image.new("RGB", (2048, 1024), (236, 234, 226))
    for i, name in enumerate(("tccc1.png", "tccc2.png")):
        im = Image.open(assets / name).convert("RGBA")
        # (printed on card stock, an off-white, not on nothing)
        card = Image.new("RGBA", im.size, (240, 238, 230, 255))
        card.alpha_composite(im)
        img.paste(card.convert("RGB"), (1024 * i, 0))
    img.save(out)
    print("wrote", out, "(ImageToPAA it to addons/acme_hpmk/data/hpmk_tccc_co.paa)")


def main():
    look = "--look" in sys.argv
    for name in ("hpmk_worn", "hpmk_worn_sked", "hpmk_worn_open", "hpmk_worn_open_sked"):
        path = HPMK / (name + ".p3d")
        levels = F.read(path)
        out = []
        changed = False
        fixed = None
        for L in levels:
            if len(L["pts"]) == 0:
                out.append(L)
                continue
            plan, info = card_level(L, look, fixed)
            print(name, L["res"], info)
            if plan is not None and fixed is None:
                fixed = plan["place"]
            if plan is None:
                out.append(L)
                continue
            out.append(write_level(L, plan))
            changed = True
        if changed and not look:
            F.write(path, out)
            print("wrote", path)
    if not look:
        atlas(Path(__file__).resolve().parent / "assets" / "hpmk_tccc_co.png")


if __name__ == "__main__":
    main()
