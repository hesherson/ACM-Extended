"""The tape on the HPMK-I's TCCC card shows the casualty's triage: addons/acme_hpmk/hpmk_worn.p3d and
hpmk_worn_sked.p3d (the closed shell, the only ones that carry the card, tools/hpmk_tccc_card.py).

The two strips of tape over the card's top corners are made a selection of their own, "tape" (model.cfg: a section of
hpmk_worn), so that the shell's classes can give it a color (acme_hpmk config.cpp: ACME_HPMK_Worn is white, its
_T1 to _T4 classes green, yellow, red and black, ACME_fnc_hpmkDress picks one from the ACE triage level). The tape is
every face of the card's tape (hpmk_co.paa, in its corner of the picture: u <= 0.125, v >= 0.875), and its points.
Nothing else changes: points, faces, textures and the other selections are kept byte for byte. Run it again after
tools/hpmk_tccc_card.py makes a new shell; a model that has the selection already is left as it is.

  python tools/hpmk_tape_selection.py
"""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "addons/acme_hpmk"
MODELS = ("hpmk_worn.p3d", "hpmk_worn_sked.p3d")
NAME = "tape"
SHELL = b"hpmk_co.paa"


def read(path):
    """The levels of a model file: where each one's selections end, its points' count and its tape's faces."""
    d = Path(path).read_bytes()
    count = struct.unpack_from("<I", d, 8)[0]
    c = 12
    levels = []
    for _ in range(count):
        assert d[c:c + 4] == b"P3DM"
        _, _, npts, nnrm, nfaces, _ = struct.unpack_from("<6I", d, c + 4)
        c += 28 + npts * 16 + nnrm * 12
        tape_faces, tape_pts = [], set()
        for k in range(nfaces):
            n = struct.unpack_from("<I", d, c)[0]
            vs = [struct.unpack_from("<IIff", d, c + 4 + 16 * j) for j in range(n)]
            e = d.index(0, c + 72)
            e2 = d.index(0, e + 1)
            tex = d[c + 72:e].lower()
            if SHELL in tex:
                u = sum(v[2] for v in vs) / n
                w = sum(v[3] for v in vs) / n
                if u <= 0.125 and w >= 0.875:
                    tape_faces.append(k)
                    tape_pts.update(v[0] for v in vs)
            c = e2 + 1
        assert d[c:c + 4] == b"TAGG"
        c += 4
        names = []
        while True:
            start = c
            e = d.index(0, c + 1)
            name = d[c + 1:e].decode("latin1")
            size = struct.unpack_from("<I", d, e + 1)[0]
            c = e + 5 + size
            if name == "#EndOfFile#":
                eof = start
                break
            names.append(name)
        c += 4
        levels.append(dict(npts=npts, nfaces=nfaces, faces=tape_faces, pts=tape_pts, names=names, eof=eof))
    return d, levels


def tag(level):
    pts = bytearray(level["npts"])
    for i in level["pts"]:
        pts[i] = 1
    faces = bytearray(level["nfaces"])
    for k in level["faces"]:
        faces[k] = 1
    data = bytes(pts) + bytes(faces)
    return b"\x01" + NAME.encode() + b"\0" + struct.pack("<I", len(data)) + data


def select(path):
    """Adds the tape's selection to every level that has the tape. Returns the faces selected per level."""
    d, levels = read(path)
    out = bytearray()
    c = 0
    done = []
    for lv in levels:
        if lv["faces"] and NAME not in lv["names"]:
            out += d[c:lv["eof"]] + tag(lv)
            c = lv["eof"]
            done.append(len(lv["faces"]))
    out += d[c:]
    if done:
        Path(path).write_bytes(bytes(out))
    return done


def main():
    for name in MODELS:
        print("%-20s tape selection added, faces per level: %s" % (name, select(DIR / name)))


if __name__ == "__main__":
    main()
