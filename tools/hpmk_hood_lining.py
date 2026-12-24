"""The HPMK-I hood shows no blue: addons/acme_hpmk/hpmk_open.p3d and the models made from it (hpmk_staged_sked.p3d,
hpmk_staged_talon.p3d, hpmk_under_ground.p3d, hpmk_under_talon.p3d, tools/build_hpmk_staged.py).

The opened shell as drawn has its hood as two skins of the same shape, one inside the other: the outer one of the
shell's cloth (hpmk_out) and the inner one of the blue fleece lining (hpmk_in). Under a casualty who is prepped for
the kit (hpmk_under_*, the half he lies on pressed flat) the two skins lie on each other and the blue one shows
through the cloth in stripes: "the hood on the HPMK also reads blue when it should just be the empty hood of the HPMK
where a patient is in it" (mavis, 2026-12-14). The shell he wears has no blue at the hood either (the photographs show
none, tools/fit_hpmk_worn.py). So the hood's inner skin is given the shell's own cloth: every face of the drawn model
that lies wholly beyond the shell's head-end hem (HOOD_FROM along it, in hpmk_open.p3d's own axes) and is of the
lining. Nothing else changes: points, UVs, faces, selections and their order (the staged and under models have
hpmk_open.p3d's faces in its order, which is how their hood faces are found). Run it again after
build_hpmk_staged.py or a new hpmk_open.p3d; a model already done is left as it is.

  python tools/hpmk_hood_lining.py
"""
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "addons/acme_hpmk"
SOURCE = "hpmk_open.p3d"
MADE = ("hpmk_staged_sked.p3d", "hpmk_staged_talon.p3d", "hpmk_under_ground.p3d", "hpmk_under_talon.p3d")
HOOD_FROM = 0.805     # along the drawn shell, m: its lining ends at 0.79, the hem at 0.86, the hood runs 0.81 to 1.13
LINING = rb"acme_hpmk\data\hpmk_in_co.paa"
CLOTH = (rb"acme_hpmk\data\hpmk_out_co.paa", rb"acme_hpmk\data\hpmk_out.rvmat")
VISUAL = 4            # the levels that are drawn (the rest have no pictures)


def read(path):
    """The levels of a model file, each kept as bytes but its faces (as tools/fit_hpmk_worn.py reads them)."""
    d = Path(path).read_bytes()
    count = struct.unpack_from("<I", d, 8)[0]
    c = 12
    levels = []
    for _ in range(count):
        assert d[c:c + 4] == b"P3DM"
        _, _, npts, nnrm, nfaces, _ = struct.unpack_from("<6I", d, c + 4)
        start = c
        c += 28
        pts = np.frombuffer(d, "<f4", npts * 4, c).reshape(npts, 4)[:, :3].astype(float)
        c += npts * 16 + nnrm * 12
        faces = []
        for _ in range(nfaces):
            n = struct.unpack_from("<I", d, c)[0]
            ids = [struct.unpack_from("<I", d, c + 4 + 16 * j)[0] for j in range(n)]
            e = d.index(0, c + 72)
            e2 = d.index(0, e + 1)
            faces.append(dict(ids=ids, at=c, tex=d[c + 72:e], mat=d[e + 1:e2], end=e2 + 1))
            c = e2 + 1
        assert d[c:c + 4] == b"TAGG"
        c += 4
        while True:
            e = d.index(0, c + 1)
            name = d[c + 1:e].decode("latin1")
            size = struct.unpack_from("<I", d, e + 1)[0]
            c = e + 5 + size
            if name == "#EndOfFile#":
                break
        c += 4
        levels.append(dict(pts=pts, faces=faces, start=start, end=c))
    return d, levels


def hood_faces(levels):
    """Per drawn level: the faces that lie wholly beyond the head-end hem (in hpmk_open.p3d's axes)."""
    return [{k for k, f in enumerate(lv["faces"]) if all(lv["pts"][i][2] >= HOOD_FROM for i in f["ids"])}
            for lv in levels[:VISUAL]]


def reclothe(path, hood):
    """The lining's faces among those of the hood get the cloth. Returns how many were changed."""
    d, levels = read(path)
    out = bytearray()
    done = 0
    for li, lv in enumerate(levels):
        c = lv["start"]
        for k, f in enumerate(lv["faces"]):
            if li < VISUAL and k in hood[li] and f["tex"].lower() == LINING:
                out += d[c:f["at"] + 72] + CLOTH[0] + b"\0" + CLOTH[1] + b"\0"
                done += 1
            else:
                out += d[c:f["end"]]
            c = f["end"]
        out += d[c:lv["end"]]
    whole = d[:levels[0]["start"]] + bytes(out) + d[levels[-1]["end"]:]
    if done:
        Path(path).write_bytes(whole)
    return done


def main():
    _, levels = read(DIR / SOURCE)
    hood = hood_faces(levels)
    print("hood faces per level: %s" % [len(h) for h in hood])
    for name in (SOURCE,) + MADE:
        _, mine = read(DIR / name)
        assert [len(lv["faces"]) for lv in mine[:VISUAL]] == [len(lv["faces"]) for lv in levels[:VISUAL]], name
        print("%-24s %d faces of the hood's lining given the shell's cloth" % (name, reclothe(DIR / name, hood)))


if __name__ == "__main__":
    main()
