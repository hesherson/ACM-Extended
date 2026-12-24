"""Re-sweep just the ACCUVAC suction hose in the three editable visual LODs."""
from pathlib import Path

import numpy as np

from straighten_accuvac_tip import lods

# Pump socket to the straight Yankauer ferrule. Cubic handles are in model millimetres.
# Lift the return over the wand at their crossing, then approach the ferrule on its axis.
PATH = [
    (178,124,-69),
    (178,124,-105), (175,114,-109), (175,62,-126),
    (175,10,-143), (169,-42,-153), (168,-91,-169),
    (167,-125,-180), (179,-135,-192), (207,-135,-225),
    (235,-135,-258), (278,-135,-329), (220,-135,-367),
    (162,-135,-405), (38,-135,-417), (-81,-135,-392),
    (-141,-135,-379), (-192,-126,-321), (-192,-118,-267),
    (-192,-113,-215), (-141,-134.2,-162), (-45,-134.2,-162),
    (22,-134.2,-162), (38,-134.2,-199), (-4,-134.2,-210),
    (-23,-134.2,-215), (-39,-134.2,-223.2), (-61,-134.2,-232.42),
]
RINGS = [(3732,4812,10), (2990,3354,7), (1491,1621,5)]


def unit(x):
    return x / np.linalg.norm(x)


def sweep(data):
    t = np.linspace(0, 1, 151)[1:, None]
    shape = np.hstack([(1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3])
    curve = np.vstack([PATH[0]] + [shape @ PATH[i:i+4] for i in range(0, len(PATH)-1, 3)]) / 1000
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    for lod, (points, normals, by_point, _) in enumerate(lods(data)):
        if lod >= len(RINGS):
            continue
        start, end, sides = RINGS[lod]
        rings = np.ndarray(((end-start)//sides, sides, 3), '<f', data, points+16*start,
                           strides=(16*sides, 16, 4))
        # Give tight bends extra sections, even in the distance mesh.
        direction = np.diff(curve, axis=0) / np.diff(arc)[:, None]
        bend = np.r_[0., np.linalg.norm(np.diff(direction, axis=0), axis=1).cumsum(), 0.]
        bend[-1] = bend[-2]
        density = arc + .15 * bend
        samples = np.interp(np.linspace(0, density[-1], len(rings)), density, arc)
        centers = np.stack([np.interp(samples, arc, axis) for axis in curve.T], axis=1)
        tangents = np.stack([np.interp(samples, arc, axis) for axis in np.gradient(curve, arc, axis=0).T], axis=1)
        old = rings[0] - rings[0].mean(0)
        assert np.allclose(np.linalg.norm(old, axis=1), .0052, atol=1e-6)
        sign = np.sign(np.cross(old[0], old[1]) @ tangents[0])
        side = old[0]
        for i, tangent in enumerate(tangents):
            forward = unit(tangent)
            side = unit(side - forward * (side @ forward))
            up = np.cross(forward, side)
            for j in range(sides):
                angle = sign * j * 2 * np.pi / sides
                radial = np.cos(angle)*side + np.sin(angle)*up
                rings[i,j] = centers[i] + .0052*radial
                for index in by_point[start + i*sides + j]:
                    # MLOD stores inward normals. Keep the flat end-cap normals separate.
                    previous = np.frombuffer(data, '<f', 3, normals+index*12)
                    if i == 0 and previous @ forward > .99:
                        previous[:] = forward
                    elif i == len(rings)-1 and previous @ forward < -.99:
                        previous[:] = -forward
                    else:
                        previous[:] = -radial
        segments = np.diff(centers, axis=0)
        directions = segments / np.linalg.norm(segments, axis=1)[:, None]
        turn = np.rad2deg(np.arccos(np.clip((directions[:-1]*directions[1:]).sum(1), -1, 1)))
        assert turn.max() < 65
        assert np.min((np.diff(rings, axis=0)*directions[:, None, :]).sum(2)) > 0
        print(f"LOD {lod}: {len(rings)} sections, peak turn {turn.max():.1f} degrees")


if __name__ == "__main__":
    model = Path(__file__).resolve().parents[1] / 'addons/acme_accuvac/accuvac_rescue.p3d'
    data = bytearray(model.read_bytes())
    sweep(data)
    model.write_bytes(data)
