#!/usr/bin/env python3
"""The Talon II's knuckles and skid hinges, as the real litter has them: swapped into talon_open.p3d and
talon_folded.p3d in place, then talon_fold_1..4 cut again from talon_open.

The litter's hinge blocks were square boxes with a stack of flat plates for a hinge, and the skid (spreader) bar
hung in a frame of flat plates (mavis, 2026-12-06, against the photos in _review/talon-bag-refs 5245-5248). The
new parts are drawn in Blender (tools/talon_knuckles_blender.py, which says what they are) and put where the old
ones were, on the same bones, with the same named selections, so the fold and the skids move them as before:

  hinge     the six knuckles (two at each of the three hinge lines), each two halves: the fork on the lower
            segment (pl1 at the foot hinge, pl2 at the middle, pl3 at the head hinge; pr.. on the right), the
            tongue on the next one. Each turns about its pin, measured from the fold: x +-0.2782, z +-0.4375
            for the outer hinges, x +-0.2022, z 0 for the middle one (the pin is inboard there).
  spreader  of its parts only the lug on the pole (pl1, pr1, pl4, pr4): the skid bars (spl.., spr..) stay.

Levels of detail 1 to 4 (res 1, 2, 3, 4) each get their own version; the geometry, fire geometry, view geometry
and memory levels have no knuckles and are left alone, and so is the folded model's shadow box (the open model
has no shadow level). talon_folded is the open model at fold = 1 with no bones: each new part is put there by
its bone's move from open to folded, measured on the bone's own points.

The colour is the poles' olive: the faces are mapped into the olive part of talon_hw_co, as the old knuckles
were, and rounded with soft normals so they no longer catch the light as flat, pale boxes.

  python tools/build_talon_knuckles.py          needs numpy and Blender (BLENDER, or the usual install path)
"""
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from struct import unpack_from

import numpy as np

TOOLS = Path(__file__).resolve().parent
ADDON = TOOLS.parent / "addons/acme_talon"
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")

YC, XC = 0.123, 0.247              # the pole's middle line: height, and distance from the litter's middle
JOINTS = {  # name: (pin x from the middle, pin z, fork bone digit, tongue bone digit)
    "foot": (0.2782, -0.4375, 1, 2),
    "centre": (0.2022, 0.0, 2, 3),
    "head": (0.2782, 0.4375, 3, 4),
}
LUGS = {"1": -0.4775, "4": 0.4775}   # the skid pins along the pole (bone digit: z); x as below
LUG_X = 0.2592
VISUAL = 4                          # the first four levels are the visual ones
OLIVE_UV = (0.25, 0.62, 5.0)        # into the olive block of talon_hw_co: centre u, v and texture units a metre
STEEL_UV = (0.94, 0.37)             # the bare steel patch of talon_hw_co (the old pins used it)
SMOOTH = 38.0                       # faces meeting at less than this many degrees share a normal


# ---- MLOD in and out, every tag kept -----------------------------------------------------------------------------
def read(path):
    d = Path(path).read_bytes()
    ver, n = unpack_from("<II", d, 4)
    c, lods = 12, []
    for _ in range(n):
        hs, v, npt, nn, nf, fl = unpack_from("<6I", d, c + 4)
        c += 28
        pts = [list(unpack_from("<3fI", d, c + 16 * i)) for i in range(npt)]
        c += 16 * npt
        nrm = [unpack_from("<3f", d, c + 12 * i) for i in range(nn)]
        c += 12 * nn
        faces = []
        for _ in range(nf):
            k = unpack_from("<I", d, c)[0]
            vs = [list(unpack_from("<IIff", d, c + 4 + 16 * j)) for j in range(k)]
            ff = unpack_from("<I", d, c + 68)[0]
            c += 72
            e = d.index(0, c)
            tex = d[c:e]
            c = e + 1
            e = d.index(0, c)
            mat = d[c:e]
            c = e + 1
            faces.append([vs, ff, tex, mat])
        assert d[c:c + 4] == b"TAGG"
        c += 4
        tags = []
        while True:
            act = d[c]
            e = d.index(0, c + 1)
            name = d[c + 1:e].decode("latin1")
            c = e + 1
            ln = unpack_from("<I", d, c)[0]
            c += 4
            blob = bytearray(d[c:c + ln])
            c += ln
            if name == "#EndOfFile#":
                break
            tags.append([act, name, blob])
        res = unpack_from("<f", d, c)[0]
        c += 4
        lods.append(dict(hdr=(hs, v, fl), pts=pts, nrm=nrm, faces=faces, tags=tags, res=res))
    return ver, lods


def write(path, ver, lods):
    b = bytearray(b"MLOD" + struct.pack("<II", ver, len(lods)))
    for L in lods:
        hs, v, fl = L["hdr"]
        b += b"P3DM" + struct.pack("<6I", hs, v, len(L["pts"]), len(L["nrm"]), len(L["faces"]), fl)
        for p in L["pts"]:
            b += struct.pack("<3fI", *p)
        for n in L["nrm"]:
            b += struct.pack("<3f", *n)
        for vs, ff, tex, mat in L["faces"]:
            b += struct.pack("<I", len(vs))
            for j in range(4):
                b += struct.pack("<IIff", *(vs[j] if j < len(vs) else (0, 0, 0.0, 0.0)))
            b += struct.pack("<I", ff) + tex + b"\0" + mat + b"\0"
        b += b"TAGG"
        for act, name, blob in L["tags"]:
            b += bytes([act]) + name.encode("latin1") + b"\0" + struct.pack("<I", len(blob)) + bytes(blob)
        b += b"\x01#EndOfFile#\0" + struct.pack("<I", 0) + struct.pack("<f", L["res"])
    Path(path).write_bytes(bytes(b))


def selection(L, name):
    n = len(L["pts"])
    for act, nm, blob in L["tags"]:
        if nm == name:
            return blob[:n], blob[n:]
    return None


# ---- the parts from Blender --------------------------------------------------------------------------------------
def pieces():
    es = {"outer": JOINTS["foot"][0] - XC, "centre": XC - JOINTS["centre"][0]}   # the pin's offset from the pole
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "pieces.json"
        r = subprocess.run([BLENDER, "--background", "--factory-startup", "--python", str(TOOLS / "talon_knuckles_blender.py"),
                            "--", str(out), json.dumps(es)], capture_output=True, text=True)
        if r.returncode or not out.exists():
            raise SystemExit("Blender failed:\n" + r.stdout[-3000:] + r.stderr[-3000:])
        return json.loads(out.read_text())


def area(V, f):
    return sum(np.linalg.norm(np.cross(V[f[k]] - V[f[0]], V[f[k + 1]] - V[f[0]])) for k in range(1, len(f) - 1)) / 2


def smooth_normals(V, F):
    """A normal for each corner: the faces round a point that lie within SMOOTH degrees of this one, by area."""
    fn = []
    for f in F:
        n = np.zeros(3)
        for k in range(1, len(f) - 1):
            n += np.cross(V[f[k]] - V[f[0]], V[f[k + 1]] - V[f[0]])
        fn.append(n)
    fn = np.array(fn)
    unit = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-15)
    around = [[] for _ in V]
    for i, f in enumerate(F):
        for v in f:
            around[v].append(i)
    lim = np.cos(np.radians(SMOOTH))
    out = []
    for i, f in enumerate(F):
        corners = []
        for v in f:
            n = sum((fn[j] for j in around[v] if np.dot(unit[j], unit[i]) >= lim), np.zeros(3))
            corners.append(n / (np.linalg.norm(n) + 1e-15))
        out.append(corners)
    return out


class Part:
    """One piece in the model's axes: points, faces (corner: point, normal, u, v), its bone and its kind."""

    def __init__(self, piece, M, origin, bone, kind, steel_uv):
        V = np.array(piece["verts"], float)
        F = [f for f in piece["faces"] if area(V, f) > 1e-10]   # the booleans leave a few faces of no size
        N = smooth_normals(V, F)
        flip = np.linalg.det(M) > 0    # the file winds faces so that their cross product points inward
        self.points = V @ M.T + origin
        self.bone, self.kind = bone, kind
        centre = V.mean(0)
        self.faces = []
        for f, ns in zip(F, N):
            corners = []
            fn = sum(ns)
            ax = int(np.argmax(np.abs(fn)))
            a, b = [k for k in range(3) if k != ax]
            for v, n in zip(f, ns):
                if piece["mat"] == "steel":
                    u, w = steel_uv
                else:
                    cu, cv, s = OLIVE_UV
                    u, w = cu + (V[v][a] - centre[a]) * s, cv + (V[v][b] - centre[b]) * s
                corners.append((v, -(M @ n), u, w))   # stored normals point inward, as in the file
            if flip:
                corners = corners[::-1]
            self.faces.append(corners)


def joint_frame(side, pin_x, pin_z):
    """The joint's axes (q across toward the pin, t along the pole, y up) in the model's, and its origin."""
    xc = side * XC
    xp = side * pin_x
    d = np.sign(xp - xc)
    M = np.array([[d, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])   # columns: q, t, y -> x, y, z
    return M, np.array([xc, YC, pin_z])


def lug_frame(side, z):
    M = np.array([[side, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])  # X out, Y along, Z up -> x, y, z
    return M, np.array([side * LUG_X, 0.0, z])


def new_parts(level, steel_uv):
    out = []
    for side, s in ((-1, "l"), (1, "r")):
        for name, (px, pz, a, b) in JOINTS.items():
            kind = "outer" if name != "centre" else "centre"
            M, o = joint_frame(side, px, pz)
            for half, digit in (("A", a), ("B", b)):
                for piece in level[f"{kind}_{half}"]:
                    out.append(Part(piece, M, o, f"p{s}{digit}", "hinge", steel_uv))
        for digit, z in LUGS.items():
            M, o = lug_frame(side, z)
            for piece in level["lug"]:
                out.append(Part(piece, M, o, f"p{s}{digit}", "spreader", steel_uv))
    return out


# ---- the swap ----------------------------------------------------------------------------------------------------
def old_faces(L):
    """The faces to go: every face of the selection hinge, and the faces of spreader on a pole bone (the lugs)."""
    n = len(L["pts"])
    gone = set()
    hinge = selection(L, "hinge")
    gone |= {i for i, x in enumerate(hinge[1]) if x}
    spread = selection(L, "spreader")[1]
    for bone in ("pl1", "pr1", "pl4", "pr4"):
        pts = selection(L, bone)[0]
        for i, x in enumerate(spread):
            if x and all(pts[v[0]] for v in L["faces"][i][0]):
                gone.add(i)
    return gone


def tag_pattern(L, faces, bone):
    """The selections (and weights) every point of the old parts on this bone was in: the new ones get them."""
    n = len(L["pts"])
    bp = selection(L, bone)[0]
    pts = sorted({v[0] for i in faces for v in L["faces"][i][0] if bp[v[0]]})
    pat = {}
    for act, name, blob in L["tags"]:
        if name.startswith("#"):
            continue
        vals = {blob[p] for p in pts}
        if len(vals) == 1 and 0 not in vals:
            pat[name] = vals.pop()
    return pat


def swap(L, gone, parts, patterns, place=None):
    """Remove the faces gone (and the points only they use), add the parts. place(bone, points) moves a part
    (the folded model); patterns gives each bone's selections (None: the model has none)."""
    n, nf = len(L["pts"]), len(L["faces"])
    keep_f = [i for i in range(nf) if i not in gone]
    used = set(v[0] for i in keep_f for v in L["faces"][i][0])
    dead = {v[0] for i in gone for v in L["faces"][i][0]}
    if dead & used:
        raise SystemExit("an old part shares points with a face that stays")
    keep_p = [p for p in range(n) if p not in dead]
    pmap = {p: k for k, p in enumerate(keep_p)}
    pts = [L["pts"][p] for p in keep_p]
    nrm = list(L["nrm"])
    faces = []
    for i in keep_f:
        vs, ff, tex, mat = L["faces"][i]
        faces.append([[[pmap[v[0]], v[1], v[2], v[3]] for v in vs], ff, tex, mat])
    hw = next(f for i, f in enumerate(L["faces"]) if i in gone)
    tex, mat, ff = hw[2], hw[3], hw[1]
    new_pts = {}   # (point index in the level) -> bone
    for part in parts:
        P = part.points if place is None else place(part.bone, part.points)
        R = None if place is None else place(part.bone, None)
        base = len(pts)
        pts += [[float(x), float(y), float(z), 0] for x, y, z in P]
        for k in range(len(P)):
            new_pts[base + k] = part
        for corners in part.faces:
            vs = []
            for v, nn, u, w in corners:
                if R is not None:
                    nn = R @ nn
                nrm.append(tuple(float(c) for c in nn))
                vs.append([base + v, len(nrm) - 1, float(u), float(w)])
            faces.append([vs, ff, tex, mat])
    # tags: selections cut down and grown; the sharp edges and the UV set rebuilt
    tags = []
    npt = len(pts)
    for act, name, blob in L["tags"]:
        if name == "#UVSet#":
            nb = bytearray(blob[:4])
            for vs, *_ in faces:
                for v in vs:
                    nb += struct.pack("<ff", v[2], v[3])
            tags.append([act, name, nb])
        elif name == "#SharpEdges#":
            nb = bytearray()
            for k in range(0, len(blob), 8):
                a, b = unpack_from("<II", blob, k)
                if a in pmap and b in pmap:
                    nb += struct.pack("<II", pmap[a], pmap[b])
            tags.append([act, name, nb])
        elif name.startswith("#"):
            tags.append([act, name, blob])
        else:
            old_p, old_f = blob[:n], blob[n:]
            nb = bytearray(npt + len(faces))
            for p, k in pmap.items():
                nb[k] = old_p[p]
            for p, part in new_pts.items():
                nb[p] = patterns[(part.bone, part.kind)].get(name, 0)
            for k, i in enumerate(keep_f):
                nb[npt + k] = old_f[i]
            for k in range(len(keep_f), len(faces)):
                nb[npt + k] = 1 if all(nb[v[0]] for v in faces[k][0]) else 0
            tags.append([act, name, nb])
    L.update(pts=pts, nrm=nrm, faces=faces, tags=tags)


def kabsch(X, Y):
    cx, cy = X.mean(0), Y.mean(0)
    U, S, Vt = np.linalg.svd((X - cx).T @ (Y - cy))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return R, cy - R @ cx


def main():
    data = pieces()
    ver, OPEN = read(ADDON / "talon_open.p3d")
    fver, FOLD = read(ADDON / "talon_folded.p3d")
    for li in range(VISUAL):
        L = OPEN[li]
        F = FOLD[li] if FOLD[li]["res"] == li + 1 else None   # the folded model has three visual levels
        assert L["res"] == li + 1
        gone = old_faces(L)
        parts = new_parts(data[str(li)], STEEL_UV)
        patterns = {}
        for part in parts:
            key = (part.bone, part.kind)
            if key not in patterns:
                kind_sel = selection(L, part.kind)[1]
                faces = [i for i in gone if kind_sel[i]]
                patterns[key] = tag_pattern(L, faces, part.bone)
                patterns[key].setdefault(part.bone, 1)
                patterns[key].setdefault(part.kind, 1)
        swap_open = (L, gone, parts, patterns)
        if F is None:
            swap(*swap_open)
            print(f"res {li + 1}: {len(gone)} old faces out, {sum(len(p.faces) for p in parts)} in "
                  f"({len(L['faces'])} faces in the open model)")
            continue
        # the folded model: each bone's move from open to folded, from its points (before the swap)
        P_o = np.array([p[:3] for p in L["pts"]])
        P_f = np.array([p[:3] for p in F["pts"]])
        # talon_folded lacks the open model's marker (in the first level): the faces and points after it move up
        marker = selection(L, "marker")
        m_faces = sorted(i for i, x in enumerate(marker[1]) if x) if marker else []
        m_pts = sorted(i for i, x in enumerate(marker[0]) if x) if marker else []
        if len(L["faces"]) - len(m_faces) != len(F["faces"]) or len(L["pts"]) - len(m_pts) != len(F["pts"]):
            raise SystemExit("talon_folded is no longer talon_open without its marker")
        f_at = np.cumsum([0] + [1 if i in set(m_faces) else 0 for i in range(len(L["faces"]))])
        p_set = set(m_pts)
        p_at = np.cumsum([0] + [1 if i in p_set else 0 for i in range(len(L["pts"]))])
        moves = {}
        for bone in {p.bone for p in parts}:
            idx = [i for i, x in enumerate(selection(L, bone)[0]) if x == 1 and i not in p_set]
            jdx = [i - p_at[i] for i in idx]
            R, t = kabsch(P_o[idx], P_f[jdx])
            err = np.abs(P_o[idx] @ R.T + t - P_f[jdx]).max()
            if err > 1e-5:
                raise SystemExit(f"{bone} is not rigid between open and folded ({err:.2e})")
            moves[bone] = (R, t)

        def place(bone, pts, moves=moves):
            R, t = moves[bone]
            return R if pts is None else pts @ R.T + t

        fgone = {i - int(f_at[i]) for i in gone}
        swap(L, gone, parts, patterns)
        swap(F, fgone, parts, None, place)
        print(f"res {li + 1}: {len(gone)} old faces out, {sum(len(p.faces) for p in parts)} in "
              f"({len(L['faces'])} faces in the open model, {len(F['faces'])} folded)")
    write(ADDON / "talon_open.p3d", ver, OPEN)
    write(ADDON / "talon_folded.p3d", fver, FOLD)
    subprocess.run([sys.executable, str(TOOLS / "build_talon_fold_parts.py")], check=True)


if __name__ == "__main__":
    main()
