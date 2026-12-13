"""The Blender side of the Talon bag pipeline (runs inside Blender through run_blender.py).

    reset()                       an empty scene set up for Cycles
    ob = build_object(geos)       one mesh from the pieces (tbl.geo.Geo), materials by name (tbl.mats)
    pack(ob)                      the uv islands into the atlas
    bake(ob, out_dir, size)       albedo, gloss, spec, normal, ambient occlusion as PNG; the mesh and the stitch
                                  lines (in atlas pixels) as npz, for tools/talon_bag/paint.py and the game builder
    studio(), render(view, path)  product-shot renders to hold beside the reference photos

Axes (the spec's frame, metres): x = A across (+ the wearer's left), y = D depth (+ away from the wearer),
z = H up from the carrier's bottom.
"""
import math
import os
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

from . import mats as M

KINDS = {"run": 0, "tack": 1}


def log(*a):
    print("[tbl]", *a, flush=True)


def reset(samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M.REG.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    dev = os.environ.get("TB_DEVICE", "GPU")
    if dev == "GPU":
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "OPTIX"
            prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type == "OPTIX"
            sc.cycles.device = "GPU"
        except Exception as e:                       # no GPU: the CPU does it, slower
            log("GPU not used:", e)
            sc.cycles.device = "CPU"
    else:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.unit_settings.system = "METRIC"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("world")
    return sc


def build_object(geos, name="bag"):
    """One mesh object from the pieces. Returns it; ob["hosts"] is not kept on the object: the face ranges of each
    piece are returned as {piece name: (first face, face count)} in ob.tb_hosts (a python attribute store below)."""
    verts, faces, uvs, mat_names, hosts = [], [], [], [], {}
    for g in geos:
        if not g.faces:
            continue
        if g.name in hosts:
            raise ValueError("two pieces are named %s" % g.name)
        b = len(verts)
        hosts[g.name] = (len(faces), len(g.faces))
        verts += g.verts
        faces += [tuple(i + b for i in f) for f in g.faces]
        uvs += g.uvs
        mat_names += g.mats
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if len(me.polygons) != len(faces):
        raise RuntimeError("mesh lost faces: %d of %d" % (len(me.polygons), len(faces)))
    flat = np.array([c for f in uvs for c in f], np.float32).ravel()
    for layer in ("m", "atlas"):
        uv = me.uv_layers.new(name=layer)
        uv.data.foreach_set("uv", flat)
    me.uv_layers.active = me.uv_layers["atlas"]
    me.uv_layers["atlas"].active_render = True
    names = sorted(set(mat_names))
    for n in names:
        if n not in bpy.data.materials:
            raise KeyError("no material named %s (make it with tbl.mats first)" % n)
        me.materials.append(bpy.data.materials[n])
    idx = {n: k for k, n in enumerate(names)}
    me.polygons.foreach_set("material_index", [idx[n] for n in mat_names])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    HOSTS[ob.name] = hosts
    STITCHES[ob.name] = [s for g in geos for s in g.stitches]
    log("object %s: %d points, %d faces, %d pieces, %d stitch lines" % (name, len(verts), len(faces), len(hosts),
                                                                      len(STITCHES[ob.name])))
    return ob


HOSTS, STITCHES = {}, {}


def only(ob):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def pack(ob, margin=0.003):
    """The islands (true size, metres) into the unit square, turned by quarter turns only. Returns pixels-per-metre
    as a fraction of the atlas side: atlas side in px * the returned value = px per metre."""
    me = ob.data
    before = np.zeros(len(me.loops) * 2, np.float32)
    me.uv_layers["m"].data.foreach_get("uv", before)
    only(ob)
    me.uv_layers.active = me.uv_layers["atlas"]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    try:
        bpy.ops.uv.select_all(action="SELECT")
    except Exception as e:
        log("uv.select_all:", e)
    done = False
    for kw in (dict(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=margin,
                    shape_method="AABB"),
               dict(rotate=True, margin=margin), dict(margin=margin)):
        try:
            bpy.ops.uv.pack_islands(**kw)
            done = True
            break
        except Exception as e:
            log("pack_islands", sorted(kw), "refused:", e)
    bpy.ops.object.mode_set(mode="OBJECT")
    if not done:
        raise RuntimeError("uv packing failed")
    after = np.zeros(len(me.loops) * 2, np.float32)
    me.uv_layers["atlas"].data.foreach_get("uv", after)
    a, b = before.reshape(-1, 2), after.reshape(-1, 2)
    # scale: packed edge length over true edge length, from every face's first edge
    ls = np.array([p.loop_start for p in me.polygons])
    d0 = np.linalg.norm(a[ls + 1] - a[ls], axis=1)
    d1 = np.linalg.norm(b[ls + 1] - b[ls], axis=1)
    ok = d0 > 1e-6
    k = float(np.median(d1[ok] / d0[ok]))
    log("packed: uv range %s .. %s, %.4f of the atlas per metre (%.2f px per mm at 4096)" % (
        b.min(0).round(3), b.max(0).round(3), k, k * 4096 / 1000))
    return k


def stitch_table(ob, size):
    """Every stitch line as points in atlas pixels (x right, y down from the top), with the true length along it."""
    me = ob.data
    co = [v.co.copy() for v in me.vertices]
    uv = np.zeros(len(me.loops) * 2, np.float32)
    me.uv_layers["atlas"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    polys = [tuple(p.vertices) for p in me.polygons]
    trees = {}
    rows, start, count, kind, width, spi, thread, host_names = [], [], [], [], [], [], [], []
    threads = []
    for s in STITCHES[ob.name]:
        h = s["host"]
        if h not in trees:
            f0, n = HOSTS[ob.name][h]
            trees[h] = (BVHTree.FromPolygons(co, polys[f0:f0 + n]), f0)
        tree, f0 = trees[h]
        pts = np.asarray(s["pts"], float)
        seg = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        out = []
        for p, d in zip(pts, seg):
            loc, nrm, fi, dist = tree.find_nearest(Vector(p))
            if fi is None:
                continue
            poly = me.polygons[f0 + fi]
            w = poly_3d_calc([co[i] for i in poly.vertices], loc)
            q = sum((uv[poly.loop_start + k] * w[k] for k in range(len(w))), np.zeros(2))
            out.append((q[0] * size, (1.0 - q[1]) * size, d, f0 + fi))
        if len(out) < 2:
            continue
        start.append(len(rows))
        count.append(len(out))
        rows += out
        kind.append(KINDS[s["kind"]])
        width.append(float(s.get("width", 0.0)))
        spi.append(float(s.get("spi", 0.0)))
        t = s.get("thread", "")
        if t not in threads:
            threads.append(t)
        thread.append(threads.index(t))
    return dict(st_pts=np.array(rows, np.float64).reshape(-1, 4), st_start=np.array(start, np.int64),
                st_count=np.array(count, np.int64), st_kind=np.array(kind, np.int64), st_width=np.array(width),
                st_spi=np.array(spi), st_thread=np.array(thread, np.int64), st_threads=np.array(threads))


def mesh_table(ob):
    me = ob.data
    n = len(me.loops)
    co = np.zeros(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get("co", co)
    lv = np.zeros(n, np.int64)
    me.loops.foreach_get("vertex_index", lv)
    nr = np.zeros(n * 3, np.float64)
    me.corner_normals.foreach_get("vector", nr)
    uv = np.zeros(n * 2, np.float64)
    me.uv_layers["atlas"].data.foreach_get("uv", uv)
    ls = np.zeros(len(me.polygons), np.int64)
    lt = np.zeros(len(me.polygons), np.int64)
    mi = np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get("loop_start", ls)
    me.polygons.foreach_get("loop_total", lt)
    me.polygons.foreach_get("material_index", mi)
    return dict(points=co.reshape(-1, 3), corner_point=lv, corner_normal=nr.reshape(-1, 3),
                corner_uv=uv.reshape(-1, 2), face_start=ls, face_count=lt, face_mat=mi,
                mat_names=np.array([m.name for m in me.materials]),
                mat_kinds=np.array([M.REG[m.name]["kind"] for m in me.materials]))


def _save(img, path):
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()


def bake(ob, out_dir, size=4096, ao_samples=96, aa=16, ao_distance=0.12, px_per_m=None):
    """Bake the piece's materials into the atlas and write everything the painter and the game builder need."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    t0 = time.time()
    only(ob)
    targets = {}
    for name, space in (("albedo", "sRGB"), ("data", "Non-Color")):
        img = bpy.data.images.new("tb_" + name, size, size, alpha=False)
        img.colorspace_settings.name = space
        targets[name] = img
    for m in ob.data.materials:
        M.bake_node(m, targets["data"])
    bk = sc.render.bake
    bk.use_selected_to_active = False
    bk.use_clear = True
    bk.margin = max(4, size // 256)
    try:
        bk.margin_type = "EXTEND"
    except Exception:
        pass

    def run(kind, samples, image, channel=None):
        t = time.time()
        for m in ob.data.materials:
            M.bake_node(m, image)
            M.surface(m, channel)
        sc.cycles.samples = samples
        bpy.ops.object.bake(type=kind)
        log("baked %s%s in %.1f s" % (kind, " " + channel if channel else "", time.time() - t))

    run("EMIT", aa, targets["albedo"], "color")
    _save(targets["albedo"], os.path.join(out_dir, "bake_albedo.png"))
    for ch in ("gloss", "spec"):
        run("EMIT", aa, targets["data"], ch)
        _save(targets["data"], os.path.join(out_dir, "bake_%s.png" % ch))
    bk.normal_space = "TANGENT"
    bk.normal_r, bk.normal_g, bk.normal_b = "POS_X", "POS_Y", "POS_Z"       # OpenGL; the painter flips for the game
    run("NORMAL", max(aa, 32), targets["data"])
    _save(targets["data"], os.path.join(out_dir, "bake_normal.png"))
    try:
        sc.world.light_settings.distance = ao_distance
    except Exception as e:
        log("ao distance:", e)
    run("AO", ao_samples, targets["data"])
    _save(targets["data"], os.path.join(out_dir, "bake_ao.png"))
    for m in ob.data.materials:
        M.surface(m, None)
    table = mesh_table(ob)
    table.update(stitch_table(ob, size))
    table["size"] = np.array(size)
    if px_per_m is not None:
        table["px_per_m"] = np.array(px_per_m * size)
    np.savez_compressed(os.path.join(out_dir, "bag_mesh.npz"), **table)
    log("bake done in %.1f s: %s" % (time.time() - t0, out_dir))


# ---- product-shot renders ------------------------------------------------------------------------------------
VIEWS = {
    # name: (azimuth deg of the camera round the carrier, 0 = looking at the back panel from the wearer's side,
    #        elevation deg, distance m, target (A, D, H), lens mm)
    "rear": (0.0, 8.0, 2.4, (0.0, 0.08, 0.25), 85),
    "rear34": (-28.0, 14.0, 2.4, (0.0, 0.08, 0.24), 85),         # as NAR's rear studio shot (belt out front)
    "front34r": (152.0, 12.0, 2.4, (0.0, 0.08, 0.27), 85),       # as NAR's front shot with the buckles
    "front34l": (212.0, 14.0, 2.4, (0.0, 0.08, 0.27), 85),
    "front": (180.0, 8.0, 2.4, (0.0, 0.08, 0.27), 85),
    "side": (90.0, 8.0, 2.4, (0.0, 0.08, 0.27), 85),
    "top": (160.0, 62.0, 1.8, (0.0, 0.08, 0.42), 85),
}


def studio(strength=1.0):
    """A white sweep and three soft lights, as a product photo."""
    sc = bpy.context.scene
    w = sc.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs[0].default_value = (1, 1, 1, 1)
        bg.inputs[1].default_value = 0.55 * strength
    for name, loc, size, power in (("key", (1.6, -2.2, 2.4), 2.0, 420), ("fill", (-2.4, -1.0, 1.2), 2.5, 160),
                                   ("rim", (0.5, 2.6, 2.0), 2.0, 300)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.size = size
        ld.energy = power * strength
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.25)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)
    # the floor: a white shadow catcher-like plane under the carrier
    me = bpy.data.meshes.new("floor")
    s = 6.0
    me.from_pydata([(-s, -s, -0.002), (s, -s, -0.002), (s, s, -0.002), (-s, s, -0.002)], [], [(0, 1, 2, 3)])
    fo = bpy.data.objects.new("floor", me)
    mat = bpy.data.materials.new("floor")
    mat.use_nodes = True
    b = mat.node_tree.nodes.get("Principled BSDF")
    if b is not None:
        b.inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1)
        b.inputs["Roughness"].default_value = 0.9
    me.materials.append(mat)
    sc.collection.objects.link(fo)
    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    return fo


def camera(view, key_follows=True):
    sc = bpy.context.scene
    az, el, dist, target, lens = VIEWS[view] if isinstance(view, str) else view
    cam = sc.camera
    if cam is None:
        cd = bpy.data.cameras.new("cam")
        cam = bpy.data.objects.new("cam", cd)
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.data.lens = lens
    cam.data.clip_start, cam.data.clip_end = 0.05, 50.0
    a, e = math.radians(az), math.radians(el)
    t = Vector(target)
    # azimuth 0: the camera on the wearer's side (-y), looking toward +y at the back panel
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = t + d * dist
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    if key_follows:                                      # the lights turn with the camera: every view lit alike
        for name, off, up in (("key", 55.0, 2.4), ("fill", -70.0, 1.2), ("rim", 170.0, 2.0)):
            lo = sc.objects.get(name)
            if lo is None:
                continue
            b = a + math.radians(off)
            lo.location = t + Vector((math.sin(b) * 2.6, -math.cos(b) * 2.6, up - t.z))
            lo.rotation_euler = (t - lo.location).to_track_quat("-Z", "Y").to_euler()
    return cam


def render(view, path, res=(1100, 1400), samples=48, zoom=None):
    """zoom: (A, D, H, distance) looks closer at a point, from the view's direction."""
    sc = bpy.context.scene
    v = VIEWS[view] if isinstance(view, str) else view
    if zoom is not None:
        v = (v[0], v[1], zoom[3], tuple(zoom[:3]), v[4])
    camera(v)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log("rendered %s in %.1f s" % (path, time.time() - t))


# ---- the folded Talon (the game's own model) and the finished game mesh, for renders and shading ---------------
def image_material(name, png, colorspace="sRGB"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes.get("Principled BSDF")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(png))
    t.image.colorspace_settings.name = colorspace
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    return mat


def _mesh(name, points, corner_point, face_start, face_count, corner_uv=None, uv_name="atlas"):
    faces = [tuple(int(i) for i in corner_point[s:s + c]) for s, c in zip(face_start, face_count)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in points], [], faces)
    if len(me.polygons) != len(faces):
        raise RuntimeError("%s lost faces: %d of %d" % (name, len(me.polygons), len(faces)))
    if corner_uv is not None:
        uv = me.uv_layers.new(name=uv_name)
        uv.data.foreach_set("uv", np.asarray(corner_uv, np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def load_talon(inputs, tex_dir, sharp_deg=40.0):
    """The folded Talon standing in the carrier (spec frame), with its own textures."""
    d = np.load(inputs)
    ob = _mesh("talon", d["talon_points"], d["talon_corner_point"], d["talon_face_start"], d["talon_face_count"],
               d["talon_corner_uv"], "uv")
    me = ob.data
    for t in d["talon_tex"]:
        stem = str(t).replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
        me.materials.append(image_material("talon_" + stem, os.path.join(tex_dir, stem + ".png")))
    me.polygons.foreach_set("material_index", [int(i) for i in d["talon_face_tex"]])
    try:
        me.set_sharp_from_angle(angle=math.radians(sharp_deg))
    except Exception as e:
        log("set_sharp_from_angle:", e)
    me.update()
    return ob


def load_game_mesh(npz, tex_dir, name="talon_bag", flip_green=True, ao_in_view=0.6):
    """The finished mesh with the painted textures, shaded as the game would (for the review renders)."""
    d = np.load(npz)
    ob = _mesh("bag_game", d["points"], d["corner_point"], d["face_start"], d["face_count"], d["corner_uv"])
    me = ob.data
    try:
        me.normals_split_custom_set([tuple(n) for n in d["corner_normal"]])
    except Exception as e:
        log("custom normals:", e)
    mat = bpy.data.materials.new("bag_game")
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes.get("Principled BSDF")

    def tex(suffix, space):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(tex_dir, "%s_%s.png" % (name, suffix)))
        t.image.colorspace_settings.name = space
        return t

    co, nq, sm, ash = tex("co", "sRGB"), tex("nohq", "Non-Color"), tex("smdi", "Non-Color"), tex("as", "Non-Color")
    g = M.Graph.__new__(M.Graph)
    g.nt = nt
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(sm.outputs[0], sep.inputs[0])
    nt.links.new(g.math("SUBTRACT", 1.0, g.math("MULTIPLY", sep.outputs[2], 0.75)), b.inputs["Roughness"])
    sa = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ash.outputs[0], sa.inputs[0])
    amb = g.math("MULTIPLY_ADD", sa.outputs[1], ao_in_view, 1.0 - ao_in_view)
    nt.links.new(g.scale_color(co.outputs[0], amb), b.inputs["Base Color"])
    nsrc = nq.outputs[0]
    if flip_green:
        sn = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(nq.outputs[0], sn.inputs[0])
        cn = nt.nodes.new("ShaderNodeCombineColor")
        nt.links.new(sn.outputs[0], cn.inputs[0])
        nt.links.new(g.math("SUBTRACT", 1.0, sn.outputs[1]), cn.inputs[1])
        nt.links.new(sn.outputs[2], cn.inputs[2])
        nsrc = cn.outputs[0]
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "atlas"
    nt.links.new(nsrc, nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    me.materials.append(mat)
    return ob
