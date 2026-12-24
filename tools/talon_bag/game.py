"""From the baked carrier (bag_mesh.npz) to what the game builder needs: p3d levels in the builder's bag frame,
coarser levels for distance, and the textures as PAA.

The builder (tools/build_talon_carry_bag.py) draws in its bag frame (x down the spine, y toward the wearer's back
panel side, z to his left); frame.py maps the carrier's own frame into it. A p3d stores each face wound clockwise
seen from outside and its normals pointing INTO the surface; the map from the carrier's frame is a mirror, so the
corner order is kept and the normals are negated.
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frame as F                                    # noqa: E402

IMAGE_TO_PAA = Path(os.environ.get(
    "IMAGETOPAA", r"F:/Program Files (x86)/Steam/steamapps/common/Arma 3 Tools/ImageToPAA/ImageToPAA.exe"))
TEX = r"acme_talon\data\talon_carrier_co.paa"
MAT = r"acme_talon\data\talon_carrier.rvmat"

RVMAT = """// NAR Assault Litter Carrier: one atlas for the whole carrier (tools/talon_bag)
ambient[] = {1, 1, 1, 1};
diffuse[] = {1, 1, 1, 1};
forcedDiffuse[] = {0, 0, 0, 0};
emmisive[] = {0, 0, 0, 1};
specular[] = {0.35, 0.35, 0.35, 1};
specularPower = 60;
PixelShaderID = "Super";
VertexShaderID = "Super";
class Stage1 {
    texture = "acme_talon\\data\\talon_carrier_nohq.paa";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage2 {
    texture = "#(argb,8,8,3)color(0.5,0.5,0.5,0.5,DT)";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage3 {
    texture = "#(argb,8,8,3)color(0,0,0,0,MC)";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage4 {
    texture = "acme_talon\\data\\talon_carrier_as.paa";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage5 {
    texture = "acme_talon\\data\\talon_carrier_smdi.paa";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage6 {
    texture = "#(ai,64,64,1)fresnel(1.3,0.6)";
    uvSource = "none";
};
class Stage7 {
    texture = "a3\\data_f\\env_land_co.paa";
    useWorldEnvMap = "true";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
"""


class Carrier:
    """The baked mesh: verts (carrier frame), faces as corner runs, a uv and a normal per corner, a piece per face."""

    def __init__(self, npz):
        m = np.load(npz, allow_pickle=False)
        self.V = m["verts"]
        self.cv, self.cuv, self.cn = m["corner_vert"], m["corner_uv"], m["corner_normal"]
        self.fs, self.fc = m["face_start"], m["face_count"]
        self.piece = m["face_piece"]
        self.piece_names = [str(x) for x in m["piece_names"]]
        self.mat = m["face_mat"]
        self.mat_names = [str(x) for x in m["mat_names"]]

    def faces(self):
        return [list(range(s, s + c)) for s, c in zip(self.fs, self.fc)]


def decimate(car, cell, drop=()):
    """A coarser copy by vertex clustering inside each piece: points within one cell of a grid become one (their
    mean), faces that collapse are dropped. Corner uv and normals are kept. drop: piece-name prefixes left out."""
    piece_of_corner = np.full(len(car.cv), -1, np.int64)           # car may hold only some of the faces (only())
    off = np.arange(int(car.fc.sum())) - np.repeat(np.cumsum(car.fc) - car.fc, car.fc)
    piece_of_corner[np.repeat(car.fs, car.fc) + off] = np.repeat(car.piece, car.fc)
    key = np.c_[np.floor(car.V[car.cv] / cell).astype(np.int64), piece_of_corner]
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    n = int(inv.max()) + 1
    newV = np.zeros((n, 3))
    cnt = np.zeros(n)
    np.add.at(newV, inv, car.V[car.cv])
    np.add.at(cnt, inv, 1.0)
    newV /= cnt[:, None]
    out = []
    dropped = [i for i, nm in enumerate(car.piece_names) if any(nm.startswith(d) for d in drop)]
    for f, (s, c) in enumerate(zip(car.fs, car.fc)):
        if car.piece[f] in dropped:
            continue
        ids, seen = [], set()
        for k in range(s, s + c):
            v = inv[k]
            if v not in seen:
                seen.add(v)
                ids.append(k)
        if len(ids) < 3:
            continue
        p = newV[inv[ids]]
        if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-12 and (len(ids) == 3 or np.linalg.norm(
                np.cross(p[2] - p[0], p[3] - p[0])) < 1e-12):
            continue
        out.append(ids)
    return newV, inv, out


def level(car, B, res, props, faces=None, verts=None, corner_point=None):
    """A visual level for build_pocket_bvm.write, in the builder's bag frame (before placed())."""
    V = car.V if verts is None else verts
    cp = car.cv if corner_point is None else corner_point
    faces = car.faces() if faces is None else faces
    pts = F.bag_from_spec(V, B)
    nrm = -F.dir_bag_from_spec(car.cn)
    used_p = {}
    points, normals, out = [], [], []
    for corners in faces:
        row = []
        for k in corners:
            p = int(cp[k])
            if p not in used_p:
                used_p[p] = len(points)
                points.append(tuple(pts[p]))
            normals.append(tuple(nrm[k]))
            row.append((used_p[p], len(normals) - 1, float(car.cuv[k, 0]), float(1.0 - car.cuv[k, 1])))
        out.append((row, TEX, MAT))
    return dict(res=res, points=points, normals=normals, faces=out, weights={}, props=props, mass=None)


def paa(src_png, dst_paa):
    """PNG to PAA with Arma 3 Tools' ImageToPAA (a small command-line tool; the suffix picks the format)."""
    subprocess.run([str(IMAGE_TO_PAA), str(src_png), str(dst_paa)], check=True, stdout=subprocess.DEVNULL)


def install_textures(tex_dir, data_dir, name="talon_bag"):
    data_dir = Path(data_dir)
    for suf in ("co", "nohq", "smdi", "as"):
        paa(Path(tex_dir) / ("%s_%s.png" % (name, suf)), data_dir / ("talon_carrier_%s.paa" % suf))
    (data_dir / "talon_carrier.rvmat").write_text(RVMAT, encoding="utf-8")
