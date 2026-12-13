"""Procedural materials for the bake (inside Blender). Each is built from a few channels:

    color   what the surface's own color is (no light in it)
    gloss   0 dull .. 1 mirror smooth (the game's specular power)
    spec    0 .. 1 how strong the highlight is (the game's specular level)
    height  the small relief (weave, ribs, grain), baked into the normal map

The channels are baked one by one into the atlas (bl.bake). Patterns are laid out in the piece's own "m" uv, which is
in METRES: u along the piece, v across it. Colors are given as sRGB 0..255, as sampled from the photos.

kind "fabric" or "hard" goes with the mesh to the game builder (two rvmats over the same textures).
"""
import math

import bpy

REG = {}


def lin(c):
    """sRGB 0..255 -> linear rgba."""
    def f(x):
        x = x / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def _sock(node, names, outputs=True, type_=None):
    coll = node.outputs if outputs else node.inputs
    for n in names:
        for s in coll:
            if s.name == n and s.enabled and (type_ is None or s.type == type_):
                return s
    for s in coll:
        if s.enabled and (type_ is None or s.type == type_):
            return s
    raise KeyError("%s has no socket of %s" % (node.bl_idname, names))


class Graph:
    def __init__(self, name, kind="fabric"):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = nt = self.mat.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        self.out = nt.nodes.new("ShaderNodeOutputMaterial")
        self.bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        self.emit = nt.nodes.new("ShaderNodeEmission")
        self.img = nt.nodes.new("ShaderNodeTexImage")
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "m"
        self.uv = uv.outputs[0]
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(self.uv, sep.inputs[0])
        self.u, self.v = sep.outputs[0], sep.outputs[1]
        self.kind = kind

    # ---- nodes ---------------------------------------------------------------------------------------------
    def put(self, sock, x):
        if isinstance(x, bpy.types.NodeSocket):
            self.nt.links.new(x, sock)
        elif isinstance(x, (tuple, list)):
            sock.default_value = x
        else:
            sock.default_value = float(x)

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for k, x in enumerate((a, b, c)):
            if x is not None:
                self.put(n.inputs[k], x)
        return n.outputs[0]

    def lerp(self, a, b, t):
        """a + (b - a) * t for numbers."""
        d = self.math("SUBTRACT", b, a)
        return self.math("MULTIPLY_ADD", d, t, a)

    def rgb(self, c):
        n = self.nt.nodes.new("ShaderNodeRGB")
        n.outputs[0].default_value = lin(c)
        return n.outputs[0]

    def mix(self, a, b, t):
        """Colors a -> b by t (0..1)."""
        try:
            n = self.nt.nodes.new("ShaderNodeMix")
            n.data_type = "RGBA"
            n.clamp_factor = True
            self.put(_sock(n, ["Factor"], False, "VALUE"), t)
            ins = [s for s in n.inputs if s.type == "RGBA" and s.enabled]
            self.put(ins[0], a)
            self.put(ins[1], b)
            return _sock(n, ["Result"], True, "RGBA")
        except Exception:
            n = self.nt.nodes.new("ShaderNodeMixRGB")
            self.put(n.inputs[0], t)
            self.put(n.inputs[1], a)
            self.put(n.inputs[2], b)
            return n.outputs[0]

    def scale_color(self, c, k):
        """Color c times the number k."""
        n = self.nt.nodes.new("ShaderNodeVectorMath")
        n.operation = "SCALE"
        self.put(n.inputs[0], c)
        self.put(_sock(n, ["Scale"], False, "VALUE"), k)
        return n.outputs[0]

    def noise(self, per_metre, detail=2.0, rough=0.5, stretch=(1.0, 1.0)):
        """Soft noise 0..1 with features about 1/per_metre across; stretch pulls it out along u or v."""
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        vec = self.uv
        if stretch != (1.0, 1.0):
            m = self.nt.nodes.new("ShaderNodeVectorMath")
            m.operation = "MULTIPLY"
            self.nt.links.new(self.uv, m.inputs[0])
            m.inputs[1].default_value = (1.0 / stretch[0], 1.0 / stretch[1], 1.0)
            vec = m.outputs[0]
        self.nt.links.new(vec, _sock(n, ["Vector"], False))
        _sock(n, ["Scale"], False, "VALUE").default_value = per_metre
        _sock(n, ["Detail"], False, "VALUE").default_value = detail
        _sock(n, ["Roughness"], False, "VALUE").default_value = rough
        return _sock(n, ["Fac", "Factor"], True, "VALUE")

    def wave(self, coord, pitch, phase=None):
        """0..1 ridges every pitch metres along coord (u or v)."""
        x = self.math("MULTIPLY", coord, 2 * math.pi / pitch)
        if phase is not None:
            x = self.math("ADD", x, phase)
        return self.math("MULTIPLY_ADD", self.math("SINE", x), 0.5, 0.5)

    # ---- the end -------------------------------------------------------------------------------------------
    def finish(self, color, gloss, spec, height=None, relief=0.0003, bevel=0.0):
        """relief: how tall the height channel's 0..1 is, in metres; bevel: edge rounding radius in metres."""
        nt = self.nt
        if not isinstance(color, bpy.types.NodeSocket):
            color = self.rgb(color)
        g = gloss if isinstance(gloss, bpy.types.NodeSocket) else self.math("ADD", gloss, 0.0)
        s = spec if isinstance(spec, bpy.types.NodeSocket) else self.math("ADD", spec, 0.0)
        nt.links.new(color, self.bsdf.inputs["Base Color"])
        nt.links.new(self.math("SUBTRACT", 1.0, self.math("MULTIPLY", g, 0.75)), self.bsdf.inputs["Roughness"])
        try:
            nt.links.new(self.math("MULTIPLY", s, 1.0), _sock(self.bsdf, ["Specular IOR Level", "Specular"], False, "VALUE"))
        except Exception:
            pass
        normal = None
        if bevel > 0:
            bv = nt.nodes.new("ShaderNodeBevel")
            bv.samples = 8
            bv.inputs["Radius"].default_value = bevel
            normal = bv.outputs[0]
        if height is not None:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = 1.0
            bp.inputs["Distance"].default_value = relief
            nt.links.new(height, bp.inputs["Height"])
            if normal is not None:
                nt.links.new(normal, bp.inputs["Normal"])
            normal = bp.outputs[0]
        if normal is not None:
            nt.links.new(normal, self.bsdf.inputs["Normal"])
        nt.links.new(self.bsdf.outputs[0], self.out.inputs[0])
        REG[self.mat.name] = dict(kind=self.kind, color=color, gloss=g, spec=s, bsdf=self.bsdf, emit=self.emit,
                                  out=self.out, img=self.img)
        return self.mat


def bake_node(mat, image):
    r = REG[mat.name]
    r["img"].image = image
    for n in mat.node_tree.nodes:
        n.select = False
    r["img"].select = True
    mat.node_tree.nodes.active = r["img"]


def surface(mat, channel):
    """The material shows one channel as plain light (for baking it), or itself (channel None)."""
    r = REG[mat.name]
    nt = mat.node_tree
    if channel is None:
        nt.links.new(r["bsdf"].outputs[0], r["out"].inputs[0])
    else:
        nt.links.new(r[channel], r["emit"].inputs[0])
        nt.links.new(r["emit"].outputs[0], r["out"].inputs[0])


# ---- the materials of sewn nylon gear ------------------------------------------------------------------------
def cordura(name, rgb=(27, 27, 28), gloss=0.14, spec=0.22, wrinkle=0.6):
    """1000 denier Cordura: a dull, slightly mottled plain weave; soft wrinkles in its relief."""
    g = Graph(name, "fabric")
    grain = g.noise(2600.0, 1.0, 0.5)
    slub = g.noise(900.0, 2.0, 0.6, stretch=(4.0, 1.0))          # thicker yarns here and there, along the weave
    mott = g.noise(45.0, 3.0, 0.55)
    wr = g.noise(22.0, 3.0, 0.45, stretch=(1.0, 2.5))
    tone = g.math("ADD", g.math("MULTIPLY", grain, 0.30), g.math("MULTIPLY_ADD", mott, 0.22, 0.74))
    color = g.scale_color(g.rgb(rgb), tone)
    height = g.math("ADD", g.math("MULTIPLY_ADD", slub, 0.35, g.math("MULTIPLY", grain, 0.45)),
                    g.math("MULTIPLY", wr, 2.2 * wrinkle))
    return g.finish(color, g.math("MULTIPLY_ADD", mott, 0.05, gloss), spec, height, relief=0.00028)


def webbing(name, rgb=(22, 22, 23), pitch=0.0013, gloss=0.30, spec=0.34, along=True, herring=0.0):
    """Flat nylon webbing: fine ribs (along the strap if along, else across it), a tight cross weave in them, a
    slightly shinier face than Cordura. herring > 0 leans the ribs alternately (a twill/herringbone face)."""
    g = Graph(name, "fabric")
    a, b = (g.v, g.u) if along else (g.u, g.v)                  # ribs repeat along a, run along b
    phase = None
    if herring > 0:
        phase = g.math("MULTIPLY", g.math("PINGPONG", b, herring), 2 * math.pi / pitch)
    rib = g.wave(a, pitch, phase)
    weft = g.wave(b, pitch * 0.8, g.math("MULTIPLY", rib, 2.5))
    fuzz = g.noise(3000.0, 1.0, 0.5)
    mott = g.noise(60.0, 2.0, 0.5, stretch=(6.0, 1.0))
    height = g.math("ADD", g.math("MULTIPLY", rib, 0.7), g.math("MULTIPLY_ADD", weft, 0.2, g.math("MULTIPLY", fuzz, 0.1)))
    tone = g.math("ADD", g.math("MULTIPLY_ADD", rib, 0.30, 0.66), g.math("MULTIPLY_ADD", mott, 0.14, g.math("MULTIPLY", fuzz, 0.1)))
    color = g.scale_color(g.rgb(rgb), tone)
    return g.finish(color, g.math("MULTIPLY_ADD", rib, 0.10, gloss), spec, height, relief=0.00022)


def binding(name, rgb=(24, 24, 25), pitch=0.0011, gloss=0.22, spec=0.28):
    """Grosgrain binding tape: ribs across the tape."""
    return webbing(name, rgb, pitch, gloss, spec, along=False)


def mesh_fabric(name, rgb=(30, 30, 31), pitch=0.0024, gloss=0.38, spec=0.4):
    """The litter's coated mesh deck: a coarse open grid of shiny coated strands, dark in the holes."""
    g = Graph(name, "fabric")
    a, b = g.wave(g.u, pitch), g.wave(g.v, pitch)
    strand = g.math("MAXIMUM", a, b)                               # 1 on a strand, low in a hole
    hole = g.math("SMOOTHSTEP", strand, 0.50, 0.78)
    over = g.wave(g.u, pitch * 2, g.math("MULTIPLY", g.v, math.pi / pitch))     # strands going over and under
    fuzz = g.noise(1800.0, 1.0, 0.5)
    height = g.math("MULTIPLY_ADD", over, 0.25, g.math("MULTIPLY", hole, 0.75))
    tone = g.math("ADD", g.math("MULTIPLY_ADD", hole, 0.75, 0.28), g.math("MULTIPLY", fuzz, 0.12))
    color = g.scale_color(g.rgb(rgb), tone)
    return g.finish(color, g.math("MULTIPLY", hole, gloss), g.math("MULTIPLY", hole, spec), height, relief=0.0006)


def plastic(name, rgb=(17, 17, 18), gloss=0.52, spec=0.5, bevel=0.0006):
    """Molded acetal hardware: near black, a soft satin highlight, rounded edges."""
    g = Graph(name, "hard")
    tex = g.noise(700.0, 2.0, 0.6)
    scuff = g.noise(120.0, 3.0, 0.6, stretch=(8.0, 1.0))
    tone = g.math("MULTIPLY_ADD", scuff, 0.18, 0.90)
    color = g.scale_color(g.rgb(rgb), tone)
    return g.finish(color, g.math("MULTIPLY_ADD", scuff, -0.10, gloss), spec, tex, relief=0.00006, bevel=bevel)


def flat(name, rgb, gloss=0.2, spec=0.2, kind="fabric"):
    g = Graph(name, kind)
    return g.finish(rgb, gloss, spec)
