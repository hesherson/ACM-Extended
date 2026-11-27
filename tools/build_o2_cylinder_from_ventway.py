"""The D oxygen cylinder shown beside a casualty given breaths with oxygen (B398): addons/acm_extended/models/acme_o2_dcyl.p3d,
taken out of the Ventway's cylinder model (addons/acme_ventway/ventway_o2.p3d) so both show the same cylinder and
regulator ("we already have a D cylinder from the ventilator", 2026-11-23). The green hose to the ventilator is left
behind. The cylinder is laid along the model's z (regulator at +z), on the ground under its middle; memory point
"o2_barb" is the regulator's outlet, where the BVM's oxygen tubing starts.

  python tools/build_o2_cylinder_from_ventway.py
"""
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "addons/acme_ventway/ventway_o2.p3d"
OUT = ROOT / "addons/acm_extended/models/acme_o2_dcyl.p3d"
CENTRE = np.array([0.028, -0.030, 0.330])     # the cylinder's middle in x and z, its underside in y (source axes)
BARB = np.array([0.263, 0.025, 0.243])        # the regulator's outlet fitting (source axes)


def read(path):
    b = Path(path).read_bytes()
    assert b[:4] == b"MLOD"
    n = struct.unpack_from("<I", b, 8)[0]
    o = 12
    lods = []
    for _ in range(n):
        hs, ver, npt, nn, nf, fl = struct.unpack_from("<6I", b, o + 4)
        o += 28
        pts = [struct.unpack_from("<3fI", b, o + 16 * i) for i in range(npt)]
        o += 16 * npt
        nrm = [struct.unpack_from("<3f", b, o + 12 * i) for i in range(nn)]
        o += 12 * nn
        faces = []
        for _f in range(nf):
            cnt = struct.unpack_from("<I", b, o)[0]
            vs = [struct.unpack_from("<IIff", b, o + 4 + 16 * j) for j in range(4)]
            o += 4 + 64
            flags = struct.unpack_from("<I", b, o)[0]
            o += 4
            e = b.index(b"\0", o); tex = b[o:e]; o = e + 1
            e = b.index(b"\0", o); mat = b[o:e]; o = e + 1
            faces.append((cnt, vs, flags, tex, mat))
        assert b[o:o + 4] == b"TAGG"
        o += 4
        while True:
            o += 1
            e = b.index(b"\0", o); name = b[o:e]; o = e + 1
            size = struct.unpack_from("<I", b, o)[0]
            o += 4 + size
            if name == b"#EndOfFile#":
                break
        res = struct.unpack_from("<f", b, o)[0]
        o += 4
        lods.append(dict(pts=pts, nrm=nrm, faces=faces, res=res))
    return lods


def place(p):
    """Source axes (cylinder along x) to ours (along z, regulator at +z, resting on y = 0)."""
    d = np.asarray(p, float) - CENTRE
    return np.array([-d[2], d[1], d[0]])


def turn(nv):
    return np.array([-nv[2], nv[1], nv[0]])


def keep_faces(lod):
    """Connected parts of the cylinder: its own material, or anything at the regulator end (x > 0.2 at its least)."""
    par = {}

    def find(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for cnt, vs, *_ in lod["faces"]:
        ids = [v[0] for v in vs[:cnt]]
        for a in ids[1:]:
            par[find(a)] = find(ids[0])
    groups = {}
    for i, (cnt, vs, *_r) in enumerate(lod["faces"]):
        groups.setdefault(find(vs[0][0]), []).append(i)
    keep = []
    for fs in groups.values():
        xs = [lod["pts"][v[0]][0] for i in fs for v in lod["faces"][i][1][:lod["faces"][i][0]]]
        cyl = any(b"ventway_cyl" in lod["faces"][i][4] for i in fs)
        if cyl or min(xs) > 0.2:
            keep += fs
    return sorted(keep)


def tag(name, data):
    return b"\x01" + name + b"\0" + struct.pack("<I", len(data)) + data


def prop(k, v):
    return tag(b"#Property#", k.ljust(64, b"\0") + v.ljust(64, b"\0"))


def lod_bytes(pts, nrm, faces, res, sels=(), props=()):
    b = bytearray(b"P3DM" + struct.pack("<6I", 28, 256, len(pts), len(nrm), len(faces), 0))
    for p in pts:
        b += struct.pack("<3fI", p[0], p[1], p[2], 0)
    for n in nrm:
        b += struct.pack("<3f", *n)
    for cnt, vs, flags, tex, mat in faces:
        b += struct.pack("<I", cnt)
        for v in vs:
            b += struct.pack("<IIff", *v)
        b += struct.pack("<I", flags) + tex + b"\0" + mat + b"\0"
    b += b"TAGG"
    for name, ids in sels:
        blob = bytearray(len(pts) + len(faces))
        for i in ids:
            blob[i] = 1
        b += tag(name, bytes(blob))
    for k, v in props:
        b += prop(k, v)
    b += tag(b"#EndOfFile#", b"") + struct.pack("<f", res)
    return bytes(b)


def main():
    lods = read(SRC)
    out = []
    for lod in lods:
        if lod["res"] > 10:
            continue
        fs = keep_faces(lod)
        used = sorted({v[0] for i in fs for v in lod["faces"][i][1][:lod["faces"][i][0]]})
        remap = {p: k for k, p in enumerate(used)}
        nused = sorted({v[1] for i in fs for v in lod["faces"][i][1][:lod["faces"][i][0]]})
        nmap = {p: k for k, p in enumerate(nused)}
        pts = [place(lod["pts"][p][:3]) for p in used]
        nrm = [turn(lod["nrm"][n]) for n in nused]
        faces = []
        for i in fs:
            cnt, vs, flags, tex, mat = lod["faces"][i]
            nv = [(remap[v[0]], nmap[v[1]], v[2], v[3]) if j < cnt else (0, 0, 0.0, 0.0) for j, v in enumerate(vs)]
            faces.append((cnt, nv, flags, tex, mat))
        props = [(b"lodnoshadow", b"1")] + ([(b"autocenter", b"0")] if not out else [])
        out.append(lod_bytes(pts, nrm, faces, lod["res"], props=props))
        print("lod", lod["res"], "faces", len(faces), "points", len(pts))
    barb = place(BARB)
    out.append(lod_bytes([barb], [], [], 1e15, sels=[(b"o2_barb", [0])]))
    OUT.write_bytes(b"MLOD" + struct.pack("<II", 257, len(out)) + b"".join(out))
    print("wrote", OUT, "o2_barb", barb.round(3))


if __name__ == "__main__":
    main()
