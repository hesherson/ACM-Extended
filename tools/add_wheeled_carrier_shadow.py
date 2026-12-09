#!/usr/bin/env python3
"""Put the shadow volumes into the wheeled carrier's and case's models without drawing them again (B419 fix).

build_wheeled_carrier.py now writes a shadow volume (resolution 10000) with each model, but drawing the case needs the
Hardigg chest's source package. This writes the same shadow volumes (build_wheeled_carrier.shadow_of / case_shadow)
into the models that are already in addons/acme_talon/carrier: a level of resolution 10000 already there is replaced,
otherwise the new one goes in after the visual levels. Every other level is copied byte for byte.

    python tools/add_wheeled_carrier_shadow.py
"""
import struct
import sys
from pathlib import Path
from struct import unpack_from

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_wheeled_carrier as W                                              # noqa: E402
from build_pocket_bvm import PModel, write                                     # noqa: E402


def levels_of(data):
    """[(resolution, bytes)] of an MLOD file (as tools/build_sked_shadow.py walks it)."""
    assert data[:4] == b"MLOD", "not a source model"
    out, cursor = [], 12
    for _ in range(unpack_from("<I", data, 8)[0]):
        begin = cursor
        points, normals, faces = unpack_from("<3I", data, cursor + 12)
        cursor = cursor + 28 + points * 16 + normals * 12
        for _ in range(faces):
            end = data.index(0, cursor + 72)
            cursor = data.index(0, end + 1) + 1
        cursor += 4
        while True:
            end = data.index(0, cursor + 1)
            name = bytes(data[cursor + 1:end])
            cursor = end + 5 + unpack_from("<I", data, end + 1)[0]
            if name == b"#EndOfFile#":
                break
        res = unpack_from("<f", data, cursor)[0]
        cursor += 4
        out.append((res, bytes(data[begin:cursor])))
    assert cursor == len(data), "trailing bytes"
    return out


def shadow_bytes(draw):
    m = PModel()
    draw(m, False)
    level = m.level(W.SV_RES, {"autocenter": "0"})
    tmp = Path(__file__).resolve().parent / "_sv_tmp.p3d"
    write(tmp, [level])
    data = tmp.read_bytes()
    tmp.unlink()
    return levels_of(data)[0][1], level


def closed(level):
    """Every edge of a shadow volume must have exactly two faces, run the two ways."""
    edges = {}
    for corners, _, _ in level["faces"]:
        ids = [c[0] for c in corners]
        for i in range(len(ids)):
            e = (ids[i], ids[(i + 1) % len(ids)])
            edges[e] = edges.get(e, 0) + 1
    bad = [e for e, n in edges.items() if n != 1 or edges.get((e[1], e[0]), 0) != 1]
    return len(bad)


def main():
    for name, draw in (("wheel_carrier", W.shadow_of(W.frame)), ("wheel_case", W.case_shadow)):
        path = W.OUT / (name + ".p3d")
        lv = levels_of(path.read_bytes())
        sv, level = shadow_bytes(draw)
        bad = closed(level)
        assert bad == 0, "%s: shadow volume not closed (%d edges)" % (name, bad)
        kept = [(r, b) for r, b in lv if not (9999 < r < 10001)]
        at = sum(1 for r, _ in kept if r < 1000)
        kept.insert(at, (W.SV_RES, sv))
        path.write_bytes(b"MLOD" + struct.pack("<II", 257, len(kept)) + b"".join(b for _, b in kept))
        print("%s.p3d: levels %s, shadow volume %d faces, closed" % (name, [r for r, _ in kept], len(level["faces"])))


if __name__ == "__main__":
    main()
