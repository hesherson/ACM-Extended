"""Straight 15 cm links for pinned tubing and a compact hard-surface cord anchor."""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from build_pocket_bvm import OUT, RES_PROPS, PModel, col, write


def cylinder(name, radius, length, colour):
    mesh = PModel()
    mesh.revolve([(0, 0), (radius, 0), (radius, length), (0, length)],
                 np.zeros(3), np.array([0., 1., 0.]), np.array([0., 0., 1.]), 8, colour)
    write(OUT / name, [mesh.level(1.0, RES_PROPS)])


def braid_maps():
    """One seamless square of sixteen-carrier-pair, two-over-two nylon braid."""
    v, u = (np.indices((256, 256)) + 0.5) / 256
    right = 4 * (u + v)
    left = 4 * (u - v)

    def yarn(across, along, direction):
        carrier = np.floor(across + 0.5)
        offset = across - carrier
        crown = np.cos(np.pi * offset)
        # The carrier sinks beneath its two neighbours, then rises over the next two.
        lift = direction * np.cos(np.pi / 2 * (along - carrier - 0.5 * direction))
        phase = 2 * np.pi * (5 * offset + 0.25 * along)
        filaments = np.cos(phase + 0.5 * np.sin(2 * np.pi * along / 4))
        return crown * (0.63 + 0.32 * lift + 0.045 * filaments)

    relief = np.maximum(yarn(right, left, 1), yarn(left, right, -1))
    shade = 0.72 + 0.36 * relief
    color = shade[..., None] * np.array([181, 151, 111])
    # Central differences wrap on both axes so the light follows the yarn across tiles.
    dx = np.roll(relief, -1, 1) - np.roll(relief, 1, 1)
    dy = np.roll(relief, -1, 0) - np.roll(relief, 1, 0)
    normal = np.stack((-3 * dx, 3 * dy, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    spec = np.stack((np.full_like(relief, 255), 24 + 30 * relief, 40 + 25 * relief), axis=-1)
    return {"co": color, "nohq": 127.5 * (normal + 1), "smdi": spec}


def braided_cord():
    """Build only the visible 15 cm cord link and its shared sheath material."""
    from make_hpmk_lining import TO_PAA
    from o2_tank_textures import RVMAT

    data = OUT.parent / "data"
    name = "cord_550_tan"
    prefix = "acm_extended\\data\\"
    texture = prefix + name + "_co.paa"
    mesh = PModel({texture: prefix + name + ".rvmat"})
    radius, length = 0.002, 0.15
    angles = np.arange(8) * np.pi / 4
    bottom = np.column_stack((radius * np.sin(angles), np.zeros(8), radius * np.cos(angles)))
    rings = np.stack((bottom, bottom + [0, length, 0]))

    def wrap(p, seam=False):
        turn = np.arctan2(p[0], p[2]) / (2 * np.pi) % 1
        return (4 if seam else 4 * turn, 48 * p[1] / length)

    ends = mesh.grid(rings, texture, lambda p: [p[0], 0, p[2]], uvf=wrap)
    # Flat caps use the side vertices without bending their radial shading normals.
    for ring, up in zip(ends, (-1, 1)):
        for i in (1, 3, 5):
            indices = [0, i, i + 1, i + 2]
            uv = [(bottom[j, 0] / radius, bottom[j, 2] / radius) for j in indices]
            mesh.quad([ring[j] for j in indices], texture, [0, up, 0], smooth=False, uv=uv)

    converter = shutil.which("ImageToPAA") or TO_PAA
    with tempfile.TemporaryDirectory(dir=data) as tmp:
        work = Path(tmp)
        for kind, pixels in braid_maps().items():
            png = work / f"{name}_{kind}.png"
            Image.fromarray(np.rint(pixels).astype(np.uint8)).save(png)
            subprocess.run([converter, png, png.with_suffix(".paa")], check=True)
        material = RVMAT.partition("\n")[2] % dict(
            prefix=prefix, name=name, spec="0.12", power="24", fresnel="1.5,0.2")
        (work / f"{name}.rvmat").write_text(material, encoding="ascii")
        model = work / "acme_cord_link.p3d"
        write(model, [mesh.level(1.0, RES_PROPS)])
        for suffix in ("_co.paa", "_nohq.paa", "_smdi.paa", ".rvmat"):
            (work / (name + suffix)).replace(data / (name + suffix))
        model.replace(OUT / model.name)


def cable_link():
    """B441: the Megacode Kelly laptop cable, one 15 cm link a point (fn_megacodeCableLocal.sqf), about 5 mm, near black."""
    cylinder("acme_cable_link.p3d", 0.0025, 0.15, col(0.07, 0.075, 0.08))


def aim_marker():
    mesh = PModel()
    radius = 0.014
    profile = [(radius * np.cos(a), radius * np.sin(a)) for a in np.linspace(-np.pi/2, np.pi/2, 9)]
    mesh.revolve(profile, np.zeros(3), np.array([0., 1., 0.]), np.array([0., 0., 1.]), 12, col(0.05, 0.95, 0.12))
    write(OUT / "cord_aim.p3d", [mesh.level(1.0, RES_PROPS)])


def anchor_knot():
    """Sweep one continuous 4 mm strand from the live rope to the wall and back around its standing part."""
    tex = r"acm_extended\data\cord_550_tan_co.paa"
    mesh = PModel({tex: r"acm_extended\data\cord_550_tan.rvmat"})
    # Millimetres along the standing part. The bight reaches the hard surface
    # 45 mm behind the attachment origin. The free end crosses the last turn.
    controls = [[0, 0, 0], [0, 0, 8], [0, 0, 30], [0, 0, 51],
                [0.5, 0, 55], [3.5, 0, 58], [7, 0, 56], [8, 0, 51],
                [7.5, 0, 40], [6, -1, 33], [4.5, -1, 28]]
    for a in np.linspace(0, 4 * np.pi, 29):
        controls.append([4.4 * np.cos(a), 4.4 * np.sin(a), 25 - 15 * a / (4 * np.pi)])
    controls.extend([[4.4, 3, 8], [2, 6, 9], [-2, 6, 12],
                     [-6, 3.8, 13], [-10, 2, 15], [-15, 1.5, 20]])
    axis = np.array([0., -.62, -np.sqrt(1 - .62**2)])  # file space: Y up, Z out of wall
    right = np.array([1., 0., 0.])
    coords = np.asarray(controls) @ np.stack([right, np.cross(axis, right), axis]) / 1000
    distances = np.r_[0, np.cumsum(np.linalg.norm(np.diff(coords, axis=0), axis=1))]
    slopes = np.gradient(coords, distances, axis=0)
    centers = []
    for i, length in enumerate(np.diff(distances)):
        for t in np.linspace(0, 1, max(2, int(np.ceil(length / .002))), endpoint=False):
            centers.append((1 + 2*t)*(1-t)**2 * coords[i] + t*(1-t)**2 * length*slopes[i]
                           + t*t*(3-2*t) * coords[i+1] + t*t*(t-1) * length*slopes[i+1])
    centers = np.array([*centers, coords[-1]])
    directions = np.gradient(centers, axis=0)
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(centers, axis=0), axis=1))] * (48 / .15)
    angles = np.arange(8) * np.pi / 4
    rings = []
    for i, (center, direction) in enumerate(zip(centers, directions)):
        # Transport the frame along the bend so the braid never flips at a turn.
        right = right - direction * (right @ direction)
        right /= np.linalg.norm(right)
        normals = np.outer(np.cos(angles), right) + np.outer(np.sin(angles), np.cross(direction, right))
        rings.append([mesh.addf(p) for p in center + .002 * normals])
        if i == 0:
            continue
        for j in range(8):
            k = (j + 1) % 8
            mesh.quad([rings[i-1][j], rings[i-1][k], rings[i][k], rings[i][j]], tex,
                      normals[j] + normals[k], uv=[(j/2, along[i-1]), ((j+1)/2, along[i-1]),
                                                    ((j+1)/2, along[i]), (j/2, along[i])])
    for ring, normal in ((rings[0], -directions[0]), (rings[-1], directions[-1])):
        for j in (1, 3, 5):
            indices = [0, j, j+1, j+2]
            mesh.quad([ring[k] for k in indices], tex, normal, smooth=False,
                      uv=[(.5 + .5*np.cos(angles[k]), .5 + .5*np.sin(angles[k])) for k in indices])
    write(OUT / "acme_cord_pin.p3d", [mesh.level(1.0, RES_PROPS)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cord-only", action="store_true", help="build only the braided 550 cord")
    parser.add_argument("--o2-only", action="store_true", help="build only the oxygen hose links")
    parser.add_argument("--cable-only", action="store_true", help="build only the Megacode Kelly cable link")
    args = parser.parse_args()
    if args.cord_only:
        braided_cord()
        raise SystemExit(0)
    if args.cable_only:
        cable_link()
        raise SystemExit(0)
    if args.o2_only:
        cylinder("acme_o2_link.p3d", 0.0032, 0.15, col(0.26, 0.52, 0.32))
        cylinder("acme_o2_tube_link.p3d", 0.0032, 0.05, col(0.26, 0.52, 0.32))
        raise SystemExit(0)
    from build_iv_administration_set import iv_tubing
    iv_tubing()
    aim_marker()
    cylinder("acme_o2_link.p3d", 0.0032, 0.15, col(0.26, 0.52, 0.32))
    # (B431: the oxygen hose is drawn with 5 cm links, as the IV tube; the 15 cm link is the fallback's.)
    cylinder("acme_o2_tube_link.p3d", 0.0032, 0.05, col(0.26, 0.52, 0.32))
    braided_cord()
    anchor_knot()
    cylinder("acme_cord_slot.p3d", 0.0025, 0.005, col(0.14, 0.13, 0.075))
    cable_link()
