#!/usr/bin/env python3
"""Name two more straps of the wrapped SKED, so that they can be taken out for a casualty in the HPMK.

The five straps over the casualty are named selections of sked_wrapped.p3d (tools/build_sked_strap_fit.py); over
a casualty in the HPMK the SKED hides them and hangs models of them laid on the bag (acmeStrapArcHpmk[],
fn_strapArcs.sqf; tools/build_sked_strap_hpmk.py). Two straps of the model were in no selection and stayed as
modelled over the bag (the user's pictures of 2026-11-28):
  - strap_u: the long strap that runs from under his head along both sides of the shell and over his shins. Over
    the shins it stood 3 to 5 cm off the bag; along his sides it came through the bag's edge in short pieces.
  - strap_footcover: the two straps from the top of the foot cover down to the sides. They went through the bag
    over his toes and came out of it at an angle.
Both are whole pieces of the model (no point shared with anything else), so hiding them leaves no hole. Over a
casualty in the HPMK the SKED hides them (own_u, own_footcover: model.cfg, acmeStrapArcSources[]); the model of
the strap over his feet has them laid on the bag (the strap over the shins, and the two of the foot cover).
Over a bare casualty nothing changes: the sources stay 0.

Running it again changes nothing.

  python tools/build_sked_strap_hide.py [--report]      (--report: say what would be named, write nothing)
"""
import sys
from pathlib import Path
from struct import pack, unpack_from

MODEL = Path(__file__).resolve().parents[1] / "addons/acme_sked/sked_wrapped.p3d"
NAMES = (b"strap_u", b"strap_footcover")


def pieces(points, face_points, web):
    parent = list(range(points))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for f, w in zip(face_points, web):
        if w:
            for p in f[1:]:
                parent[find(p)] = find(f[0])
    out = {}
    for k, (f, w) in enumerate(zip(face_points, web)):
        if w:
            out.setdefault(find(f[0]), []).append(k)
    return list(out.values())


def which(pts, face_points, faces):
    """The faces of strap_u and of strap_footcover in one level of detail."""
    ids = lambda ks: {p for k in ks for p in face_points[k]}
    u, cover = [], []
    for ks in faces:
        P = [pts[i] for i in ids(ks)]
        zs = [p[2] for p in P]
        xs = [p[0] for p in P]
        if max(zs) - min(zs) > 1.0 and max(zs) < 1.0:          # (not the tow strap, which is ahead of the head end)
            u += ks
        elif min(zs) > -1.03 and max(zs) < -0.68 and max(zs) - min(zs) > 0.2 and min(abs(x) for x in xs) > 0.05 \
                and (min(xs) > 0 or max(xs) < 0):
            cover += ks
    return u, cover


def rework(path, write):
    model = path.read_bytes()
    assert model[:4] == b"MLOD"
    out = bytearray(model[:12])
    cursor = 12
    report = []
    for lod in range(unpack_from("<I", model, 8)[0]):
        start = cursor
        points, normals, nfaces = unpack_from("<3I", model, cursor + 12)
        first = cursor + 28
        pts = [unpack_from("<3f", model, first + 16 * i) for i in range(points)]
        cursor = first + points * 16 + normals * 12
        face_points, web = [], []
        for _ in range(nfaces):
            n = unpack_from("<I", model, cursor)[0]
            face_points.append([unpack_from("<I", model, cursor + 4 + 16 * j)[0] for j in range(n)])
            end = model.index(0, cursor + 72)
            web.append(b"web" in model[cursor + 72:end].lower())
            end2 = model.index(0, end + 1)
            cursor = end2 + 1
        assert model[cursor:cursor + 4] == b"TAGG"
        cursor += 4
        names = set()
        last = None
        while True:
            tag = cursor
            end = model.index(0, cursor + 1)
            name = bytes(model[cursor + 1:end])
            size = unpack_from("<I", model, end + 1)[0]
            cursor = end + 5 + size
            names.add(name)
            if name == b"#EndOfFile#":
                last = tag
                break
        resolution = unpack_from("<f", model, cursor)[0]
        cursor += 4
        if resolution >= 1000 or any(n in names for n in NAMES):
            out += model[start:cursor]
            continue
        u, cover = which(pts, face_points, pieces(points, face_points, web))
        add = b""
        for name, ks in zip(NAMES, (u, cover)):
            if not ks:
                continue
            sel_p = {p for k in ks for p in face_points[k]}
            sel_f = set(ks)
            data = bytes(1 if i in sel_p else 0 for i in range(points)) + bytes(1 if k in sel_f else 0 for k in range(nfaces))
            add += b"\x01" + name + b"\0" + pack("<I", len(data)) + data
        report.append("LOD %g: strap_u %d faces, strap_footcover %d faces" % (resolution, len(u), len(cover)))
        out += model[start:last] + add + model[last:cursor]
    assert cursor == len(model)
    if write:
        path.write_bytes(out)
    return report


def main():
    write = "--report" not in sys.argv[1:]
    for line in rework(MODEL, write):
        print(line)
    print(("wrote " if write else "would write ") + str(MODEL))


if __name__ == "__main__":
    main()
