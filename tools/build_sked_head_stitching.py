"""Fit a box-X thread decal to each folded head web, using its original curved edges."""
import struct

import numpy as np
from PIL import Image, ImageDraw

from build_sked_folds import ROOT, lod
from build_sked_stitching import convert

THREAD = rb"acme_sked\data\head_stitch_ca.paa"


def thread_texture():
    # A patch measures 38 by 32 mm. Each span ends at a needle penetration.
    scale = 32
    image = Image.new("RGBA", (38 * scale, 32 * scale))
    draw = ImageDraw.Draw(image)
    corners = np.array([(1, 1), (37, 1), (37, 31), (1, 31)], dtype=float)
    for start, end in [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)]:
        a, b = corners[[start, end]] * scale
        run = b - a
        count = round(np.linalg.norm(run) / (2.7 * scale))
        for i in range(count):
            p = a + run * ((i + .055) / count)
            q = a + run * ((i + .945) / count)
            draw.line([tuple(p), tuple(q)], fill=(58, 47, 32, 250), width=18)
            draw.line([tuple(p + [1, -2]), tuple(q + [1, -2])], fill=(103, 84, 56, 248), width=9)
    convert(image.resize((512, 512), Image.Resampling.LANCZOS), "head_stitch_ca")


def panel_edges(quads):
    if len(quads) == 4:  # Distant mesh has one long bar for each side.
        def ends(quad):
            return np.array([(quad[0] + quad[3]) / 2, (quad[1] + quad[2]) / 2])
        a, b = ends(quads[0]), ends(quads[2])
    else:
        # Eight small quads run along either curved selvage in the close mesh.
        def edge(row):
            mid = row.mean(axis=1)
            return np.vstack([mid[0] + (mid[0]-mid[1])/2, mid,
                              mid[-1] + (mid[-1]-mid[-2])/2])
        a, b = edge(quads[:8]), edge(quads[15:23])
    if np.linalg.norm(a[0]-b[-1]) < np.linalg.norm(a[0]-b[0]):
        b = b[::-1]
    return a, b


def fit_level(points, normals, faces, patches):
    xyz = np.array(points)[:, :3]
    per_panel = len(patches) // 4
    assert per_panel in (4, 88)
    # Preserve face and vertex indices so hide selections and sharp edges still apply.
    nx, ny = (4, 1) if per_panel == 4 else (11, 8)
    for off in range(0, len(patches), per_panel):
        ids = patches[off:off+per_panel]
        quads = np.array([xyz[[v[0] for v in faces[i][0]]] for i in ids])
        left, right = panel_edges(quads)
        along = np.linspace(0, 1, len(left))
        if len(left) > 2:
            along[1:-1] = (np.arange(8)+.5)/8
        def point(u, v):
            line = left*(1-v) + right*v
            return np.array([np.interp(u, along, axis) for axis in line.T])
        for j, i in enumerate(ids):
            x, y = j % nx, j // nx
            uv = np.array([(x,y),(x+1,y),(x+1,y+1),(x,y+1)], dtype=float) / [nx, ny]
            ring = np.array([point(u,v) for u,v in uv])
            vs, flags, _, _ = faces[i]
            normal = np.cross(ring[1]-ring[0],ring[3]-ring[0])
            normal /= np.linalg.norm(normal)
            if normal @ normals[vs[0][1]] < 0:
                ring, uv, normal = ring[::-1], uv[::-1], -normal
            index = len(normals)
            normals.append(normal)
            for vertex, location in zip(vs, ring):
                k = vertex[0]
                points[k] = (*location, points[k][3])
            faces[i] = ([(v[0],index,*t) for v,t in zip(vs,uv)], flags, THREAD, b"")


def rebuild(path):
    data = path.read_bytes()
    out = bytearray(data[:12])
    cursor = 12
    for _ in range(struct.unpack_from("<I", data, 8)[0]):
        pts, normals, faces, tags, end = lod(data, cursor)
        patches = [i for i,(vs,_,tex,_) in enumerate(faces)
                   if tex.endswith(b"sked_co.paa") and len(vs)==4 and
                   {(round(v[2],5),round(v[3],4)) for v in vs} ==
                   {(u,v) for u in (.25625,.36875) for v in (.6375,.7375)}]
        if patches:
            fit_level(pts, normals, faces, patches)
            out.extend(data[cursor:cursor+12] + struct.pack("<3I",len(pts),len(normals),len(faces)) + data[cursor+24:cursor+28])
            for p in pts: out.extend(struct.pack("<3fI", *p))
            for n in normals: out.extend(struct.pack("<3f", *n))
            for vs,flags,tex,mat in faces:
                out.extend(struct.pack("<I",len(vs)))
                for v in vs+[(0,0,0,0)]*(4-len(vs)): out.extend(struct.pack("<IIff",*v))
                out.extend(struct.pack("<I",flags)+tex+b"\0"+mat+b"\0")
            out.extend(b"TAGG")
            for on,name,blob in tags:
                if name==b"#UVSet#" and blob[:4]==bytes(4):
                    blob = blob[:4]+b"".join(struct.pack("<2f",*v[2:]) for vs,*_ in faces for v in vs)
                out.extend(bytes([on])+name+b"\0"+struct.pack("<I",len(blob))+blob)
            out.extend(data[end-4:end])
        else:
            out.extend(data[cursor:end])
        cursor = end
    if out != data:
        path.write_bytes(out)


if __name__ == "__main__":
    thread_texture()
    for name in ("sked_open", "sked_wrapped", "sked_hoist_shell"):
        rebuild(ROOT/(name+".p3d"))

