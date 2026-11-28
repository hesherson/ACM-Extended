"""The Ventway Sparrow with its oxygen cylinder (B409, 2026-11-28: "replace the ventilator's model"): the ventilator
with its FiO2 mixer as it is (addons/acme_ventway/ventway_mixer.p3d, ventway_mixer_circuit.p3d), and beside it the
oxygen tank of tools/build_o2_tanks.py, the D or the M9, with a green hose from the regulator's barb to the mixer's
inlet. Before, a cylinder of its own was part of the ventilator's model.

  ventway_o2.p3d, ventway_o2_circuit.p3d            with the D (425 l)
  ventway_o2_m9.p3d, ventway_o2_m9_circuit.p3d      with the M9 (255 l)

The tank lies along the ventilator's x, 33 cm behind it, on the ground (y -0.030), its valve at the -x end, turned
so that the regulator's barb is on the ventilator's side; both tanks have the valve at the same place, so the hose
is one shape. The tank's pictures are its own (acm_extended\\data\\o2). Each of the other levels (shadow, geometry,
physics, view and fire geometry) gets two shapes more, for the cylinder and for the valve with the regulator, and
the memory level the point "o2_cylinder_valve".

    python tools/build_ventway_o2.py
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_o2_tanks as T                                       # noqa: E402
from build_pocket_bvm import PModel, R, col, unit                # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "addons/acme_ventway"
PREFIX = "acm_extended\\data\\o2\\"
POINT_FLAGS = 0x02000000

GROUND = -0.030                                  # what the ventilator stands on, in its own axes
AXIS_Z = 0.330                                   # the tank's axis: this far behind the ventilator
VALVE_X = -0.1815                                # the neck's rim, for both tanks
MIXER_INLET = np.array((0.054, -0.006, 0.215))   # where the hose's nut ends on the mixer (the old model's fitting)
HOSE_R = 0.0052
HOSE = col(0.030, 0.235, 0.100)                  # green oxygen hose (half as bright as it shows)
QUALITY = {0.0: 1.0, 1.0: 0.5, 2.0: 0.25, 3.0: 0.25}
MASS = {"d": (2.6, 0.4), "m9": (1.7, 0.4)}       # kg: the cylinder, the valve with the regulator


# ---- the model file, kept whole ------------------------------------------------------------------------------------
def read(path):
    b = Path(path).read_bytes()
    assert b[:4] == b"MLOD"
    count = struct.unpack_from("<I", b, 8)[0]
    o = 12
    lods = []
    for _ in range(count):
        assert b[o:o + 4] == b"P3DM"
        _, _, npt, nn, nf, flags = struct.unpack_from("<6I", b, o + 4)
        o += 28
        pts = [struct.unpack_from("<3fI", b, o + 16 * i) for i in range(npt)]
        o += 16 * npt
        nrm = [struct.unpack_from("<3f", b, o + 12 * i) for i in range(nn)]
        o += 12 * nn
        faces = []
        for _f in range(nf):
            cnt = struct.unpack_from("<I", b, o)[0]
            vs = [struct.unpack_from("<IIff", b, o + 4 + 16 * j) for j in range(4)]
            fl = struct.unpack_from("<I", b, o + 68)[0]
            o += 72
            e = b.index(b"\0", o); tex = b[o:e]; o = e + 1
            e = b.index(b"\0", o); mat = b[o:e]; o = e + 1
            faces.append([cnt, vs, fl, tex, mat])
        assert b[o:o + 4] == b"TAGG"
        o += 4
        tags = []
        while True:
            o += 1
            e = b.index(b"\0", o); name = b[o:e]; o = e + 1
            size = struct.unpack_from("<I", b, o)[0]
            data = b[o + 4:o + 4 + size]
            o += 4 + size
            if name == b"#EndOfFile#":
                break
            tags.append([name, data])
        res = struct.unpack_from("<f", b, o)[0]
        o += 4
        lods.append(dict(flags=flags, pts=pts, nrm=nrm, faces=faces, tags=tags, res=res))
    return lods


def write(path, lods):
    b = bytearray(b"MLOD" + struct.pack("<II", 257, len(lods)))
    for lv in lods:
        b += b"P3DM" + struct.pack("<6I", 28, 256, len(lv["pts"]), len(lv["nrm"]), len(lv["faces"]), lv["flags"])
        for p in lv["pts"]:
            b += struct.pack("<3fI", *p)
        for n in lv["nrm"]:
            b += struct.pack("<3f", *n)
        for cnt, vs, fl, tex, mat in lv["faces"]:
            b += struct.pack("<I", cnt)
            for v in vs:
                b += struct.pack("<IIff", *v)
            b += struct.pack("<I", fl) + tex + b"\0" + mat + b"\0"
        b += b"TAGG"
        for name, data in lv["tags"]:
            b += b"\x01" + name + b"\0" + struct.pack("<I", len(data)) + data
        b += b"\x01#EndOfFile#\0" + struct.pack("<I", 0) + struct.pack("<f", lv["res"])
    Path(path).write_bytes(bytes(b))


def add(lv, part, selection=None, mass=None, sharp=False):
    """Put a PModel level (file axes) into a level of the model: points, normals, faces, and every tag kept in step.
    selection: the new points and faces become this named selection. mass: kg, shared by the new points.
    sharp: every edge of the new faces is a sharp one (shadow and geometry shapes)."""
    np0, nn0, nf0 = len(lv["pts"]), len(lv["nrm"]), len(lv["faces"])
    for p in part["points"]:
        lv["pts"].append((float(p[0]), float(p[1]), float(p[2]), POINT_FLAGS))
    lv["nrm"] += [tuple(float(c) for c in n) for n in part["normals"]]
    uvs = bytearray()
    edges = set()
    for corners, tex, mat in part["faces"]:
        vs = [(np0 + i, nn0 + ni, u, v) for i, ni, u, v in corners]
        for k in range(len(vs)):
            edges.add(tuple(sorted((vs[k][0], vs[(k + 1) % len(vs)][0]))))
            uvs += struct.pack("<ff", vs[k][2], vs[k][3])
        lv["faces"].append([len(vs), vs + [(0, 0, 0.0, 0.0)] * (4 - len(vs)), 0, tex.encode("latin1"), mat.encode("latin1")])
    npn, nfn = len(part["points"]), len(part["faces"])
    seen = False
    for tag in lv["tags"]:
        name, data = tag
        if name == b"#UVSet#":
            tag[1] = data + bytes(uvs)
        elif name == b"#Mass#":
            tag[1] = data + struct.pack("<%df" % npn, *([(mass or 0.0) / npn] * npn))
        elif name == b"#SharpEdges#":
            if sharp:
                tag[1] = data + b"".join(struct.pack("<II", a, c) for a, c in sorted(edges))
        elif not name.startswith(b"#"):
            assert len(data) == np0 + nf0, (name, len(data), np0, nf0)
            own = selection is not None and name == selection.encode()
            seen = seen or own
            tag[1] = data[:np0] + (b"\x01" if own else b"\0") * npn + data[np0:] + (b"\x01" if own else b"\0") * nfn
    if selection is not None and not seen:
        lv["tags"].append([selection.encode(), b"\0" * np0 + b"\x01" * npn + b"\0" * nf0 + b"\x01" * nfn])


# ---- the tank in the ventilator's axes -----------------------------------------------------------------------------
def centre(tank):
    return np.array((VALVE_X + T.TANKS[tank]["length"] / 2, GROUND, AXIS_Z))


def place(p, tank):
    """A point of the tank's own model (file axes: along z, valve +z, lying on y 0) in the ventilator's."""
    p = np.asarray(p, float)
    return centre(tank) + np.stack([-p[..., 2], p[..., 1], p[..., 0]], -1)


def tank_part(tank, q, res):
    m, barb = T.build(tank, q, PREFIX)
    m.pts = [R(place(R(p), tank)) for p in m.pts]
    return m.level(res), place(barb, tank)


# ---- the hose ------------------------------------------------------------------------------------------------------
def spline(points, per):
    """Through the points (Catmull-Rom), `per` steps between each two."""
    P = [np.asarray(p, float) for p in points]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * P[i]) + (-P[i - 1] + P[i + 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t
                              + (-P[i - 1] + 3 * P[i] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
    out.append(P[-2])
    return out


def hose_line(barb):
    """From the barb (the hose is pushed 12 mm on) down beside the cylinder's shoulder onto the ground, along the
    cylinder, and round into the mixer's inlet. Clear of the cylinder by 2 mm and more all the way."""
    lie = GROUND + HOSE_R + 0.0003
    e = MIXER_INLET
    return [barb + np.array((-0.012, 0, 0)), barb + np.array((0.016, -0.002, -0.004)), (-0.128, 0.004, 0.262),
            (-0.070, lie, 0.276), (-0.005, lie, 0.288), (0.035, lie, 0.275), (0.052, -0.017, 0.250),
            (e[0], e[1] - 0.002, e[2] + 0.014), e + np.array((0, 0, -0.004))]


def hose_points(barb, per):
    """The hose's middle line; a curve through points dips a little past them, so it is kept off the ground here."""
    lie = GROUND + HOSE_R + 0.0003
    return [np.array((p[0], max(p[1], lie), p[2])) for p in spline(hose_line(barb), per)]


def sweep(m, line, r, sides, tex):
    rings, cen = [], []
    up = np.array((0.0, 1.0, 0.0))
    for i, c in enumerate(line):
        t = unit(line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)])
        a = unit(np.cross(t, up)) if abs(t @ up) < 0.98 else np.array((1.0, 0, 0))
        b = np.cross(a, t)
        rings.append([c + r * (math.cos(2 * math.pi * j / sides) * b + math.sin(2 * math.pi * j / sides) * a) for j in range(sides)])
        cen.append(c)
    rings = np.array(rings)
    m.grid(rings, tex, rings - np.array(cen)[:, None, :])


def hose_part(barb, q, res):
    m = PModel()
    look = T.Look("d", PREFIX)
    sides = max(5, int(12 * q))
    line = hose_points(barb, max(2, int(7 * q)))
    sweep(m, line, HOSE_R, sides, HOSE)
    chrome = lambda i, f: T.hw_uv("chrome", f, 0.5)                # noqa: E731
    brass = lambda i, f: T.hw_uv("brass", f, 0.5)                  # noqa: E731
    # the ferrule that holds the hose on the barb
    X = np.array((1.0, 0, 0))
    f0 = barb + np.array((-0.0125, 0, 0))
    T.rev(m, [(0.0, 0.0), (0.0066, 0.0), (0.0070, 0.0008), (0.0070, 0.0045), (0.0064, 0.0052), (0.0064, 0.0098),
              (0.0070, 0.0105), (0.0070, 0.0142), (0.0066, 0.0150), (HOSE_R, 0.0150)], f0, X, (0, 1, 0), max(8, sides), look.hw, look.hw_mat, uv=chrome)
    # the nut on the mixer's inlet: a hex with a sleeve the hose comes out of
    e = MIXER_INLET
    Z = np.array((0.0, 0.0, 1.0))
    n0 = e + np.array((0, 0, -0.029))
    T.rev(m, [(0.0, 0.0), (0.0095, 0.0), (0.0100, 0.0008), (0.0100, 0.0132), (0.0095, 0.0140), (0.0072, 0.0140)], n0, Z, (0, 1, 0), 6,
          look.hw, look.hw_mat, uv=brass, smooth=False)
    T.rev(m, [(0.0072, 0.0140), (0.0072, 0.0260), (0.0066, 0.0270), (HOSE_R, 0.0270)], n0, Z, (0, 1, 0), max(8, sides), look.hw, look.hw_mat, uv=chrome)
    return m.level(res)


# ---- the shapes of the other levels ----------------------------------------------------------------------------------
def prism(x0, x1, y0, y1, z0, z1, cut, triangles):
    """A box along x with its four long edges cut off by `cut` (eight sides); whole faces, or triangles for a shadow."""
    ring = [(y1 - cut, z1), (y1, z1 - cut), (y1, z0 + cut), (y1 - cut, z0), (y0 + cut, z0), (y0, z0 + cut), (y0, z1 - cut), (y0 + cut, z1)]
    m = PModel()
    mid = np.array(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    a = [m.addf((x0, y, z)) for y, z in ring]
    c = [m.addf((x1, y, z)) for y, z in ring]
    for k in range(8):
        kk = (k + 1) % 8
        out = np.array((0.0, ring[k][0] + ring[kk][0], ring[k][1] + ring[kk][1])) / 2 - np.array((0, mid[1], mid[2]))
        if triangles:
            m.quad([a[k], a[kk], c[kk]], "", out, smooth=False)
            m.quad([a[k], c[kk], c[k]], "", out, smooth=False)
        else:
            m.quad([a[k], a[kk], c[kk], c[k]], "", out, smooth=False)
    for ids, out in ((a, (-1.0, 0, 0)), (c, (1.0, 0, 0))):
        for k in range(1, 7):
            m.quad([ids[0], ids[k], ids[k + 1]], "", out, smooth=False)
    return m


def shapes(tank, triangles, res):
    r = T.CYL_R
    c = centre(tank)
    half = T.TANKS[tank]["length"] / 2
    body = prism(c[0] - half, c[0] + half, GROUND + 0.004, GROUND + 2 * r - 0.004, AXIS_Z - r + 0.005, AXIS_Z + r - 0.005, 0.030, triangles)
    # the valve and the regulator: from the neck's rim to the top of the post, as wide as the knob and the T-handle
    reg = prism(VALVE_X - 0.082, VALVE_X, GROUND + 0.012, GROUND + r + 0.066, AXIS_Z - 0.086, AXIS_Z + 0.080, 0.022, triangles)
    return body.level(res), reg.level(res)


def build(source, out, tank):
    lods = read(DIR / source)
    components = max([int(name[9:]) for lv in lods for name, _ in lv["tags"] if name.startswith(b"component")] or [0])
    barb = None
    for lv in lods:
        res = lv["res"]
        if res < 100:
            q = QUALITY[round(res)]
            part, barb = tank_part(tank, q, res)
            add(lv, part)
            add(lv, hose_part(barb, q, res))
        elif abs(res - 1e15) < 1e9:                                     # memory
            add(lv, dict(points=[(VALVE_X, GROUND + T.CYL_R, AXIS_Z)], normals=[], faces=[]), selection="o2_cylinder_valve")
        else:                                                           # shadow, geometry, physics, view, fire
            shadow = abs(res - 10000) < 1
            body, reg = shapes(tank, shadow, res)
            has_mass = any(name == b"#Mass#" for name, _ in lv["tags"])
            for k, (part, kg) in enumerate(zip((body, reg), MASS[tank])):
                add(lv, part, selection=None if shadow else "component%02d" % (components + 1 + k), mass=kg if has_mass else None, sharp=True)
    write(DIR / out, lods)
    print("%s: %s, barb %s" % (out, " / ".join(str(len(lv["faces"])) for lv in lods[:4]), np.round(barb, 4).tolist()))


def main():
    for tank, name in (("d", "ventway_o2"), ("m9", "ventway_o2_m9")):
        build("ventway_mixer.p3d", name + ".p3d", tank)
        build("ventway_mixer_circuit.p3d", name + "_circuit.p3d", tank)


if __name__ == "__main__":
    main()
