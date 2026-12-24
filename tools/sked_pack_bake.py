"""Bake the shared SKED fabric from the production mesh, without Blender.

python sked_pack_bake.py cloth.npz && python sked_pack_fabric.py cloth.npz
Requires scipy and embreex in addition to the model build dependencies.
"""
import sys
from types import SimpleNamespace

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

from build_sked_pack import Bag
from talon_bag.bake_np import rasterize
from talon_bag.cloth_finish import trace


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-8)


def bake(rays=64):
    # The harness moves between variants. Its shadow must never be printed
    # onto the common roll. Piping, bindings, flaps and sliders cast here.
    bag = Bag(0, 0)
    bag.trunk()
    for upper in (True, False):
        bag.pocket(upper)

    p = np.asarray(bag.local, dtype='f') * .001  # width, height, depth
    faces = np.array([(i, 0, j, j+1) for i, row in enumerate(bag.f)
                      for j in range(1, len(row)-1)])
    offsets = np.cumsum([0] + list(map(len, bag.f)))
    corners = offsets[faces[:, :1]] + faces[:, 1:]
    tri = np.concatenate(bag.f).astype('i')[corners]
    uv = np.concatenate(bag.tex).astype('f')
    a, b, c = p[tri].transpose(1, 0, 2)
    normal = np.zeros_like(p)
    normals = unit(np.cross(b-a, c-a))
    for col in tri.T:
        np.add.at(normal, col, normals)
    normal = unit(normal)
    scene = EmbreeScene()
    geometry = TriangleMesh(scene, np.ascontiguousarray(p[:, [0, 2, 1]]), tri)

    # Shared narrow trim UVs can cast but cannot receive a unique shadow.
    # Both caps use one island. Take the crown for that island.
    x, y = uv[corners].mean(axis=1).T
    cloth = ((x < 935) | ((x > 950) & (x < 1650) & ((y < 1450) | (a[:, 1] > .82)))
             | ((x > 2050) & (x < 3700)) | ((x > 3730) & (x < 3890)))
    tid, b0, b1 = rasterize(SimpleNamespace(tri=corners[cloth]), uv*.5, 2048)
    tid = tid[:1024]
    valid = tid >= 0
    rows, cols = np.nonzero(valid)
    hits = tri[cloth][tid[valid]]
    w0, w1 = b0[rows, cols], b1[rows, cols]
    weights = np.column_stack((w0, w1, 1-w0-w1))
    rng = np.random.default_rng(1083)
    layers = np.zeros((*valid.shape, 3), 'f')
    print('Tracing', len(rows), 'cloth samples', flush=True)
    for i in range(0, len(rows), 65536):
        batch = slice(i, i+65536)
        def interp(values):
            return np.einsum('ij,ijk->ik', weights[batch], values[hits[batch]])
        pts = interp(p)
        n = unit(interp(normal))
        # The common cosine sampler uses Z up. Trace in that same frame.
        r, c = rows[batch], cols[batch]
        occ = trace(scene, pts[:, [0, 2, 1]], n[:, [0, 2, 1]], rays, rng)
        layers[r, c, :2] = occ[:, :2]
        layers[r, c, 2] = form(n, pts, c*2, r*2)

    # Extend the edge texels through the mip gutters before denoising.
    iy, ix = distance_transform_edt(~valid, return_distances=False, return_indices=True)
    yy, xx = np.ogrid[:1024, :2048]
    pad = (iy-yy)**2 + (ix-xx)**2 <= 36
    layers[pad] = layers[iy[pad], ix[pad]]
    fine = gaussian_filter(layers, (1.05, 1.05, 0))
    soft = gaussian_filter(layers, (3.1, 3.1, 0))
    return dict(ao=.78*fine[..., 0]+.22*soft[..., 0], sky=soft[..., 1],
                fold=.55*fine[..., 2]+.45*soft[..., 2])


def form(n, pts, x, y):
    # Subtract the underlying panel direction. Only local changes in slope
    # receive strong relief, so the roll can still turn in the game lighting.
    base = np.zeros_like(n)
    base[:, 2] = 1
    gusset = (x > 950) & (x < 1650) & (y < 1450)
    walls = np.array([[0,-1,0], [1,0,0], [0,1,0], [-1,0,0]])
    base[gusset] = walls[y[gusset]//361]
    base[(x > 950) & (x < 1650) & (y >= 1450)] = (0, 1, 0)
    wrap = (x > 2050) & (x < 3700)
    radial = pts[wrap].copy()
    radial[:, 1] = 0
    radial[:, 2] += .003
    base[wrap] = unit(radial)
    delta = n - .86*base
    return np.clip(.84*delta[:, 1] - .47*delta[:, 0] + .19*delta[:, 2], -.85, .85)


if __name__ == '__main__':
    np.savez_compressed(sys.argv[1], **bake())
