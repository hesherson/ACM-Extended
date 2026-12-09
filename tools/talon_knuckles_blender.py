"""Blender side of tools/build_talon_knuckles.py: draws the Talon II knuckle halves and the skid-hinge lug.

Run by build_talon_knuckles.py (blender --background --factory-startup --python this -- out.json). It writes
one JSON with every piece at every level of detail; it knows nothing of the P3D files.

Axes of every piece (metres), the joint's own:
  X = q   across the litter, toward the hinge pin (the pin is at q = e)
  Y = t   along the pole, from segment A (t < 0) to segment B (t > 0); the joint face is t = 0
  Z = y   up, from the middle of the pole (the pole is round, radius 0.019, about the Y axis)
A lug's axes: X = outward from its pin (the pin at X = 0), Y = along the pole, Z = up from the litter's model
origin (the pole's middle is at Z = 0.123).

What the real one is (_review/talon-bag-refs 5245-5248): a slim, smooth cast knuckle that tapers from the pole into a
flat, rounded head whose broad face is the top (the face the litter's top looks at, open). The domed pivot rivet is
in a round lobe at the head's outer end, on that face, and the pin (the fold's axis, the joint's Z) runs through it
at right angles to the face. The two halves meet on a thin seam across the face; the round lock hole sits on the seam
(half in each half) a short way in from the rivet's lobe, and a narrow detent slot runs from the hole along the
seam to the lobe. Segment A's half carries the rivet lobe, solid; segment B's half stops on a curved seam round it. Each half sits on a short sleeve with a small dome pin on its top. The skid (spreader) bar hangs on a pin
through a rounded lug under the pole: a squared plate on the pole, a web down from it and two rounded cheeks round
the pin, with rivets.

The halves are drawn so they can turn 180 degrees about the pin without meeting (the litter folds that far at
each knuckle): outside a disc round the pin everything of A stays at t < 0 and q < e, everything of B at t > 0
and q < e; the disc is A's alone, one solid lobe through the plate's whole height (v4, mavis 2026-12-06: the
cheek/tongue layers of v3 showed in game as a stacked hinge barrel under the rivet), and B stops GAP short of it.
"""
import json
import math
import sys

import bmesh
import bpy

R_POLE = 0.019
H = 0.0165              # half the height of the head (v3: slimmer than the pole, as the cast part in 5245/5246)
DISC = 0.0105           # the round lobe about the pin (the rivet's end of the head)
GAP = 0.0015            # clearance round a part that turns past another
SEAM = 0.0008           # each half stops this far from the joint face (t = 0): the thin seam on the broad face
Q0 = -0.0150            # the head's side away from the pin: inside the pole's round
Q_NECK = 0.020          # the head is full width up to e - Q_NECK, then narrows to the lobe at the pin
T_SLEEVE = (0.0575, 0.046)   # the sleeve, from the pole's end to the cast part (|t|)
T_HEAD = 0.026          # where the head is full size (|t|)
R_SLEEVE = 0.0205
HOLE_R = 0.0058         # the lock hole through the broad face, centred on the seam (half in each half)
HOLE_GAP = 0.0035       # from the hole's edge to the rivet lobe's edge, along the seam
SLOT_W = 0.0024         # the detent slot from the hole along the seam to the lobe
SLOT_D = 0.0065         # how deep the slot is cut into the top face

LEVELS = {  # segments round a circle, bevel segments, bevel width, hole and slot, rivets and pins
    0: dict(n=20, bev=3, bw=0.0045, hole=True, domes=True),
    1: dict(n=14, bev=2, bw=0.0036, hole=True, domes=True),
    2: dict(n=8, bev=0, bw=0.0, hole=False, domes=False),
    3: dict(n=6, bev=0, bw=0.0, hole=False, domes=False),
}


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def obj_from_bm(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def prism(outline, z0, z1, name):
    """A straight prism over a closed outline [(x, y)] (counter-clockwise) from z0 to z1."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in outline]
    hi = [bm.verts.new((x, y, z1)) for x, y in outline]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.normal_update()
    return obj_from_bm(bm, name)


def prism_xz(outline, y0, y1, name):
    """A straight prism over a closed outline [(x, z)] in the X-Z plane, from Y = y0 to y1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in outline]
    b = [bm.verts.new((x, y1, z)) for x, z in outline]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name)


def rounded_bottom(x0, x1, z0, z1, r, n):
    """A rectangle in X-Z whose two lower corners are round."""
    pts = []
    for cx, a0 in ((x0 + r, 180), (x1 - r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), z0 + r + r * math.sin(a)))
    return pts + [(x1, z1), (x0, z1)]


def disc(cx, cy, r, n):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def cylinder_y(r, t0, t1, n, name, cx=0.0, cz=0.0):
    """A cylinder about an axis parallel to Y (the pole's direction)."""
    bm = bmesh.new()
    a = [bm.verts.new((cx + r * math.cos(2 * math.pi * k / n), t0, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    b = [bm.verts.new((cx + r * math.cos(2 * math.pi * k / n), t1, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((a[j], a[k], b[k], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name)


def hull(points, name):
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name)


def boolean(target, other, op):
    m = target.modifiers.new("b", "BOOLEAN")
    m.operation = op
    m.solver = "EXACT"
    m.object = other
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(other, do_unlink=True)
    return target


def bevel(ob, width, segs, angle=40):
    if segs <= 0 or width <= 0:
        return ob
    m = ob.modifiers.new("v", "BEVEL")
    m.width = width
    m.segments = segs
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)
    m.harden_normals = False
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def dome(cx, cy, cz, r, h, up, n, name):
    """A low dome (rivet head) standing on the plane z = cz, rising h along +z (or -z when up < 0)."""
    bm = bmesh.new()
    rings = max(2, n // 8)
    rows = []
    for i in range(rings + 1):
        a = (math.pi / 2) * i / rings
        rr, zz = r * math.cos(a), h * math.sin(a)
        if i == rings:
            rows.append([bm.verts.new((cx, cy, cz + up * zz))])
        else:
            rows.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * k / n), cy + rr * math.sin(2 * math.pi * k / n),
                                       cz + up * zz)) for k in range(n)])
    bm.faces.new(rows[0])
    for i in range(rings):
        a, b = rows[i], rows[i + 1]
        for k in range(n):
            j = (k + 1) % n
            if len(b) == 1:
                bm.faces.new((a[k], a[j], b[0]))
            else:
                bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name)


def dump(ob, mat):
    """Its points and faces; faces of more than four corners are cut into triangles (a P3D face has 3 or 4)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(ob.data)
    bm.free()
    me = ob.data
    verts = [tuple(round(c, 6) for c in v.co) for v in me.vertices]
    faces = [list(p.vertices) for p in me.polygons]
    return dict(verts=verts, faces=faces, mat=mat)


def rounded_rect(x0, x1, y0, y1, r, n):
    """A rectangle with round corners of radius r, counter-clockwise."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def hull2d(pts):
    """The convex hull of 2D points, counter-clockwise (monotone chain)."""
    pts = sorted(set((round(x, 7), round(y, 7)) for x, y in pts))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def half(e, side, lv):
    """One knuckle half: side -1 is segment A (t < 0), +1 segment B (t > 0).

    v3 (mavis, 2026-12-06, against 5245/5246): the head is one flat, rounded plate whose broad face is the top. It
    runs from the pole out to a round lobe at the pin, with the domed pivot rivet in the lobe: no barrel beside it.
    The two halves meet on a thin seam across that face; the round lock hole sits on the seam, half in each half,
    a short way in from the lobe, and a narrow detent slot runs from the hole along the seam out to the lobe.
    Outside the lobe A keeps to t < 0 and B to t > 0, both to q <= e; the lobe is A's, solid, and B ends on a
    curved seam GAP from it, so B can turn 180 degrees about the pin through q > e without meeting A."""
    n, cn = lv["n"], max(2, lv["n"] // 8)
    s = side
    # the plate's outline seen on the broad face: full width by the pole, narrowing to the lobe at the pin
    body = rounded_rect(Q0, e - Q_NECK, -T_HEAD, T_HEAD, 0.009, cn)
    env = hull2d(body + [(e, DISC), (e, -DISC)])
    head = prism(env, -H, H, "head")
    t0, t1 = sorted((s * SEAM, s * 0.2))
    boolean(head, prism(rect(-0.2, e, t0, t1), -H - 0.01, H + 0.01, "side"), "INTERSECT")
    if s < 0:   # A: the round lobe about the pin, one solid plate through the whole height
        boolean(head, prism(disc(e, 0.0, DISC, n), -H, H, "lobe"), "UNION")
    else:       # B: stops on a thin curved seam round A's lobe (no tongue: a layered lobe reads as a hinge barrel)
        boolean(head, prism(disc(e, 0.0, DISC + GAP, n), -H - 0.01, H + 0.01, "cut_lobe"), "DIFFERENCE")
    # the cast taper from the sleeve to the head, and the sleeve
    ring = [(R_SLEEVE * math.cos(2 * math.pi * k / n), s * T_SLEEVE[1], R_SLEEVE * math.sin(2 * math.pi * k / n)) for k in range(n)]
    sect = [(x, s * (T_HEAD - 0.003), y) for x, y in rounded_rect(Q0, min(e - Q_NECK, 0.016), -H, H, 0.010, cn)]
    taper = hull(ring + sect, "taper")
    boolean(head, taper, "UNION")
    boolean(head, cylinder_y(R_SLEEVE, s * T_SLEEVE[0], s * (T_SLEEVE[1] - 0.001), n, "sleeve"), "UNION")
    bevel(head, lv["bw"], lv["bev"])
    if lv["hole"]:   # cut after the bevel: the cast hole and slot have crisp edges in the photos
        # v5 (mavis 2026-12-06, "the little hole is not in the correct place"; 5245/5246): the hole is centred on
        # the seam, cut half into each half, a short way in from the rivet's lobe toward the pole; the detent slot
        # runs along the seam from the hole to the lobe
        qh = e - DISC - GAP - HOLE_R - HOLE_GAP
        boolean(head, prism(disc(qh, 0.0, HOLE_R, n), -H - 0.01, H + 0.01, "hole"), "DIFFERENCE")
        boolean(head, prism(rect(qh, e - DISC + 0.0005, -SLOT_W / 2, SLOT_W / 2), H - SLOT_D, H + 0.01, "slot"),
                "DIFFERENCE")
    out = [dump(head, "olive")]
    bpy.data.objects.remove(head, do_unlink=True)
    if lv["domes"]:
        # the small dome pin on the sleeve's top, and (A) the pivot rivet in the lobe, top and bottom
        pins = [dome(-0.010, s * 0.0515, R_SLEEVE - 0.0006, 0.0032, 0.0026, 1, max(8, n // 2), "pin")]
        if s < 0:
            pins += [dome(e, 0.0, H - 0.0004, 0.0044, 0.0021, 1, max(12, n // 2), "rivet_top"),
                     dome(e, 0.0, -H + 0.0004, 0.0044, 0.0021, -1, max(12, n // 2), "rivet_bot")]
        for ob, mat in zip(pins, ["olive"] + ["steel"] * 2):
            out.append(dump(ob, mat))
            bpy.data.objects.remove(ob, do_unlink=True)
    return out


# the skid hinge: the pin at (X 0, Y 0); X out from the pin, Y along the pole, Z the model's height
LUG_WEB = (0.0153, 0.0213)     # the web's two faces, out from the pin
LUG_Z = (0.0315, 0.0378, 0.0512, 0.0575)   # bottom cheek, top cheek
LUG_HALF = 0.0140              # half its length along the pole
LUG_DISC = 0.0135


def lug(lv):
    n, cn = lv["n"], max(2, lv["n"] // 8)
    w0, w1 = LUG_WEB
    # squared plate on the pole's underside, and the web down to the cheeks
    plate = prism(rect(-0.0120, w1, -LUG_HALF - 0.002, LUG_HALF + 0.002), 0.097, 0.109, "plate")
    web = prism_xz(rounded_bottom(w0, w1, LUG_Z[0], 0.0975, 0.0028, cn), -LUG_HALF, LUG_HALF, "web")
    boolean(plate, web, "UNION")
    for z0, z1 in ((LUG_Z[0], LUG_Z[1]), (LUG_Z[2], LUG_Z[3])):
        cheek = prism(rect(0.0, w1 - 0.001, -LUG_HALF, LUG_HALF), z0, z1, "cheek")
        boolean(cheek, prism(disc(0.0, 0.0, LUG_DISC, n), z0, z1, "round"), "UNION")
        boolean(plate, cheek, "UNION")
    bevel(plate, lv["bw"] * 0.7, lv["bev"])
    out = [dump(plate, "olive")]
    bpy.data.objects.remove(plate, do_unlink=True)
    if lv["domes"]:
        obs = [dome(0.0, 0.0, LUG_Z[3], 0.0046, 0.0022, 1, max(10, n // 2), "pin_top"),
               dome(0.0, 0.0, LUG_Z[0], 0.0046, 0.0022, -1, max(10, n // 2), "pin_bot")]
        # the rivet on the plate's outer face (it faces out, +X)
        bm_ob = dome(0.0, 0.0, 0.0, 0.0035, 0.0018, 1, max(10, n // 2), "rivet")
        bm_ob.rotation_euler = (0.0, math.radians(90), 0.0)
        bm_ob.location = (w1, 0.0, 0.103)
        bpy.context.view_layer.objects.active = bm_ob
        bm_ob.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        obs.append(bm_ob)
        for ob in obs:
            out.append(dump(ob, "steel"))
            bpy.data.objects.remove(ob, do_unlink=True)
    return out


def main():
    out_path = sys.argv[sys.argv.index("--") + 1]
    es = json.loads(sys.argv[sys.argv.index("--") + 2])
    result = {}
    for li, lv in LEVELS.items():
        clear()
        result[str(li)] = {
            "lug": lug(lv),
            **{f"{name}_{side}": half(e, -1 if side == "A" else 1, lv) for name, e in es.items() for side in ("A", "B")},
        }
    with open(out_path, "w") as f:
        json.dump(result, f)


main()
