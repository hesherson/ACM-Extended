#!/usr/bin/env python3
"""The Talon II carry bag, worn in the launcher slot: addons/acme_talon/talon_carry_bag*.p3d

What it is (reference photos in _review/talon-bag-refs): an upright black tube bag the folded Talon II stands in,
handles up. The lower front and sides carry MOLLE rows, the upper part is mesh, the top edge is bound with
webbing, two cinch straps with side-release buckles go round the upper part, and the Talon's four black-capped
pole ends and their green knuckles stand out of the top. It has ONE padded shoulder strap (worn over the left
shoulder and back under the left arm, like a pack on one shoulder) with a ladder-lock buckle at the top of the
back panel, and two short hip-belt wings that hang free at the bottom.

  talon_carry_bag.p3d        worn in the launcher slot with no backpack: on the left half of his back
  talon_carry_bag_pack.p3d   the same with a backpack: right beside the pack's left side (v5, 2026-12-06; the
                             weapon class ACME_TalonCarryBag_Pack, swapped in by fn_talonBag.sqf "fit")
  data/talon_carry_bag_x_ca.paa  the inventory picture (drawn from the model)

The parts of the Talon that show are the Talon's own model (talon_folded.p3d: knuckles, skid hinges, pole ends,
textures), turned handles-up and cut off below the bag's rim. The buckles are the Talon's own side-release
buckle (talon_open.p3d, selection buckle, the chest strap's), as on the litter's straps. Textures are the
Talon's: talon_web (webbing, Cordura), talon_mesh (mesh), talon_hw (hardware).

Axes. A launcher's model is placed on the man by the launcher proxy, which turns with his upper body. Measured
in game (selectionPosition / selectionVectorDirAndUp of "proxy:\\a3\\characters_f\\proxies\\launcher.001",
_review/talon-bag-rig), the model's x runs down his spine and its origin is at his left shoulder, but its y and z
are turned about 55 degrees about his spine against his torso (the line of his shoulders runs at 55 degrees to z).
This builder draws in the torso's own axes:
  x  down along his spine        y  forward, out of his chest        z  to his left
(his back surface at y = -0.19, the top of his shoulders at x = -0.15, the left edge of his torso at z = -0.07,
his spine at z = -0.25) and turns every level into the proxy's axes as it writes it (turned(), TURN). In the file
the builder's y is the proxy's up and its z the proxy's dir (selectionVectorDirAndUp). The body scan and the strap
fit below are in the torso's axes too.

Where it sits (v3, mavis 2026-12-06: "where a launcher would sit, off to the side of the bag so it looks like we
have our normal bag on our back, then another 1 armed bag that rests next to the bag"). A vanilla NLAW on a man
with a Kitbag (_review/talon-bag-rig/calib2-*/ref_*.png) stands upright at his left shoulder blade, just outside
the Kitbag's left side. The bag is drawn as before (POSE_* below give its place) and then turned about the
vertical by POSE_TH so its back panel faces in toward his spine and the Kitbag's flank, and moved out to the left
(its inner edge 1.5 cm outside the Kitbag's left side, z -0.04).

v4 (mavis 2026-12-06, against the v3 shots: the bag stood far out to the left like a separate box, where the NLAW
lies tucked against the back). The NLAW's axis, triangulated from the v3 back and side shots with cameras fitted
to the v3 bag's own outline (_review/talon-bag-shots/v4), runs at about z -0.035, y -0.21 to -0.27, its top 5
degrees back: it overlaps the Kitbag's left edge by some 6 cm (a vanilla launcher clips into the pack). The bag
may not, so it comes in as far as it can beside and a little behind the Kitbag's rear corner: section 0.20 x 0.25
with 7 cm corners and soft bowed sides (it was a 0.245 x 0.32 box), its back panel square to his spine (POSE_TH
90), its middle at z 0.035, y -0.43 (its outer side 14 cm further in than v3's, its front 12 cm further back),
leaned like the NLAW: top 5 degrees back and 3 degrees out over his left shoulder. The Talon in it is squeezed to
0.82 of its footprint so its poles stay inside the narrower walls. Standing, crouched, raised and walking it clears
the body scan, and the left arm's swing at a walk no longer reaches it (a run or sprint still does, by up to 3 and
9 cm, as with a launcher). The Kitbag itself is not scanned: its left side (z about -0.05) and back (y about
-0.38) are read off the v3 shots, to 2 to 3 cm.

The shoulder strap's middle line (PATH) is fitted (v3) to the scan of B_Soldier_F's fire geometry standing with the
rifle raised (the default stance), from _review/talon-bag-rig/calib2-*: over the left shoulder, down the chest and
under the left arm. Where it lies on him it is shrink-wrapped to a set distance from the fire geometry and
smoothed: 2.4 cm over the shoulder (the plate carrier's shoulder pads), 4.2 cm on the chest (the plate), 3.0 cm on
his side (the cummerbund). v4: from the bag's wall just under the rim to the top of his shoulder it runs straight
and taut (no dip onto his back and no hump), and from under his arm straight back into the bag's front wall. v5
(mavis: "more flush"): the fitted line is pulled in 7 mm over the shoulder, 8 mm on the chest and 5 mm on his
side (FLUSH_IN); its middle line then stays 1.0 cm or more off the scan standing, crouched and walking (the pad is
1.2 cm thick round it), 0.4 cm at a lowered run. Prone and dragging bend the neck and shoulders up into where any rigid strap is.

v5 (2026-12-06, against the v4 shots: from the side the bag hung 20-30 cm behind him, behind the Kitbag, and the
strap was a straight bar through the air). The rig's cameras were refitted to the v4 shots (they had been drawn with
his spine as up; the game's camera keeps the world's up, 7 degrees off it): the bag is now placed by VARIANTS (see
there), its back panel against him, 0.17 deep and 0.23 wide, the Talon squeezed to (0.72, 0.80) of its footprint so
its poles stay inside. The strap uses only the stretch of PATH that lies on him (PATH[3] behind the shoulder to
PATH[20] under the arm; the rest of PATH was the old straight runs) and new ends for each model (STRAP_FIT) wrapped
onto the scan from the panel. Standing it keeps 1 to 3 cm off the scan from behind the shoulder to under the arm;
only the few centimetres between his back or side and the panel cross a gap (the pack model's panel stays about
9 cm behind the back of his arm, the room the arm needs at a walk). Clear of the body standing, crouched and
walking; the swinging left arm reaches the pack model by up to 3 cm at a lowered walk, and the bare model meets his
back by up to 3 cm at a raised walk (the launcher proxy does not follow his spine exactly). Running and sprinting
reach both, as with any launcher.

v6 (2026-12-06, mavis's round 6 notes and photos in _review/talon-bag-refs/round6):
  - Shadow: the shadow volume is one closed, triangulated solid with every edge sharp (shadow_volume(); it was two
    prisms with their top caps inside out, which drew long bands of shadow and light across him and the pack).
    The geometry blocks' caps are turned the right way too, and their two components split where they meet.
  - Inside: the lining goes down to a floor facing up (FLOOR), so looking down into the bag no longer shows the sky.
  - Waist belt (waist_belt()): two padded wings at the lower back corners, each ending in webbing that hangs free
    with half of the side-release buckle (male on his right, female on his left); never buckled round him.
    v6b: each half dangles straight down beside the bag's lower side (belt_lines()), no longer stuck out sideways.
  - MOLLE (molle_pocket()): a pocket standing out over the lower front and sides, its top edge bound, with
    horizontal rows of webbing sewn down by bar tacks every 1.5 inch. Above it the mesh and two cinch straps that
    run slanted down from their buckles toward his right (cinch_straps()), as in ref_molle_front_olive.png.
  - The ring round the tube closed 8 mm in at the middle of the front (a crease down it): fixed in perimeter().

v7 (2026-12-06, mavis: "they are wearing the right strap on the left arm. it should slouch and hang off center a
little bit and it should look like it's being weighed down"): the bag has two shoulder straps down its back panel
(_review/talon-bag-refs/5243). The worn one is now the bag's LEFT strap (strap_anchor(bag, +1): ladder-lock under the
rim, foot near the bottom, STRAP_Z left of the middle), running straight and taut from the ladder-lock to the shoulder
(STRAP_FIT k), over it and under the arm (PATH), and straight back to its foot. The pack model's strap came from the
bag's right side until now. The right strap hangs slack on the panel, its slack sagging toward the low side
(spare_strap()). The bag hangs from the left strap (SLOUCH_*): turned 10 degrees about the strap's top anchor so its
right side sags, its bottom 1 degree in toward him, 4 cm lower; the pack model 4 mm further out so it keeps 1.5 cm off
the Kitbag. The belt halves' free ends hang plumb in the world, not turned with the bag (belt_lines()). The inventory
picture shows the bag upright.

v9 (mavis 2026-12-11, with photos of the real NAR carrier: "actual stitched flaps of material that actually make the
straps attach to the bag realistically", "more of a pocket where the litter sits into and has molle that can attach to
the outsides of it instead of an actual backpack"): the item is the "NAR Talon(R) II 90C Bag". Above its pocket the
real carrier has no walls, the folded litter's own fabric shows there, so the rim's webbing binding is gone (the fabric's
folded edge instead), the back panel stands PANEL_EXT above it with a carry handle (panel_top()), the MOLLE is standard
PALS (four 1 inch rows, 1 inch apart) on a pocket standing 9 mm off the litter, and the cinch straps run level round the
front only, with a side-release buckle in the middle and a ladder-lock on a box-X tab at each side (cinch_straps()). Every
strap meets the bag through a webbing tab sewn on with a box-X stitch (boxx_patch(), the square drawn in the Talon's own
webbing picture): each shoulder strap's tab runs from the panel's top seam to a ladder-lock 2.5 cm off the panel (the pad
starts there) and from its bottom seam up to a side-release buckle at the strap's foot (worn_strap_tabs(), spare_strap());
each waist-belt wing carries a box-X where it is sewn on.

LODs: 1 (visual, no shadow), shadow volume 10000 (one closed solid: the poles' block, a step at the rim, the bag; v6b:
and a slim closed tube along each hanging belt half), geometry (with mass), view geometry and fire geometry (two
convex blocks, and v6b a slim box for each belt half's free end), memory.

  python tools/build_talon_carry_bag.py            needs numpy and PIL, and hemtt on the path for the picture
"""
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import struct                                                   # noqa: E402
from build_pocket_bvm import PModel, RES_PROPS, memory           # noqa: E402
from build_pocket_bvm import write as _write                     # noqa: E402
import build_talon_strap_arcs as TS                              # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons/acme_talon"
OUT = ADDON
DATA = ADDON / "data"
WEB = r"acme_talon\data\talon_web_co.paa"
WEB_M = r"acme_talon\data\talon_web.rvmat"
MESH = r"acme_talon\data\talon_mesh_co.paa"
MESH_M = r"acme_talon\data\talon_mesh.rvmat"
MATS = {WEB: WEB_M, MESH: MESH_M}

# Texture scales of the Talon's own models (talon_open.p3d): the webbing picture repeats every 0.2 m and a 5 cm
# strap spans v 0.25..0.5 of it; the mesh repeats every 6.8 cm.
WEB_PER_M = 5.0
MESH_PER_M = 14.71
V_PLAIN = (0.25, 0.5)        # plain webbing, a 5 cm band
V_STITCH = (0.75, 0.875)     # webbing with a dashed stitch line, 2.5 cm
V_EDGE = (0.0, 0.25)         # webbing with stitched edges

# ---- the bag (model axes as above) -------------------------------------------------------------------------------
ZC = -0.19          # its middle, across the back: 6 cm to the left of the spine (it hangs toward the strap)
Y_IN = -0.27        # the face of the back panel: his back (-0.19, -0.25 running) and the plate carrier's back
DEPTH = 0.17        # back panel to front (v4: 0.20; v5: slimmer, so beside a Kitbag it ends near the pack's back)
WIDTH = 0.23        # across the back panel (v4: 0.25)
TOP = -0.15         # the rim: level with the tops of his shoulders
BOTTOM = 0.34       # at his belt
RADIUS = 0.06       # the corners of the tube (v4: 0.07)
BULGE = 0.008       # the soft sides bow out this much at their middles
MOLLE_TOP = 0.11    # below this the front and sides are Cordura with MOLLE rows, above it mesh
MOLLE_ROWS = (0.140, 0.191, 0.242, 0.293)   # v9: PALS, 1 inch webbing 1 inch apart (2 inch pitch), as on the real pocket
CINCH = (-0.105, 0.035)   # the two cinch straps
TALON_TOP = -0.335  # the tops of the Talon's handle caps (handles up): its knuckles stand just over the rim
TALON_CUT = 0.06    # the Talon is drawn from its top down to this far below the rim (the rest is in the bag)
FLOOR = BOTTOM - 0.025   # v6: the inside floor (facing up) and the bottom of the inside lining
TALON_SQUEEZE = (0.72, 0.80)   # the folded Talon's footprint in the slim bag (depth, width): poles inside the walls

# Where the bag is worn (see above): its middle (torso axes y, z) and how far it is turned about the vertical,
# from its back panel facing forward (0) toward facing his spine (90); then leaned about its middle: its top back
# (away from his back) by LEAN_BACK degrees and out to his left by LEAN_OUT. One set for each model (VARIANTS);
# use_variant() sets these.
POSE_YC = -0.43
POSE_ZC = 0.035
POSE_TH = 90.0
LEAN_BACK = 5.0
LEAN_OUT = 3.0

# v5 (2026-12-06, against the v4 shots: the bag hung 20-30 cm behind him, behind the Kitbag, on a strap that was a
# straight bar through the air). Two models again, both with the back panel against him (POSE_TH 0):
#   talon_carry_bag.p3d       no backpack: on the left half of his back, its back panel on the plate carrier's back
#   talon_carry_bag_pack.p3d  with a backpack: right beside the Kitbag's left side (1.5 cm off its wall), its back
#                             panel against the back of his left shoulder and ribs, like a second, slim one-arm bag;
#                             its top a little toward him so it hangs plumb in the standing pose (world up there is
#                             7 degrees forward of his spine), which also takes its lower part off the swinging arm.
# The Kitbag (B_Kitbag_rgr) on B_Soldier_F, read off the v4 NLAW + Kitbag shots with the rig's cameras refitted
# (_review/talon-bag-shots/v5/tools/kitbox.py): left wall z -0.075, back y -0.37, front (the plate carrier's back)
# y -0.21, from x -0.21 to 0.20. The variant is picked in game by fn_talonBag.sqf "fit" (backpack or none).
# panel_y: the back panel's face at the rim; z_in, z_out: the sides (torso z); lean_back as LEAN_BACK.
VARIANTS = {
    "talon_carry_bag": dict(panel_y=-0.232, z_in=-0.262, lean_back=0.0, lean_out=0.0),
    "talon_carry_bag_pack": dict(panel_y=-0.190, z_in=-0.056, lean_back=-6.0, lean_out=0.0),   # v7: z_in -0.060 -> -0.056 (1.5 cm off the Kitbag once slouched)
}
VARIANT = "talon_carry_bag"

# v7 (mavis 2026-12-06: "they are wearing the right strap on the left arm. it should slouch and hang off center a
# little bit and it should look like it's being weighed down since the bulk of the weight is the litter"). The bag
# has two shoulder straps down its back panel (_review/talon-bag-refs/5243): each with a ladder-lock at the top of the
# panel and its foot sewn at the bottom, STRAP_Z in from the middle. On the left shoulder he wears the bag's LEFT
# strap (+z, the side nearest his left arm); the right one hangs slack on the panel (spare_strap()).
# The bag hangs from that strap: it is turned SLOUCH_ROLL degrees about the strap's top anchor so its unsupported
# right side sags, its bottom swung SLOUCH_PITCH degrees in toward him, and dropped SLOUCH_DROP. Turning about the
# top-left anchor keeps that corner where the strap holds it (up toward the shoulder); everything to its right and
# below swings down and out to the left, away from the Kitbag.
STRAP_Z = 0.050             # each strap's middle line, from the panel's middle
STRAP_TOP = 0.030           # the ladder-lock: this far below the rim
STRAP_FOOT = 0.030          # the strap's foot: this far above the bottom
SLOUCH_ROLL = 10.0
SLOUCH_PITCH = 1.0
SLOUCH_DROP = 0.040
POSE_XD = 0.0               # set by use_variant: the drop (and the turn's pivot correction) along his spine


def strap_anchor(bag, side, top=True):
    """A shoulder strap's end on the back panel (bag frame, before placed()): side +1 the bag's left (+z), -1 its
    right; top: the ladder-lock under the rim, else its foot. Returns (point on the panel's face, out = +y)."""
    x = TOP + STRAP_TOP if top else BOTTOM - STRAP_FOOT
    dz = side * STRAP_Z
    t = (bag.b - RADIUS - dz) / (2 * (bag.b - RADIUS))
    bow = BULGE * math.sin(math.pi * min(max(t, 0.0), 1.0))
    return np.array([x, bag.yc + bag.a + bow, bag.zc + dz]), np.array([0.0, 1.0, 0.0])


def use_variant(name):
    """Set POSE_* and LEAN_* for one model of VARIANTS: the back panel faces him (POSE_TH 0); then the v7 slouch,
    turned about the left strap's top anchor and dropped."""
    global POSE_YC, POSE_ZC, POSE_TH, LEAN_BACK, LEAN_OUT, VARIANT, POSE_XD
    v = VARIANTS[name]
    VARIANT = name
    POSE_TH, LEAN_BACK, LEAN_OUT = 0.0, v["lean_back"], v["lean_out"]
    POSE_XD = 0.0
    a, b = DEPTH / 2, WIDTH / 2
    # the panel's face is at bag.yc + a (+ its bow) before the lean; the lean moves the rim's middle forward by
    # (rim - middle) * sin(-lean_back)
    xm = (TOP + BOTTOM) / 2
    rim_shift = (TOP - xm) * math.sin(math.radians(LEAN_BACK))
    POSE_YC = v["panel_y"] - a - BULGE - rim_shift
    POSE_ZC = v["z_in"] + b + BULGE
    bag = Bag()
    anc = strap_anchor(bag, +1)[0]
    p0 = np.array(placed({"points": [tuple(anc)], "normals": [(0, 0, 0)]}, bag)["points"][0])
    LEAN_BACK = v["lean_back"] + SLOUCH_PITCH
    LEAN_OUT = v["lean_out"] - SLOUCH_ROLL
    p1 = np.array(placed({"points": [tuple(anc)], "normals": [(0, 0, 0)]}, bag)["points"][0])
    POSE_XD = p0[0] - p1[0] + SLOUCH_DROP
    POSE_YC += p0[1] - p1[1]
    POSE_ZC += p0[2] - p1[2]


def bag_rotation():
    """The turn placed() gives the bag (bag frame -> torso), as a matrix on (x, y, z)."""
    E = [placed({"points": [], "normals": [tuple(e)]}, None)["normals"][0] for e in np.eye(3)]
    return np.array(E, float).T


def world_down(swing=0.0):
    """Straight down (gravity) in the torso frame of the standing pose: 7 degrees behind his spine, plus swing."""
    phi = math.radians(7.0 + swing)
    return np.array([math.cos(phi), -math.sin(phi), 0.0])

# The shoulder strap's middle line and the direction away from the body there (fitted, see above): [x, y, z, nx, ny, nz]
PATH = [[-0.125, -0.1816, 0.0548, -0.433, -0.851, 0.297],
        [-0.1095, -0.1523, 0.0405, -0.48, -0.81, 0.336],
        [-0.1032, -0.1277, 0.0223, -0.578, -0.777, 0.251],
        [-0.1159, -0.1128, -0.0024, -0.6, -0.762, 0.246],
        [-0.1365, -0.0972, -0.0265, -0.646, -0.745, 0.164],
        [-0.1542, -0.073, -0.0448, -0.891, -0.446, 0.08],
        [-0.1608, -0.0417, -0.0582, -0.974, 0.062, 0.216],
        [-0.1528, -0.009, -0.0666, -0.891, 0.443, 0.098],
        [-0.1334, 0.0205, -0.0713, -0.736, 0.675, 0.045],
        [-0.1102, 0.0476, -0.0763, -0.56, 0.707, -0.432],
        [-0.0829, 0.0695, -0.0768, -0.206, 0.89, -0.407],
        [-0.05, 0.0797, -0.0747, -0.238, 0.959, 0.152],
        [-0.0161, 0.0766, -0.0696, 0.423, 0.889, 0.173],
        [0.0143, 0.0618, -0.0622, 0.892, 0.352, -0.286],
        [0.0443, 0.0435, -0.0627, 0.368, 0.744, 0.558],
        [0.0759, 0.0261, -0.0642, 0.233, 0.658, 0.716],
        [0.1058, 0.0053, -0.0646, 0.245, 0.576, 0.78],
        [0.1328, -0.0192, -0.063, 0.238, 0.512, 0.826],
        [0.1578, -0.0458, -0.0605, 0.211, 0.314, 0.926],
        [0.182, -0.073, -0.0602, 0.03, -0.066, 0.997],
        [0.2057, -0.0989, -0.0625, 0.134, -0.194, 0.972],
        [0.2243, -0.1196, -0.0521, 0.16, -0.226, 0.961],
        [0.2356, -0.1339, -0.0235, 0.236, -0.233, 0.943],
        [0.2461, -0.1477, 0.0085, 0.233, -0.172, 0.957],
        [0.2597, -0.1644, 0.0379, 0.166, -0.24, 0.957],
        [0.27, -0.1768, 0.0561, 0.171, -0.286, 0.943]]
# v7: the worn (left) strap for each model, made by _review/talon-bag-shots/v7/tools/fit7.py: from the left top
# anchor straight and taut to PATH[k] (the last point the straight line reaches without cutting into the scan, standing
# raised or lowered: there it meets the shoulder), PATH[k..e] over the shoulder, down the chest and under the arm, then
# `bot` back to the left foot anchor, kept 2.2 cm or more off the scan and otherwise straight (it carries the load).
# Points [x, y, z, nx, ny, nz] in the torso frame of the slouched bag (SLOUCH_*), so they change with it.
STRAP_FIT = {
    "talon_carry_bag": dict(k=5, e=20,
        bot=[[0.2137, -0.1058, -0.0640, 0.1412, -0.1685, 0.9755], [0.2223, -0.1136, -0.0607, 0.1459, -0.2549, 0.9559], [0.2309, -0.1214, -0.0574, 0.1673, -0.2780, 0.9459], [0.2396, -0.1293, -0.0541, 0.1400, -0.3054, 0.9419], [0.2482, -0.1371, -0.0508, 0.1158, -0.3181, 0.9410], [0.2569, -0.1450, -0.0475, 0.0846, -0.3381, 0.9373], [0.2655, -0.1528, -0.0442, 0.0410, -0.3631, 0.9308], [0.2741, -0.1606, -0.0409, 0.0562, -0.4269, 0.9025], [0.2828, -0.1685, -0.0376, 0.0399, -0.5134, 0.8572], [0.2914, -0.1763, -0.0342, 0.0118, -0.5088, 0.8608], [0.3001, -0.1842, -0.0309, 0.0248, -0.5257, 0.8503], [0.3087, -0.1920, -0.0276, 0.0169, -0.5546, 0.8319], [0.3173, -0.1998, -0.0243, 0.0236, -0.5757, 0.8173], [0.3260, -0.2077, -0.0210, 0.0194, -0.5674, 0.8232], [0.3346, -0.2155, -0.0177, 0.0365, -0.6005, 0.7988], [0.3433, -0.2234, -0.0144, 0.0403, -0.6097, 0.7916]]),
    "talon_carry_bag_pack": dict(k=6, e=20,
        bot=[[0.2105, -0.1028, -0.0578, 0.1333, -0.1670, 0.9769], [0.2160, -0.1077, -0.0482, 0.1412, -0.1685, 0.9755], [0.2214, -0.1126, -0.0386, 0.1381, -0.1907, 0.9719], [0.2269, -0.1175, -0.0290, 0.1396, -0.2027, 0.9692], [0.2324, -0.1224, -0.0194, 0.1505, -0.2033, 0.9675], [0.2379, -0.1273, -0.0098, 0.1418, -0.1944, 0.9706], [0.2433, -0.1322, -0.0002, 0.1160, -0.2073, 0.9714], [0.2488, -0.1371, 0.0093, 0.1155, -0.1916, 0.9746], [0.2543, -0.1419, 0.0189, 0.0882, -0.1966, 0.9765], [0.2597, -0.1468, 0.0285, 0.0882, -0.1966, 0.9765], [0.2652, -0.1517, 0.0381, 0.0672, -0.1893, 0.9796], [0.2707, -0.1566, 0.0477, 0.0430, -0.2274, 0.9729], [0.2761, -0.1615, 0.0573, 0.0300, -0.2206, 0.9749], [0.2816, -0.1664, 0.0669, 0.0181, -0.3161, 0.9486], [0.2871, -0.1713, 0.0765, -0.0044, -0.3250, 0.9457], [0.2926, -0.1762, 0.0860, -0.0189, -0.2909, 0.9566], [0.2980, -0.1811, 0.0956, -0.0280, -0.2829, 0.9587], [0.3035, -0.1860, 0.1052, -0.0384, -0.3713, 0.9277], [0.3090, -0.1909, 0.1148, -0.0691, -0.3089, 0.9486], [0.3144, -0.1957, 0.1244, -0.0782, -0.3265, 0.9419], [0.3199, -0.2006, 0.1340, -0.0812, -0.3349, 0.9387], [0.3254, -0.2055, 0.1436, -0.0852, -0.3330, 0.9391], [0.3308, -0.2104, 0.1532, -0.0954, -0.3343, 0.9376], [0.3363, -0.2153, 0.1627, -0.0867, -0.4096, 0.9081], [0.3418, -0.2202, 0.1723, -0.1000, -0.4325, 0.8961], [0.3473, -0.2251, 0.1819, -0.0867, -0.4939, 0.8652], [0.3527, -0.2300, 0.1915, -0.0867, -0.4939, 0.8652]]),
}

PAD_END_X = 0.06    # the padded part of the strap runs from the bag over the shoulder down to here on the chest
# v4 (mavis 2026-12-06: "remove the arc where it lifts off the shoulder near the bag top"): the fitted line is
# used from its point on top of the shoulder (PATH[ON_SHOULDER]) on; from the bag to there the strap runs
# straight and taut from the top of the bag's wall nearest the shoulder, with no dip onto his back and no hump.
ON_SHOULDER = 5
FLUSH_IN = (0.007, 0.008, 0.005)   # v5: shoulder, chest, side
# v8 (mavis 2026-12-11, with a screenshot: "the strap for the litter sometimes does not stay attached at the top of the
# shoulder and slouches below to the point where the strap goes through the shoulder"): the strap is rigid (the
# launcher proxy follows his spine, not his shoulder), and the fitted line sat 0.4 to 1.2 cm over the B_Soldier_F scan
# at the top of the shoulder. With the rifle lowered, a slouch, or a bulkier plate carrier with shoulder pads the
# shoulder rises through it. Over the top of the shoulder the line is lifted out along its own normal by SHOULDER_LIFT
# (full from PATH[SHOULDER_FULL[0]] to PATH[SHOULDER_FULL[1]], easing to nothing at PATH[SHOULDER_EASE[0]] behind it and
# PATH[SHOULDER_EASE[1]] on the chest), so it rides on the shoulder in those poses instead of inside it.
SHOULDER_LIFT = 0.024
SHOULDER_FULL = (5, 9)
SHOULDER_EASE = (3, 12)


def shoulder_lift(i):
    """How much of SHOULDER_LIFT the fitted point PATH[i] gets (0 to 1, eased)."""
    a, b = SHOULDER_FULL
    lo, hi = SHOULDER_EASE
    if a <= i <= b:
        return 1.0
    if lo < i < a:
        t = (i - lo) / (a - lo)
    elif b < i < hi:
        t = (hi - i) / (hi - b)
    else:
        return 0.0
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Bag:
    """The bag's tube, drawn square behind his back; placed() then puts it where it is worn."""

    def __init__(self):
        self.yc = Y_IN - DEPTH / 2
        self.zc = ZC
        self.a, self.b = DEPTH / 2, WIDTH / 2

    def perimeter(self, inflate=0.0, n_flat=6, n_corner=5):
        """Points round the tube's section, from the middle of the front (the far side from the body) round
        toward the wearer's left: [(y, z, ny, nz, label, s)], s the length along the outside so far."""
        a, b, r = self.a, self.b, RADIUS
        out = []
        # the four flat sides and the four corners, in order: front (-y), left (+z), back (+y), right (-z)
        corners = [(-a + r, b - r, math.pi, math.pi / 2), (a - r, b - r, math.pi / 2, 0.0),
                   (a - r, -b + r, 0.0, -math.pi / 2), (-a + r, -b + r, -math.pi / 2, -math.pi)]
        flats = [("front", (-a, 0.0), (-a, b - r), (-1, 0)), ("side", (-a + r, b), (a - r, b), (0, 1)),
                 ("back", (a, b - r), (a, -b + r), (1, 0)), ("side", (a - r, -b), (-a + r, -b), (0, -1)),
                 ("front", (-a, -b + r), (-a, 0.0), (-1, 0))]
        def add(y, z, ny, nz, label, bow=0.0):
            out.append([self.yc + y + ny * (inflate + bow), self.zc + z + nz * (inflate + bow), ny, nz, label])
        for k, (label, p0, p1, nrm) in enumerate(flats):
            n = n_flat if label != "front" else n_flat // 2
            for i in range(n):
                t = i / n
                # the soft sides bow out: a sine over each whole side (the front is drawn as two halves)
                if label == "front":
                    tt = 0.5 + 0.5 * t if k == 0 else 0.5 * t
                else:
                    tt = t
                add(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, nrm[0], nrm[1], label,
                    BULGE * math.sin(math.pi * tt))
            if k < 4:
                cy, cz, a0, a1 = corners[k]
                for i in range(n_corner):
                    ang = a0 + (a1 - a0) * i / n_corner
                    add(cy + r * math.cos(ang), cz + r * math.sin(ang), math.cos(ang), math.sin(ang), "side")
        # back to the start, to close the ring with its own u (v6: with the front's bow, as the first point has it;
        # without it the ring closed 8 mm in, a crease down the middle of the front)
        add(-a, 0.0, -1, 0, "front", BULGE)
        s = 0.0
        for i, p in enumerate(out):
            if i:
                s += math.hypot(p[0] - out[i - 1][0], p[1] - out[i - 1][1])
            p.append(s)
        return out


def ring_ids(m, bag, x, inflate=0.0, scale=1.0):
    per = bag.perimeter(inflate)
    ids = [m.addf((x, bag.yc + (p[0] - bag.yc) * scale, bag.zc + (p[1] - bag.zc) * scale)) for p in per]
    return ids, per


def zone(label, x0, x1):
    if label == "back":
        return "plain"
    return "mesh" if (x0 + x1) / 2 < MOLLE_TOP else "plain"


def tube_band(m, bag, x0, x1, inflate=0.0, inner=False, force=None, vband=None, band_v0=None):
    """The bag's wall between two heights; inner=True draws it facing into the bag."""
    lo, per = ring_ids(m, bag, x0, inflate)
    hi, _ = ring_ids(m, bag, x1, inflate)
    for i in range(len(per) - 1):
        p, q = per[i], per[i + 1]
        kind = force or zone(p[4] if p[4] == q[4] else ("back" if "back" in (p[4], q[4]) and p[4] == "back" else "side"), x0, x1)
        out = np.array([0.0, (p[2] + q[2]) / 2, (p[3] + q[3]) / 2])
        if inner:
            out = -out
        if kind == "mesh":
            tex = MESH
            uv = [(p[5] * MESH_PER_M, x0 * MESH_PER_M), (q[5] * MESH_PER_M, x0 * MESH_PER_M),
                  (q[5] * MESH_PER_M, x1 * MESH_PER_M), (p[5] * MESH_PER_M, x1 * MESH_PER_M)]
        else:
            tex = WEB
            va, vb = vband or V_PLAIN
            start = x0 if band_v0 is None else band_v0
            v0 = va + (vb - va) * (x0 - start) / 0.05
            v1 = va + (vb - va) * (x1 - start) / 0.05
            uv = [(p[5] * WEB_PER_M, v0), (q[5] * WEB_PER_M, v0), (q[5] * WEB_PER_M, v1), (p[5] * WEB_PER_M, v1)]
        m.quad([lo[i], lo[i + 1], hi[i + 1], hi[i]], tex, out, True, uv, MATS[tex])


def strip_on_bag(m, bag, x0, x1, inflate, labels, vband, thick=0.002):
    """A band of webbing lying round the bag (a MOLLE row, a cinch strap, the rim binding): its outer face, its
    two edges down to the bag, and its two ends if it does not go all round."""
    per = bag.perimeter(inflate)
    sel = [i for i in range(len(per) - 1) if per[i][4] in labels or per[i + 1][4] in labels]
    if not sel:
        return
    full = len(sel) == len(per) - 1
    runs, run = [], [sel[0]]
    for i in sel[1:]:
        if i == run[-1] + 1:
            run.append(i)
        else:
            runs.append(run)
            run = [i]
    runs.append(run)
    va, vb = vband
    for run in runs:
        idx = run + [run[-1] + 1]
        outer = {}
        base = {}
        for x in (x0, x1):
            for i in idx:
                p = per[i]
                outer[(x, i)] = m.addf((x, p[0], p[1]))
                base[(x, i)] = m.addf((x, p[0] - p[2] * thick, p[1] - p[3] * thick))
        for i in run:
            p, q = per[i], per[i + 1]
            out = np.array([0.0, (p[2] + q[2]) / 2, (p[3] + q[3]) / 2])
            uv = [(p[5] * WEB_PER_M, va), (q[5] * WEB_PER_M, va), (q[5] * WEB_PER_M, vb), (p[5] * WEB_PER_M, vb)]
            m.quad([outer[(x0, i)], outer[(x0, i + 1)], outer[(x1, i + 1)], outer[(x1, i)]], WEB, out, True, uv, WEB_M)
            for x, sgn, v in ((x0, -1, va), (x1, 1, vb)):
                m.quad([outer[(x, i)], outer[(x, i + 1)], base[(x, i + 1)], base[(x, i)]], WEB, np.array([sgn, 0, 0]),
                       False, [(p[5] * WEB_PER_M, v)] * 2 + [(q[5] * WEB_PER_M, v)] * 2, WEB_M)
        if not full:
            for i, sgn in ((idx[0], -1), (idx[-1], 1)):
                p = per[i]
                tang = np.array([0.0, -p[3], p[2]]) * sgn
                m.quad([outer[(x0, i)], outer[(x1, i)], base[(x1, i)], base[(x0, i)]], WEB, tang, False,
                       [(0, va), (0, vb), (0.01, vb), (0.01, va)], WEB_M)


def bag_body(m, bag):
    levels = sorted(set([TOP] + [round(x, 4) for x in np.arange(TOP + 0.05, BOTTOM - 0.02, 0.05)] + [MOLLE_TOP, BOTTOM - 0.02]))
    levels = [x for x in levels if x <= BOTTOM - 0.02]
    for x0, x1 in zip(levels, levels[1:]):
        tube_band(m, bag, x0, x1, band_v0=x0)
    # the rounded bottom edge and the bottom
    lo, per = ring_ids(m, bag, BOTTOM - 0.02)
    mid, _ = ring_ids(m, bag, BOTTOM - 0.005, scale=0.97)
    bot, _ = ring_ids(m, bag, BOTTOM, scale=0.9)
    for ra, rb, xa, xb in ((lo, mid, BOTTOM - 0.02, BOTTOM - 0.005), (mid, bot, BOTTOM - 0.005, BOTTOM)):
        for i in range(len(per) - 1):
            p, q = per[i], per[i + 1]
            out = np.array([0.6, (p[2] + q[2]) / 2, (p[3] + q[3]) / 2])
            uv = [(p[5] * WEB_PER_M, 0.27), (q[5] * WEB_PER_M, 0.27), (q[5] * WEB_PER_M, 0.33), (p[5] * WEB_PER_M, 0.33)]
            m.quad([ra[i], ra[i + 1], rb[i + 1], rb[i]], WEB, out, True, uv, WEB_M)
    centre = m.addf((BOTTOM, bag.yc, bag.zc))
    for i in range(len(per) - 1):
        p, q = per[i], per[i + 1]
        uv = [(0.5, 0.375), (0.5 + (p[0] - bag.yc) * WEB_PER_M, 0.375 + (p[1] - bag.zc) * 0.4),
              (0.5 + (q[0] - bag.yc) * WEB_PER_M, 0.375 + (q[1] - bag.zc) * 0.4)]
        m.quad([centre, bot[i], bot[i + 1]], WEB, (1, 0, 0), False, uv, WEB_M)
    # the rim: a webbing binding over the top edge, the lip, and the inside of the bag down from it
    # v9: the real carrier is no tube: above its pocket the folded litter's own fabric shows, held by the cinch
    # straps against the back panel (panel_top). So no webbing binding round the rim: the fabric's folded top edge.
    outer, per = ring_ids(m, bag, TOP - 0.004, 0.0)
    inner, _ = ring_ids(m, bag, TOP - 0.004, -0.006)
    for i in range(len(per) - 1):
        p, q = per[i], per[i + 1]
        m.quad([outer[i], outer[i + 1], inner[i + 1], inner[i]], MESH, (-1, 0, 0), False,
               [(p[5] * MESH_PER_M, 0.0), (q[5] * MESH_PER_M, 0.0), (q[5] * MESH_PER_M, 0.09), (p[5] * MESH_PER_M, 0.09)], MESH_M)
    tube_band(m, bag, TOP - 0.004, TOP + 0.10, inflate=-0.006, inner=True, force="mesh")
    # v6 (mavis: "looking down into the litter pack, you can see straight through the bottom of the bag"): the
    # lining goes all the way down, facing in, and a floor facing up closes it, so the inside is shut from every
    # angle (the outside bottom only shows from below)
    inner_levels = [TOP + 0.10] + [x for x in levels if TOP + 0.10 < x < FLOOR] + [FLOOR]
    for x0, x1 in zip(inner_levels, inner_levels[1:]):
        tube_band(m, bag, x0, x1, inflate=-0.006, inner=True, force="plain", band_v0=x0)
    ring, per = ring_ids(m, bag, FLOOR, -0.006)
    centre = m.addf((FLOOR, bag.yc, bag.zc))
    for i in range(len(per) - 1):
        p, q = per[i], per[i + 1]
        uv = [(0.5, 0.375), (0.5 + (p[0] - bag.yc) * WEB_PER_M, 0.375 + (p[1] - bag.zc) * 0.4),
              (0.5 + (q[0] - bag.yc) * WEB_PER_M, 0.375 + (q[1] - bag.zc) * 0.4)]
        m.quad([centre, ring[i], ring[i + 1]], WEB, (-1, 0, 0), False, uv, WEB_M)
    # v6: the MOLLE is on a pocket standing out from the lower front and sides (molle_pocket)
    molle_pocket(m, bag)


def frame_from(t, up):
    """Orthonormal frame: t (length), w (width), n (out), right-handed as the buckle's x, y, z: z = x cross y."""
    t = unit(t)
    n = unit(np.asarray(up, float) - t * (np.dot(up, t)))
    w = np.cross(t, n)
    return t, n, w


# ---- borrowed meshes: the Talon's buckle and the folded Talon's top ----------------------------------------------
_BUCKLE = None
_TALON = None


def buckle_mesh():
    """The chest strap's side-release buckle of talon_open.p3d: points relative to its middle (x along the strap,
    y up from its underside, z across), normals, faces (corner = (point, normal, u, v)), texture, material."""
    global _BUCKLE
    if _BUCKLE is None:
        pts, nrm, recs, sels = TS.read_lod0(ADDON / "talon_open.p3d")
        P = np.array([p[:3] for p in pts])
        sel = sels["buckle"]
        faces = [r for r in recs if all(v[0] in sel for v in r[0]) and P[r[0][0][0]][2] > 0.2]
        ids = sorted({v[0] for r in faces for v in r[0]})
        Q = P[ids]
        mid = np.array([(Q[:, 0].min() + Q[:, 0].max()) / 2, Q[:, 1].min(), (Q[:, 2].min() + Q[:, 2].max()) / 2])
        remap = {i: k for k, i in enumerate(ids)}
        normals, out = [], []
        for vs, flags, tex, mat in faces:
            corners = []
            for p, n, u, v in vs:
                normals.append(np.array(nrm[n]))
                corners.append((remap[p], len(normals) - 1, u, v))
            out.append((corners, tex.decode("latin1"), mat.decode("latin1")))
        _BUCKLE = (Q - mid, np.array(normals), out)
    return _BUCKLE


def talon_top():
    """The folded Talon (talon_folded.p3d) turned handles up in the bag, from its top down to TALON_CUT below the
    rim: the model's (x, y, z) go to (TALON_TOP + y, -x + yc, z + zc), a turn, so faces keep their side."""
    global _TALON
    if _TALON is None:
        pts, nrm, recs, sels = TS.read_lod0(ADDON / "talon_folded.p3d")
        _TALON = (np.array([p[:3] for p in pts]), np.array(nrm), recs)
    return _TALON


class Extra:
    """Faces with their own normals, added to a level after PModel has made it."""

    def __init__(self):
        self.points, self.normals, self.faces = [], [], []

    def add(self, P, N, faces, R, c, s=1.0):
        """Only the points and normals the faces use are taken."""
        pmap, nmap = {}, {}
        for corners, tex, mat in faces:
            out = []
            for p, n, u, v in corners:
                if p not in pmap:
                    pmap[p] = len(self.points)
                    self.points.append(tuple(R @ (P[p] * s) + c))
                if n not in nmap:
                    nmap[n] = len(self.normals)
                    self.normals.append(tuple(R @ N[n]))
                out.append((pmap[p], nmap[n], u, v))
            self.faces.append((out, tex, mat))

    def into(self, level):
        b_p, b_n = len(level["points"]), len(level["normals"])
        level["points"] = list(level["points"]) + self.points
        level["normals"] = list(level["normals"]) + self.normals
        level["faces"] = list(level["faces"]) + [([(p + b_p, n + b_n, u, v) for p, n, u, v in c], t, m) for c, t, m in self.faces]
        return level


def put_buckle(extra, centre, along, out, scale):
    P, N, faces = buckle_mesh()
    t, n, w = frame_from(along, out)
    R = np.stack([t, n, w], 1)
    extra.add(P, N, faces, R, np.asarray(centre, float), scale)


def put_talon(extra, bag):
    P, N, recs = talon_top()
    P = P * np.array([TALON_SQUEEZE[0], 1.0, TALON_SQUEEZE[1]])
    R = np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    c = np.array([TALON_TOP, bag.yc, bag.zc])
    cut = TOP + TALON_CUT - TALON_TOP
    faces = []
    used = {}
    for vs, flags, tex, mat in recs:
        if min(P[v[0]][1] for v in vs) > cut:
            continue
        faces.append(([(v[0], v[1], v[2], v[3]) for v in vs], tex.decode("latin1"), mat.decode("latin1")))
    extra.add(P, N, faces, R, c)
    return len(faces)


# ---- the shoulder strap ------------------------------------------------------------------------------------------
def strap_attach(target, x):
    """Where the strap meets the bag (torso axes): the point of the bag's wall at height x (in the bag's own
    axes, before the lean) nearest target, and the wall's outward direction there."""
    bag = Bag()
    per = bag.perimeter()
    lv = {"points": [(x, p[0], p[1]) for p in per], "normals": [(0.0, p[2], p[3]) for p in per]}
    lv = placed(lv, bag)
    P, N = np.array(lv["points"]), np.array(lv["normals"])
    i = int(np.argmin(np.linalg.norm(P - np.asarray(target, float), axis=1)))
    return P[i], unit(N[i])


def strap_line():
    """The strap's middle line and its out direction, densely: from its end sewn into the back panel near the rim,
    onto the back of his shoulder, over it (PATH), down his chest, under his arm and round his side back into the
    panel near its foot. Every part of it lies on him (STRAP_FIT, v5); only the last few centimetres between his
    side and the bag cross the gap to the panel."""
    raw = np.array(PATH, float)
    # v5 (mavis 2026-12-06, "the straps need to be more flush"): every fitted point moved in toward him along its
    # own normal, by FLUSH_IN for its stretch of the line (shoulder, chest, side)
    for i in range(len(raw)):
        raw[i, :3] -= unit(raw[i, 3:]) * (FLUSH_IN[0] if i < 10 else FLUSH_IN[1] if i < 19 else FLUSH_IN[2])
        # v8: lifted off the top of the shoulder (SHOULDER_LIFT)
        raw[i, :3] += unit(raw[i, 3:]) * SHOULDER_LIFT * shoulder_lift(i)
    fit = STRAP_FIT[VARIANT]
    bag = Bag()

    def on(p, n):
        lv = placed({"points": [tuple(p)], "normals": [tuple(n)]}, bag)
        return np.array(lv["points"][0]), unit(lv["normals"][0])
    a, an = on(*strap_anchor(bag, +1, True))
    b, bn = on(*strap_anchor(bag, +1, False))
    a1 = a + an * 0.012                                    # off the panel at the ladder-lock
    k, e = fit["k"], fit["e"]
    mid = raw[k:e + 1]
    # sewn into the panel: the top end goes on into it along the run (no kink at the ladder-lock, so the run stays
    # straight), the foot straight in
    a_in, b_in = a1 - unit(mid[0, :3] - a1) * 0.03, b - bn * 0.015
    bot = np.array(fit["bot"], float)
    # v7: the top run is straight and taut from the ladder-lock to the shoulder (PATH[k])
    n_run = max(3, int(np.linalg.norm(mid[0, :3] - a1) / 0.03))
    run = np.array([a1 + (mid[0, :3] - a1) * f for f in np.linspace(0, 1, n_run + 1)[:-1]])
    run_n = np.array([unit(an * (1 - f) + mid[0, 3:] * f) for f in np.linspace(0, 1, n_run + 1)[:-1]])
    pts = np.vstack([a_in, run, mid[:, :3], bot[:, :3], b_in])
    nrm = np.vstack([an, run_n, mid[:, 3:], bot[:, 3:], bot[-1, 3:]])
    nrm = np.array([unit(n) for n in nrm])
    # Catmull-Rom through the points, every 8 mm
    P = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    Nn = np.vstack([nrm[0], nrm, nrm[-1]])
    dense, dn = [], []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        steps = max(2, int(np.linalg.norm(p2 - p1) / 0.008))
        for t in np.linspace(0, 1, steps, endpoint=False):
            dense.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
            dn.append(unit(Nn[i] * (1 - t) + Nn[i + 1] * t))
    dense.append(pts[-1])
    dn.append(unit(nrm[-1]))
    return np.array(dense), np.array(dn)


def strap_section(width, thick, padded):
    """The strap's section in its own (width, out) axes, round the outside, and which side each edge is on."""
    hw, ht = width / 2, thick / 2
    if padded:
        # a padded strap: a flattened round-edged section, fuller on the outside
        sec = []
        for k in range(16):
            a = 2 * math.pi * k / 16
            c, s = math.cos(a), math.sin(a)
            sec.append((hw * math.copysign(abs(c) ** 0.35, c), ht * math.copysign(abs(s) ** 0.6, s)))
        return sec
    return [(hw, ht), (hw * 0.96, ht * 1.15), (-hw * 0.96, ht * 1.15), (-hw, ht), (-hw, -ht), (-hw * 0.96, -ht * 1.15),
            (hw * 0.96, -ht * 1.15), (hw, -ht)]


def shoulder_strap(m, extra):
    line, nrm = strap_line()
    seg = np.diff(line, axis=0)
    length = np.r_[0, np.cumsum(np.linalg.norm(seg, axis=1))]
    pad_end = next(i for i, p in enumerate(line) if p[0] > PAD_END_X and p[1] > 0)
    frames = []
    for i, p in enumerate(line):
        t = line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]
        t, n, w = frame_from(t, nrm[i])
        frames.append((t, n, w))
    # the padded part (5.5 cm, 1.2 cm thick, standing 6 mm off the middle line toward the outside) and the
    # webbing (2.5 cm) from the chest round under the arm to the bag's lower corner, overlapping by 3 cm
    lap = next(i for i in range(pad_end, len(line)) if length[i] - length[pad_end] > 0.03)
    # v9: from the tab sewn on the panel to the ladder-lock it is webbing; the pad starts at the ladder-lock
    ib = next(i for i in range(len(line)) if length[i] > LADDER_AT)
    for lo, hi, width, thick, padded, lift in ((0, ib + 1, 0.025, 0.0032, False, 0.0), (ib, lap, 0.055, 0.012, True, 0.0),
                                               (pad_end, len(line) - 1, 0.025, 0.0032, False, -0.004)):
        sec = strap_section(width, thick, padded)
        rings = []
        for i in range(lo, hi + 1):
            t, n, w = frames[i]
            taper = 1.0
            if padded and i > hi - 6:
                taper = 0.55 + 0.45 * (hi - i) / 6      # the pad narrows into its webbing
            if padded and i < lo + 3:
                taper = min(taper, 0.6 + 0.4 * (i - lo) / 3)   # v9: and out of the ladder-lock
            rings.append([m.addf(line[i] + n * lift + w * (a * taper) + n * b) for a, b in sec])
        k = len(sec)
        for r in range(len(rings) - 1):
            i = lo + r
            for j in range(k):
                jj = (j + 1) % k
                t, n, w = frames[i]
                mid = (np.array(sec[j]) + np.array(sec[jj])) / 2
                o = w * mid[0] / (width / 2) + n * mid[1] / max(thick / 2, 1e-4)
                u0, u1 = length[i] * WEB_PER_M, length[i + 1] * WEB_PER_M
                v0 = V_PLAIN[0] + (V_PLAIN[1] - V_PLAIN[0]) * (j / k)
                v1 = V_PLAIN[0] + (V_PLAIN[1] - V_PLAIN[0]) * ((j + 1) / k)
                m.quad([rings[r][j], rings[r][jj], rings[r + 1][jj], rings[r + 1][j]], WEB, o, True,
                       [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], WEB_M)
        for ring, i, sgn in ((rings[0], lo, -1), (rings[-1], hi, 1)):
            c = m.addf(np.mean([m.filept(q) for q in ring], axis=0))
            for j in range(k):
                m.quad([c, ring[j], ring[(j + 1) % k]], WEB, frames[i][0] * sgn, False,
                       [(0.5, 0.375), (0.52, 0.3), (0.52, 0.45)], WEB_M)
    # the ladder-lock where the tab from the top of the back panel meets the pad (v9: 2.5 cm off the panel, so
    # the tab shows; it was right at the panel's face)
    t, n, w = frames[ib]
    put_buckle(extra, line[ib] + n * 0.0035, t, n, 0.7)
    # v9: the side-release buckle at the strap's foot, where the tab from the bottom of the panel meets it (the
    # real carrier's lower adjusters)
    jf = next(i for i in range(len(line)) if length[i] > length[-1] - FOOT_BUCKLE_AT)
    t, n, w = frames[jf]
    put_buckle(extra, line[jf] + n * 0.0015, t, n, 0.8)


# v7: the bag's RIGHT shoulder strap, not worn: from its ladder-lock under the rim it lies slack on the back panel
# down to its foot, its slack sagging toward the bag's right edge (the low side, where gravity pulls it now the bag
# hangs turned) and partway round the corner, never off the bag. Padded down to SPARE_PAD of the way, then webbing.
SPARE_SAG = 0.030            # how far the slack sags sideways at most (along the panel's surface)
SPARE_PAD = 0.62


def spare_strap_line(bag):
    """The spare strap's middle line on the panel: points and outs (bag frame)."""
    per = fine_perimeter(bag, 0.0, step=0.002)
    S = np.array([p[5] for p in per])
    back = [i for i, p in enumerate(per) if p[4] == "back"]
    i0 = min(back, key=lambda i: abs(per[i][1] - (bag.zc - STRAP_Z)))
    s0 = S[i0]
    top = strap_anchor(bag, -1, True)[0][0]
    foot = strap_anchor(bag, -1, False)[0][0]
    pts, outs = [], []
    for f in np.linspace(0.0, 1.0, 31):
        x = top + (foot - top) * f
        sag = SPARE_SAG * math.sin(math.pi * f) ** 1.3 * (0.6 + 0.8 * f) / 1.15
        s = s0 + sag                          # along the perimeter: +s runs from the panel round to his right
        i = min(int(np.searchsorted(S, s)) , len(per) - 1)
        p = per[i]
        lift = 0.0075 + 0.002 * math.sin(math.pi * f)      # the pad's half thickness and a little slack
        pts.append(np.array([x, p[0] + p[2] * lift, p[1] + p[3] * lift]))
        outs.append(np.array([0.0, p[2], p[3]]))
    return pts, outs


def spare_strap(m, extra, bag):
    pts, outs = spare_strap_line(bag)
    n = len(pts)
    k = int(round(SPARE_PAD * (n - 1)))
    # v9: the pad starts below its ladder-lock; above it the tab from the panel's top seam (panel_tab)
    sweep(m, pts[2:k + 1], outs[2:k + 1], 0.050, 0.011, True,
          taper=lambda i, k=k: min(1.0 - 0.45 * max(0.0, (i + 2 - (k - 4)) / 4.0), 0.6 + 0.4 * min(i, 3) / 3))
    web = [p - o * 0.004 for p, o in zip(pts[k - 2:], outs[k - 2:])]
    sweep(m, web, outs[k - 2:], 0.025, 0.0032, False)
    z = bag.zc - STRAP_Z
    panel_tab(m, bag, z, TOP - PANEL_EXT + 0.004, pts[2][0], boxx_at="from")
    t = pts[3] - pts[1]
    put_buckle(extra, pts[2] + outs[2] * 0.002, t, outs[2], 0.7)
    # its foot: the tab from the bottom seam, and the side-release buckle where it meets the strap
    panel_tab(m, bag, pts[-1][2], BOTTOM - 0.004, pts[-1][0] - 0.006, boxx_at="from")
    t = pts[-3] - pts[-5]
    put_buckle(extra, pts[-4] - outs[-4] * 0.0035, t, outs[-4], 0.8)


def fine_perimeter(bag, inflate, step=0.004):
    """The tube's section resampled every `step` along its outside: [(y, z, ny, nz, label, s)]. Labels at a sample
    come from the nearer of the two coarse points around it."""
    per = bag.perimeter(inflate, n_flat=24, n_corner=12)
    S = np.array([p[5] for p in per])
    out = []
    for s in np.arange(0.0, S[-1], step):
        i = min(int(np.searchsorted(S, s, side="right")) - 1, len(per) - 2)
        p, q = per[i], per[i + 1]
        t = (s - S[i]) / max(S[i + 1] - S[i], 1e-9)
        ny, nz = p[2] + (q[2] - p[2]) * t, p[3] + (q[3] - p[3]) * t
        nl = math.hypot(ny, nz)
        out.append([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, ny / nl, nz / nl, p[4] if t < 0.5 else q[4], s])
    first = list(out[0])
    first[5] = S[-1]
    out.append(first)                       # closes the ring with its own u
    return out


def band(m, bag, xmid, half, inflate, labels, vband, thick, rows=1, dthick=None, keep=None):
    """A band of webbing or Cordura lying round the bag (finely sampled): its middle at height xmid(y, z) (so it
    may run slanted), `half` up and down from it, its base on the wall at `inflate` and its face `thick` out from
    that (dthick(s) adds to it along the band: MOLLE loops between their bar tacks). `rows` splits it into that
    many 5 cm high strips of the webbing picture (vband each). Faces, both long edges and its two ends if it does
    not go all the way round. Returns the samples [(x, y, z, ny, nz, s)] of its middle line on its face."""
    per = fine_perimeter(bag, inflate)
    ok = (lambda p: p[4] in labels) if keep is None else (lambda p: p[4] in labels and keep(p))
    sel = [i for i in range(len(per) - 1) if ok(per[i]) and ok(per[i + 1])]
    if not sel:
        return []
    full = len(sel) == len(per) - 1
    runs, run = [], [sel[0]]
    for i in sel[1:]:
        if i == run[-1] + 1:
            run.append(i)
        else:
            runs.append(run)
            run = [i]
    runs.append(run)
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == len(per) - 2:
        runs[0] = runs[-1] + runs[0]       # a run through the ring's start (the middle of the front)
        runs.pop()
    va, vb = vband
    mids = []
    hs = np.linspace(-half, half, rows + 1)
    for run in runs:
        idx = run + [run[-1] + 1]
        grid, base = {}, {}
        for i in idx:
            p = per[i]
            th = thick + (dthick(p[5]) if dthick else 0.0)
            xm = xmid(p[0], p[1])
            for r, h in enumerate(hs):
                grid[(r, i)] = m.addf((xm + h, p[0] + p[2] * th, p[1] + p[3] * th))
                if r in (0, rows):
                    base[(r, i)] = m.addf((xm + h, p[0], p[1]))
            mids.append((xm, p[0] + p[2] * th, p[1] + p[3] * th, p[2], p[3], p[5]))
        # u runs on without a jump along the run (round a whole loop it comes back to a whole number of repeats)
        total = per[-1][5]
        scale = WEB_PER_M * (max(1, round(total * WEB_PER_M)) / (total * WEB_PER_M) if full else 1.0)
        u_at, u = {}, 0.0
        for k, i in enumerate(idx):
            if k:
                d = per[i][5] - per[idx[k - 1]][5]
                u += (d if d >= 0 else d + total) * scale
            u_at[k] = u
        for k, (i, j) in enumerate(zip(idx, idx[1:])):
            p, q = per[i], per[j]
            out = np.array([0.0, (p[2] + q[2]) / 2, (p[3] + q[3]) / 2])
            u0, u1 = u_at[k], u_at[k + 1]
            for r in range(rows):
                m.quad([grid[(r, i)], grid[(r, j)], grid[(r + 1, j)], grid[(r + 1, i)]], WEB, out, True,
                       [(u0, va), (u1, va), (u1, vb), (u0, vb)], WEB_M)
            for r, sgn, v in ((0, -1, va), (rows, 1, vb)):
                m.quad([grid[(r, i)], grid[(r, j)], base[(r, j)], base[(r, i)]], WEB, np.array([sgn, 0, 0]),
                       False, [(u0, v), (u1, v), (u1, v), (u0, v)], WEB_M)
        if not full:
            for i, sgn in ((idx[0], -1), (idx[-1], 1)):
                p = per[i]
                tang = np.array([0.0, -p[3], p[2]]) * sgn
                ring = [grid[(r, i)] for r in range(rows + 1)] + [base[(rows, i)], base[(0, i)]]
                c = m.addf(np.mean([m.filept(k) for k in ring], axis=0))
                for k in range(len(ring)):
                    m.quad([c, ring[k], ring[(k + 1) % len(ring)]], WEB, tang, False,
                           [(0, va), (0, vb), (0.01, vb)], WEB_M)
    return mids


# The lower front pocket (v6, mavis's photo ref_molle_front_olive.png): a Cordura pocket over the lower 40 % of the
# front, wrapping round both sides, standing POCKET out from the wall, its top edge bound with stitched webbing,
# and on it horizontal MOLLE rows (1 inch webbing, 1.5 inch apart) sewn down by bar tacks every 1.5 inch, so each
# row is a run of shallow loops. Above it the mesh, two cinch straps and the Talon's folded bundle.
POCKET = 0.009               # v9: 0.005; the pocket stands off the litter it holds
TACK = 0.038                 # MOLLE: bar tack spacing along a row (1.5 inch)


def molle_pocket(m, bag):
    top, bottom = MOLLE_TOP, BOTTOM - 0.03
    rows = max(1, int(round((bottom - top) / 0.05)))
    band(m, bag, lambda y, z: (top + bottom) / 2, (bottom - top) / 2, 0.0, {"front", "side"}, V_PLAIN, POCKET, rows=rows)
    # the pocket's bound top edge
    band(m, bag, lambda y, z: top + 0.006, 0.007, POCKET, {"front", "side"}, V_STITCH, 0.0018)

    def loops(s):
        f = (s % TACK) / TACK
        return 0.0016 * math.sin(math.pi * f) ** 0.6     # 0 at a tack, 1.6 mm proud mid-loop
    for x in MOLLE_ROWS:
        band(m, bag, lambda y, z, x=x: x, 0.0125, POCKET, {"front", "side"}, V_STITCH, 0.0009, dthick=loops)


# The two cinch straps (v6): side-release buckle at the front a little to the wearer's left of the middle (the
# photo's left, seen from behind him), each strap running slanted down from it toward his right and round the bag
# in a tilted loop (a plane through the tube: down CINCH_SLOPE for every metre to his right).
CINCH_SLOPE = 0.30
CINCH_BUCKLE_Z = 0.045       # from the middle of the front toward +z (his left)


def cinch_straps(m, extra, bag):
    """v9 (mavis's photos of the real carrier, 2026-12-11): each cinch strap runs level round the front of the folded
    litter, from a webbing tab sewn to each side of the bag (box-X, with a ladder-lock where the strap is pulled
    tight) to a side-release buckle in the middle of the front. It no longer goes round the back panel."""
    for x0 in CINCH:
        mids = band(m, bag, lambda y, z, x0=x0: x0, 0.0125, 0.0045, {"front", "side"}, V_PLAIN, 0.0028,
                    keep=lambda p: p[2] < 0.02)
        # the buckle in the middle of the front, along the strap
        front = [p for p in mids if p[1] < bag.yc]
        p = min(front, key=lambda q: abs(q[2] - bag.zc))
        put_buckle(extra, np.array(p[:3]) + np.array([0.0, -0.0005, 0.0]), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0), 0.8)
        # each end: the ladder-lock on the bag's side, and the tab it hangs on sewn to the side behind it
        for end in (mids[0], mids[-1]):
            e = np.array(end[:3])
            out = unit([0.0, end[3], end[4]])
            back = np.array([0.0, 1.0, 0.0])                       # toward the back panel along the side
            wall = e - out * 0.0073                                # the bag's side under the strap's end
            # the tab is sewn on the side where the strap ends, the strap's end lies over it through the ladder-lock
            boxx_patch(m, wall - back * 0.0125, back, out, 0.025, 0.025, base=0.0022)
            put_buckle(extra, e - back * 0.016 + out * 0.0008, back, out, 0.62)


def sweep(m, pts, outs, width, thick, padded, taper=None):
    """A strap through points pts (its middle line), its face turned to outs (one per point): a closed section
    (strap_section) at each point, capped at both ends. taper(i) scales its width. The webbing picture runs along it."""
    pts = [np.asarray(p, float) for p in pts]
    L = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])])]
    sec = strap_section(width, thick, padded)
    k = len(sec)
    rings, frames = [], []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t, n, w = frame_from(t, outs[i])
        frames.append((t, n, w))
        s = taper(i) if taper else 1.0
        rings.append([m.addf(p + w * a * s + n * b) for a, b in sec])
    for r in range(len(rings) - 1):
        t, n, w = frames[r]
        for j in range(k):
            jj = (j + 1) % k
            mid = (np.array(sec[j]) + np.array(sec[jj])) / 2
            o = w * mid[0] / (width / 2) + n * mid[1] / max(thick / 2, 1e-4)
            u0, u1 = L[r] * WEB_PER_M, L[r + 1] * WEB_PER_M
            v0 = V_PLAIN[0] + (V_PLAIN[1] - V_PLAIN[0]) * j / k
            v1 = V_PLAIN[0] + (V_PLAIN[1] - V_PLAIN[0]) * (j + 1) / k
            m.quad([rings[r][j], rings[r][jj], rings[r + 1][jj], rings[r + 1][j]], WEB, o, True,
                   [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], WEB_M)
    for ring, (t, n, w), sgn in ((rings[0], frames[0], -1), (rings[-1], frames[-1], 1)):
        c = m.addf(np.mean([m.filept(q) for q in ring], axis=0))
        for j in range(k):
            m.quad([c, ring[j], ring[(j + 1) % k]], WEB, t * sgn, False, [(0.5, 0.375), (0.52, 0.3), (0.52, 0.45)], WEB_M)
    return frames


_HALVES = None


def buckle_halves():
    """The side-release buckle's faces split into its two halves by its separate parts: the male (prongs and
    the squeeze arms, +x) and the female (the receiver, -x); each half's strap bar is at its far end."""
    global _HALVES
    if _HALVES is None:
        P, N, faces = buckle_mesh()
        par = list(range(len(P)))

        def f(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for corners, _, _ in faces:
            for c in corners[1:]:
                par[f(corners[0][0])] = f(c[0])
        groups = {}
        for k, (corners, _, _) in enumerate(faces):
            groups.setdefault(f(corners[0][0]), []).append(k)
        male, female = [], []
        for g in groups.values():
            ids = {c[0] for k in g for c in faces[k][0]}
            (male if P[list(ids), 0].mean() > 0 else female).extend(faces[k] for k in g)
        _HALVES = {"male": male, "female": female}
    return _HALVES


def put_buckle_half(extra, half, bar, down, out, scale):
    """One half of the buckle hanging from its strap: its bar at `bar`, the rest of it below, along `down`."""
    P, N, _ = buckle_mesh()
    t = -np.asarray(down, float) if half == "male" else np.asarray(down, float)   # +x of the buckle: male's bar end
    t, n, w = frame_from(t, out)
    R = np.stack([t, n, w], 1)
    centre = np.asarray(bar, float) + unit(down) * 0.0426 * scale
    extra.add(P, N, buckle_halves()[half], R, centre, scale)


# The waist belt (v6, mavis's photos ref_rear_waist_belt.png and ref_worn_tan_waist_strap.png): two halves sewn to
# the bag's lower back corners, each a padded wing and from its end a length of 1.5 inch webbing with half of the
# side-release buckle on it: the male on his right, the female on his left. They are never buckled round him.
# v6b (mavis 2026-12-06: "should just dangle. there should be 1 of each end of the strap that just dangle down"):
# each half hangs under its own weight. The wing comes out of the back corner seam a little above the bottom with
# its width upright, twists a quarter turn as it falls over and hangs flat against the back of the bag's side, face
# out, down to just below the bottom; from its end the webbing hangs on down along the world's "down" (7 degrees
# behind his spine in the standing pose, less the bag's own lean, plus BELT_SWING), with a slight sway and twist,
# and the buckle half at its end. Everything stays within a few centimetres of the bag's side.
BELT_WING = (0.062, 0.011, 0.030)    # the pad: width, thickness, radius of its turn from out to down
BELT_ROOT = 0.060                    # the pad comes out of the seam this far above the bag's bottom
BELT_PAD_END = 0.035                 # the pad hangs to this far below the bag's bottom
BELT_WEB = (0.038, 0.003, 0.200)     # the hanging webbing: width, thickness, how far it hangs below the pad
BELT_SWING = 3.0                     # the free ends hang this many degrees further back than plumb
BELT_OFF = 0.007                     # the hanging pad's inner face this far out from the bag's side
BELT_TWIST = 25.0                    # the webbing turns this many degrees about its length on the way down


def belt_lines(bag):
    """The two belt halves in the bag's own axes: per side (side, half, pad points, pad outs, web points, web outs,
    down at the end)."""
    # v7: straight down (and BELT_SWING back) in the world, taken into the bag's own frame: the bag is turned
    # (SLOUCH_*), the free ends are not; they hang plumb under it
    down = bag_rotation().T @ world_down(BELT_SWING)
    w, th, R = BELT_WING
    ya = bag.yc + bag.a
    out_lines = []
    for side, half in ((-1, "male"), (1, "female")):
        zs = np.array([0.0, 0.0, side * 1.0])
        z_hang = bag.zc + side * (bag.b + BELT_OFF + th / 2)
        root = np.array([BOTTOM - BELT_ROOT, ya - 0.020, z_hang - side * R])
        y_hang = ya - 0.020 - w / 2               # the pad's width from 2 cm in front of the panel's face forward (his seat at a walk)
        pad, outs = [], []
        for k in range(9):                        # the quarter turn: heading out, then down; face back, then out
            f = k / 8
            ang = f * math.pi / 2
            pad.append(np.array([root[0] + R * (1 - math.cos(ang)), root[1] + (y_hang - root[1]) * smooth01(f),
                                 root[2] + side * R * math.sin(ang)]))
            outs.append(unit(np.array([0.0, -1.0, 0.0]) * math.cos(ang) + zs * math.sin(ang)))
        x0 = pad[-1][0]
        for x in np.linspace(x0, BOTTOM + BELT_PAD_END, 6)[1:]:     # flat down the back of the side
            if x <= BOTTOM:
                pad.append(np.array([x, y_hang, z_hang]))
            else:                                                  # v7: below the bag the pad hangs plumb
                pad.append(np.array([BOTTOM, y_hang, z_hang]) + down * (x - BOTTOM) / down[0])
            outs.append(zs.copy())
        # the webbing: from inside the pad's end straight on down, swaying a little out and back, and twisting
        start = pad[-1] - down * 0.015 - zs * (th / 2 - BELT_WEB[1] / 2 - 0.0005)
        web, wouts = [], []
        n = 14
        for k in range(n + 1):
            f = k / n
            sway = zs * 0.010 * math.sin(math.pi * f) * f + np.array([0.0, -0.006, 0.0]) * f * f
            p = start + down * 0.015 * min(f * n, 1.0) + down * BELT_WEB[2] * f + sway
            web.append(p)
            tw = math.radians(BELT_TWIST) * smooth01(f) * side
            wouts.append(unit(zs * math.cos(tw) + np.array([0.0, -1.0, 0.0]) * math.sin(tw)))
        d_end = unit(web[-1] - web[-2])
        out_lines.append((side, half, pad, outs, web, wouts, d_end))
    return out_lines


def waist_belt(m, extra, bag):
    w, th, _ = BELT_WING
    for side, half, pad, outs, web, wouts, d_end in belt_lines(bag):
        npad = len(pad)
        sweep(m, pad, outs, w, th, True,
              taper=lambda i, n=npad: 1.0 - 0.30 * max(0.0, (i - (n - 3)) / 2.0))
        # v9: the wing is sewn to the bag through a webbing tab: its box-X on the wing's face at the root
        boxx_patch(m, pad[2] + outs[2] * (th / 2), pad[3] - pad[1], outs[2], 0.034, 0.030, base=0.0012)
        sweep(m, web, wouts, BELT_WEB[0], BELT_WEB[1], False)
        put_buckle_half(extra, half, web[-1] + d_end * 0.002, d_end, wouts[-1], 0.8)


def belt_boxes(bag):
    """Per belt half, the corners of slim closed boxes round it (for the shadow and the geometry): a list of
    (centre line points, outs, width, thickness) to sweep a 4-sided section along."""
    w, th, _ = BELT_WING
    out = []
    for side, half, pad, outs, web, wouts, d_end in belt_lines(bag):
        hang = [pad[8], pad[-1]] + [web[k] for k in (5, 10, 14)] + [web[-1] + d_end * 0.07]
        houts = [outs[8], outs[-1]] + [wouts[k] for k in (5, 10, 14)] + [wouts[-1]]
        out.append(([pad[0], pad[4]] + hang, [outs[0], outs[4]] + houts, w * 0.8, th * 0.8))
    return out


def box_tube(m, pts, outs, width, thick):
    """A closed 4-sided tube along pts (triangles, outward), capped at both ends. Returns its triangles."""
    rings = []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t, n, wv = frame_from(t, outs[i])
        rings.append([np.asarray(p) + wv * a * width / 2 + n * b * thick / 2 for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    ids = [[m.addf(q) for q in r] for r in rings]
    tris = []
    for r in range(len(rings) - 1):
        for j in range(4):
            jj = (j + 1) % 4
            q = [rings[r][j], rings[r][jj], rings[r + 1][jj], rings[r + 1][j]]
            centre = np.mean(q, axis=0)
            o = centre - (np.mean(rings[r], axis=0) + np.mean(rings[r + 1], axis=0)) / 2
            for tri in ((ids[r][j], ids[r][jj], ids[r + 1][jj]), (ids[r][j], ids[r + 1][jj], ids[r + 1][j])):
                m.quad(list(tri), "", o, False)
                tris.append(tri)
    for r, sgn in ((0, -1), (len(rings) - 1, 1)):
        t = unit(pts[min(r + 1, len(pts) - 1)] - pts[max(r - 1, 0)]) * sgn
        for tri in ((ids[r][0], ids[r][1], ids[r][2]), (ids[r][0], ids[r][2], ids[r][3])):
            m.quad(list(tri), "", t, False)
            tris.append(tri)
    return tris


def smooth01(f):
    f = min(max(f, 0.0), 1.0)
    return f * f * (3 - 2 * f)


# ---- v9: stitched tabs, the back panel above the litter, the carry handle ---------------------------------------
# mavis 2026-12-11: "making the talon backpack more realistic, like having actual stitched flaps of material that
# actually make the straps attach to the bag realistically", with photos of the real NAR carrier: a back panel the
# folded litter stands against, an open-topped MOLLE pocket it sits down into, cinch straps round the front, and
# every strap sewn to the bag by a short webbing tab with a box-X stitch where it meets a ladder-lock or a buckle.
# The box-X is the one drawn in the Talon's own webbing picture (talon_web_co.paa, the litter's strap ends): the
# square at u 0.0195-0.231, v 0.519-0.731.
BOXX_UV = (0.0195, 0.231, 0.519, 0.731)
PANEL_EXT = 0.032       # the back panel stands this far above the rim, behind the litter
PANEL_THICK = 0.011     # its thickness there (the thin back plate and its cover)
PANEL_CORNER = 0.018    # the radius of its two top corners
LADDER_AT = 0.055       # the worn strap's ladder-lock: this far along the strap from its sewn end (2.5 cm off the panel)
FOOT_BUCKLE_AT = 0.050  # its foot's side-release buckle: this far back from its end in the panel


def boxx_patch(m, centre, along, out, width, length, base=0.002):
    """A webbing tab sewn flat on a surface with a box-X stitch: a thin slab, `length` along `along` and `width`
    across, from the surface point `centre` out to `base` (its face carries the box-X square of the webbing
    picture; its four edges are plain webbing)."""
    c = np.asarray(centre, float)
    t, n, w = frame_from(along, out)
    hl, hw = length / 2, width / 2
    corners = [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]
    lo = [m.addf(c + t * a + w * b - n * 0.0004) for a, b in corners]
    hi = [m.addf(c + t * a + w * b + n * base) for a, b in corners]
    u0, u1, v0, v1 = BOXX_UV
    m.quad(hi, WEB, n, False, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], WEB_M)
    for k in range(4):
        kk = (k + 1) % 4
        mid = (np.array(corners[k]) + np.array(corners[kk])) / 2
        o = t * mid[0] + w * mid[1]
        m.quad([lo[k], lo[kk], hi[kk], hi[k]], WEB, o, False, [(0.05, 0.27), (0.1, 0.27), (0.1, 0.29), (0.05, 0.29)], WEB_M)


def panel_face_y(bag, z):
    """The back panel's face (bag frame, before placed()) at across-position z, with its bow."""
    dz = z - bag.zc
    t = (bag.b - RADIUS - dz) / (2 * (bag.b - RADIUS))
    return bag.yc + bag.a + BULGE * math.sin(math.pi * min(max(t, 0.0), 1.0))


def panel_top(m, extra, bag):
    """The back panel above the rim: a slab PANEL_THICK thick, its outside flush with the panel's face, from inside
    the rim up PANEL_EXT with rounded top corners, bound round its edge; and the carry handle, a webbing loop sewn
    to its top with a box-X tab at each foot (the real carrier's grab handle)."""
    half = bag.b - 0.010
    top = TOP - PANEL_EXT
    # the outline in (x, z), from the bottom left up round the top to the bottom right
    outline = [(TOP + 0.015, bag.zc - half)]
    for k in range(7):
        a = math.pi / 2 * k / 6
        outline.append((top + PANEL_CORNER - PANEL_CORNER * math.sin(a), bag.zc - half + PANEL_CORNER - PANEL_CORNER * math.cos(a)))
    for k in range(7):
        a = math.pi / 2 * k / 6
        outline.append((top + PANEL_CORNER - PANEL_CORNER * math.cos(a), bag.zc + half - PANEL_CORNER + PANEL_CORNER * math.sin(a)))
    outline.append((TOP + 0.015, bag.zc + half))
    back = [m.addf((x, panel_face_y(bag, z) + 0.0004, z)) for x, z in outline]
    front = [m.addf((x, panel_face_y(bag, z) - PANEL_THICK, z)) for x, z in outline]
    cx = TOP - PANEL_EXT / 2
    uv = [(0.5 + (z - bag.zc) * WEB_PER_M, 0.27 + 0.2 * (x - top) / (TOP + 0.015 - top)) for x, z in outline]
    # the two faces as fans of triangles round a middle point (a face holds 3 or 4 points; the panel bows)
    xm = (top + TOP + 0.015) / 2
    uvm = (0.5, 0.27 + 0.2 * (xm - top) / (TOP + 0.015 - top))
    for ring, dy, o in ((back, 0.0004, (0, 1, 0)), (front, -PANEL_THICK, (0, -1, 0))):
        c = m.addf((xm, panel_face_y(bag, bag.zc) + dy, bag.zc))
        for k in range(len(outline) - 1):
            m.quad([c, ring[k], ring[k + 1]], WEB, o, False, [uvm, uv[k], uv[k + 1]], WEB_M)
        m.quad([c, ring[-1], ring[0]], WEB, o, False, [uvm, uv[-1], uv[0]], WEB_M)
    # the bound edge round the top: the webbing with stitched edges
    s = 0.0
    for k in range(len(outline) - 1):
        (xa, za), (xb, zb) = outline[k], outline[k + 1]
        ds = math.hypot(xb - xa, zb - za)
        o = np.array([(xa + xb) / 2 - cx, 0.0, (za + zb) / 2 - bag.zc])
        m.quad([back[k], back[k + 1], front[k + 1], front[k]], WEB, o, False,
               [(s * WEB_PER_M, 0.02), ((s + ds) * WEB_PER_M, 0.02), ((s + ds) * WEB_PER_M, 0.2), (s * WEB_PER_M, 0.2)], WEB_M)
        s += ds
    # the carry handle: a 1 inch webbing loop over the top, its flat faces front and back
    yh = panel_face_y(bag, bag.zc) - PANEL_THICK / 2
    feet = 0.040
    pts, outs = [], []
    for k in range(15):
        f = k / 14
        a = math.pi * f
        z = bag.zc - feet * math.cos(a)
        x = top + 0.010 - 0.034 * math.sin(a) ** 0.85
        pts.append(np.array([x, yh, z]))
        outs.append(np.array([0.0, 1.0, 0.0]))
    sweep(m, pts, outs, 0.025, 0.0032, False)
    for side in (-1, 1):
        for face in (1, -1):
            y = panel_face_y(bag, bag.zc + side * feet) + (0.0 if face > 0 else -PANEL_THICK)
            boxx_patch(m, (top + 0.012, y, bag.zc + side * feet), (1.0, 0.0, 0.0), (0.0, face, 0.0), 0.025, 0.024, base=0.0018)


def panel_tab(m, bag, z, x_from, x_to, rise_to=None, width=0.025, thick=0.0024, boxx_at="from"):
    """A shoulder strap's tab on the back panel (bag frame): webbing sewn flat on the panel's face from x_from to
    x_to at across-position z, the box-X square at its sewn end (boxx_at), and if rise_to is given, on from x_to
    off the panel to that point (where it loops round a buckle)."""
    pts = [np.array([x, panel_face_y(bag, z) + thick / 2 + 0.0004, z]) for x in np.linspace(x_from, x_to, 6)]
    outs = [np.array([0.0, 1.0, 0.0])] * len(pts)
    if rise_to is not None:
        r = np.asarray(rise_to, float)
        d = r - pts[-1]
        for f in (0.35, 0.7, 1.0):
            pts.append(pts[5] + d * f)
            outs.append(np.array([0.0, 1.0, 0.0]))
    sweep(m, pts, outs, width, thick, False)
    xs = x_from if boxx_at == "from" else x_to
    xb = xs + (0.0135 if x_to > x_from else -0.0135) * (1 if boxx_at == "from" else -1)
    boxx_patch(m, (xb, panel_face_y(bag, z) + thick + 0.0002, z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
               width + 0.001, 0.025, base=0.0005)


def to_bag_frame(P):
    """Torso-frame points of the worn bag back to the bag's own frame (the inverse of placed())."""
    bag = Bag()
    xm = (TOP + BOTTOM) / 2
    o = np.array([xm + POSE_XD, POSE_YC, POSE_ZC])
    return (np.asarray(P, float) - o) @ bag_rotation() + np.array([xm, bag.yc, bag.zc])


def worn_strap_tabs(m, bag):
    """The worn (left) strap's two tabs on the back panel: from the panel's top seam down to the ladder-lock, and
    from its bottom seam up to the side-release buckle at the strap's foot (shoulder_strap() draws both buckles)."""
    z = bag.zc + STRAP_Z
    top_anchor = strap_anchor(bag, +1, True)[0]
    foot_anchor = strap_anchor(bag, +1, False)[0]
    # top: sewn into the panel's top seam, down the panel to the ladder-lock (its bar on the strap)
    panel_tab(m, bag, z, TOP - PANEL_EXT + 0.004, top_anchor[0], boxx_at="from")
    # foot: sewn into the bottom seam, up the panel to the strap's foot buckle
    panel_tab(m, bag, z, BOTTOM - 0.004, foot_anchor[0], boxx_at="from")


# ---- shadow volume, geometry, memory -------------------------------------------------------------------------------
def sv_prism(m, ra, rb, axis_a, axis_b):
    """A closed prism between two rings of points (same count, same turn): sides and two fanned caps
    (as build_wheeled_carrier.py)."""
    k = len(ra)
    ia = [m.addf(p) for p in ra]
    ib = [m.addf(p) for p in rb]
    ca, cb = np.mean(ra, axis=0), np.mean(rb, axis=0)
    for j in range(k):
        jj = (j + 1) % k
        out = (ra[j] + ra[jj] + rb[j] + rb[jj]) / 4 - (ca + cb) / 2
        m.quad([ia[j], ia[jj], ib[jj]], "", out, False)
        m.quad([ia[j], ib[jj], ib[j]], "", out, False)
    for j in range(1, k - 1):
        m.quad([ia[0], ia[j], ia[j + 1]], "", -axis_a, False)
        m.quad([ib[0], ib[j], ib[j + 1]], "", axis_b, False)


def section(bag, x, shrink=0.0, n=12):
    """A coarse ring round the tube (for the shadow and the geometry), `shrink` in from the outside."""
    out = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        out.append(np.array([x, bag.yc + (bag.a - shrink) * math.copysign(abs(c) ** 0.6, c),
                             bag.zc + (bag.b - shrink) * math.copysign(abs(s) ** 0.6, s)]))
    return out


def blocks(m, bag, shrink):
    """The bag and the poles standing out of it, as two closed convex blocks (the geometry levels).
    sv_prism's axes run from ring a to ring b (as build_wheeled_carrier.py calls it): here from the top down, +x.
    (v6: until round 5 they were given as -x for the top ring, which turned the top caps inside out.)"""
    X = np.array([1.0, 0.0, 0.0])
    sv_prism(m, section(bag, TOP, shrink), section(bag, BOTTOM, shrink), X, X)
    # the Talon above the rim: four poles and their knuckles, inside 0.22 x 0.29
    top = []
    for x in (TALON_TOP + 0.005, TOP):
        top.append([np.array([x, bag.yc + dy * 0.105 * TALON_SQUEEZE[0], bag.zc + dz * 0.14 * TALON_SQUEEZE[1]])
                    for dy, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    sv_prism(m, top[0], top[1], X, X)


def shadow_volume(m, bag):
    """v6 (mavis 2026-12-06: "the shadows for the talon II in the pack are messed up and drawing weird"): the
    shadow volume as ONE closed solid, all triangles, every edge shared by exactly two faces run opposite ways:
    the poles' block (TALON_TOP down to the rim), a flat step out to the bag's wall at the rim, the bag down to
    BOTTOM, a cap at each end. Points are shared between neighbouring faces, so nothing is left open. The old
    volume was two prisms whose top caps faced into them (an open, inside-out stencil volume: the long diagonal
    bands of shadow and light across him and his pack). Returns the edges (all sharp)."""
    X = np.array([1.0, 0.0, 0.0])
    n = 12
    pole = (0.105 * TALON_SQUEEZE[0], 0.14 * TALON_SQUEEZE[1])

    def ring(x, a, b):
        out = []
        for k in range(n):
            t = 2 * math.pi * (k + 0.5) / n
            c, s = math.cos(t), math.sin(t)
            out.append(np.array([x, bag.yc + a * math.copysign(abs(c) ** 0.6, c), bag.zc + b * math.copysign(abs(s) ** 0.6, s)]))
        return out
    a, b = bag.a - 0.004, bag.b - 0.004
    pole = (min(pole[0], a - 0.008), min(pole[1], b - 0.008))   # the step at the rim must go out all round
    rings = [ring(TALON_TOP + 0.005, *pole), ring(TOP, *pole), ring(TOP, a, b), ring(BOTTOM - 0.004, a, b)]
    ids = [[m.addf(p) for p in r] for r in rings]
    mid = np.mean([p for r in rings for p in r], axis=0)
    tris = []
    for r in range(len(rings) - 1):
        for j in range(n):
            jj = (j + 1) % n
            q = [rings[r][j], rings[r][jj], rings[r + 1][jj], rings[r + 1][j]]
            centre = np.mean(q, axis=0)
            out = centre - np.array([centre[0], mid[1], mid[2]])
            if r == 1:                      # the flat step at the rim faces up
                out = -X
            for tri in ((ids[r][j], ids[r][jj], ids[r + 1][jj]), (ids[r][j], ids[r + 1][jj], ids[r + 1][j])):
                m.quad(list(tri), "", out, False)
                tris.append(tri)
    for r, out in ((0, -X), (len(rings) - 1, X)):
        for j in range(1, n - 1):
            tri = (ids[r][0], ids[r][j], ids[r][j + 1])
            m.quad(list(tri), "", out, False)
            tris.append(tri)
    # v6b: each hanging belt half as a slim closed tube of its own
    for pts, outs, w, th in belt_boxes(bag):
        tris += box_tube(m, pts, outs, w, th)
    edges = sorted({tuple(sorted((t[i], t[(i + 1) % 3]))) for t in tris for i in range(3)})
    return edges


def closed_edges(level):
    """Edges of a level not shared by exactly two faces running opposite ways (0 for a closed solid)."""
    edges = {}
    for corners, _, _ in level["faces"]:
        ids = [c[0] for c in corners]
        for i in range(len(ids)):
            e = (ids[i], ids[(i + 1) % len(ids)])
            edges[e] = edges.get(e, 0) + 1
    return sum(1 for e, k in edges.items() if k != 1 or edges.get((e[1], e[0]), 0) != 1)


def signed_volume(level):
    P = np.array(level["points"], float)
    v = 0.0
    for corners, _, _ in level["faces"]:
        ids = [c[0] for c in corners]
        for j in range(1, len(ids) - 1):
            v += np.dot(P[ids[0]], np.cross(P[ids[j]], P[ids[j + 1]])) / 6
    return v


# ---- the torso turn ------------------------------------------------------------------------------------------------
# Everything above is drawn in the torso's own axes (y out of the chest, z to his left). The launcher proxy's frame
# is turned about his spine against those: measured on the scanned body (17 poses), the line of his shoulders runs
# at about 55 degrees to the proxy's z, the left shoulder forward. Before writing, every level is turned back by that
# much about the middle of his torso (y -0.04, z -0.24), so the bag sits square behind his back in game.
TURN = math.radians(55.0)
TURN_C = (-0.04, -0.24)


def turned(level):
    """A level turned from the torso's axes into the launcher proxy's (a level's points are (x, y, z) here)."""
    c, s_ = math.cos(TURN), math.sin(TURN)

    def rot(v, move):
        cy, cz = TURN_C if move else (0.0, 0.0)
        f, l = v[1] - cy, v[2] - cz
        return (v[0], f * c + l * s_ + cy, -f * s_ + l * c + cz)
    out = dict(level)
    out["points"] = [rot(p, True) for p in level["points"]]
    out["normals"] = [rot(n, False) for n in level["normals"]]
    return out


def placed(level, bag):
    """A level of the bag (drawn square behind his back) turned about the vertical by POSE_TH, so its back panel
    faces in toward his spine, and moved to POSE_YC, POSE_ZC (torso axes). Normals turn with it."""
    t = math.radians(POSE_TH)
    n = (math.cos(t), -math.sin(t))         # where the back panel's +y goes
    w = (math.sin(t), math.cos(t))          # where +z (across the panel) goes

    xm = (TOP + BOTTOM) / 2
    cb, sb = math.cos(math.radians(LEAN_BACK)), math.sin(math.radians(LEAN_BACK))
    co, so = math.cos(math.radians(LEAN_OUT)), math.sin(math.radians(LEAN_OUT))

    def mv(v, move):
        dy, dz = (v[1] - bag.yc, v[2] - bag.zc) if move else (v[1], v[2])
        dx = v[0] - xm if move else v[0]
        y, z = dy * n[0] + dz * w[0], dy * n[1] + dz * w[1]
        # the lean: a point above the middle (dx < 0) goes back (-y) and out (+z)
        dx, y = dx * cb - y * sb, dx * sb + y * cb
        dx, z = dx * co + z * so, -dx * so + z * co
        return (dx + xm + POSE_XD, y + POSE_YC, z + POSE_ZC) if move else (dx, y, z)
    out = dict(level)
    out["points"] = [mv(p, True) for p in level["points"]]
    out["normals"] = [mv(q, False) for q in level["normals"]]
    return out


def merged(a, b):
    """Two levels of the same resolution as one (b's selections are dropped; the visual level has none)."""
    na, nn = len(a["points"]), len(a["normals"])
    out = dict(a)
    out["points"] = list(a["points"]) + list(b["points"])
    out["normals"] = list(a["normals"]) + list(b["normals"])
    out["faces"] = list(a["faces"]) + [([(p + na, n + nn, u, v) for p, n, u, v in c], t, m) for c, t, m in b["faces"]]
    return out


def build(name):
    use_variant(name)
    bag = Bag()
    # the bag and the Talon in it, drawn square behind his back, then placed
    mb = PModel(MATS)
    xb = Extra()
    bag_body(mb, bag)
    panel_top(mb, xb, bag)
    worn_strap_tabs(mb, bag)
    cinch_straps(mb, xb, bag)
    waist_belt(mb, xb, bag)
    spare_strap(mb, xb, bag)
    n_talon = put_talon(xb, bag)
    bag_level = placed(xb.into(mb.level(1, RES_PROPS)), bag)
    # the shoulder strap, fitted on him where the bag is worn
    ms = PModel(MATS)
    xs = Extra()
    shoulder_strap(ms, xs)
    visual = merged(bag_level, xs.into(ms.level(1, RES_PROPS)))
    sv = PModel()
    edges = shadow_volume(sv, bag)
    shadow = placed(sv.level(1e4, {"autocenter": "0"}), bag)
    shadow["sharp"] = edges
    bad = closed_edges(shadow)
    if bad or len(shadow["faces"]) != len(sv.faces) or any(len(c) != 3 for c, _, _ in shadow["faces"]):
        raise SystemExit("%s: shadow volume not a closed triangulated solid (%d open edges)" % (name, bad))
    if signed_volume(shadow) >= 0:         # the file's winding: a solid seen from outside has a negative volume
        raise SystemExit("%s: shadow volume is inside out" % name)
    levels = [visual, shadow]
    for res in (1e13, 6e15, 7e15):
        g = PModel()
        blocks(g, bag, 0.0)
        n = len(g.pts)
        # each block is a component of its own (v6: the bag's prism is its first 24 points, the poles' the last 8;
        # until round 5 the split was at half the points, which cut the bag's prism in two)
        half = 24
        g.weights["Component01"] = {i: 1.0 for i in range(half)}
        g.weights["Component02"] = {i: 1.0 for i in range(half, n)}
        # v6b: each hanging belt half's free part (below the bag) as a slim convex box of its own
        for k, (pts, outs, w, th) in enumerate(belt_boxes(bag)):
            a0 = len(g.pts)
            box_tube(g, [pts[3], pts[-1]], [outs[3], outs[3]], w, th)   # untwisted: a convex box
            g.weights["Component%02d" % (3 + k)] = {i: 1.0 for i in range(a0, len(g.pts))}
        props = {"autocenter": "0"}
        mass = None
        if res == 1e13:
            nb = len(g.pts) - n
            mass = [7.9 / n] * n + [0.1 / nb] * nb       # the Talon II (6.8 kg) in its bag; the belt ends 0.1 kg
        levels.append(placed(g.level(res, props, mass), bag))
    levels.append(placed(memory({"center": [(TOP + BOTTOM) / 2, bag.yc, bag.zc], "top": [TALON_TOP, bag.yc, bag.zc]}), bag))
    write(OUT / (name + ".p3d"), [turned(lv) for lv in levels])
    print("wrote %s.p3d: %d visual faces (%d of them the Talon's), shadow %d faces" % (
        name, len(visual["faces"]), n_talon, len(shadow["faces"])))
    return visual


def write(path, levels):
    """build_pocket_bvm.write, and a level's "sharp" edges (pairs of points) as its #SharpEdges# tag (v6: the shadow
    volume's edges are all sharp, as the engine wants them)."""
    # (a p3d face has 3 or 4 points: a longer one wrote a file hemtt cannot read, B435)
    for lv in levels:
        bad = [len(c) for c, _, _ in lv["faces"] if len(c) not in (3, 4)]
        assert not bad, "faces with %s points in %s" % (sorted(set(bad)), path)
    _write(path, levels)
    data = bytearray(Path(path).read_bytes())
    cursor = 12
    for lv in levels:
        npt, nn, nf = struct.unpack_from("<3I", data, cursor + 12)
        cursor += 28 + npt * 16 + nn * 12
        for _ in range(nf):
            end = data.index(0, cursor + 72)
            cursor = data.index(0, end + 1) + 1
        cursor += 4                                         # TAGG
        if lv.get("sharp"):
            blob = struct.pack("<%dI" % (2 * len(lv["sharp"])), *[i for e in lv["sharp"] for i in e])
            tag = b"\x01#SharpEdges#\0" + struct.pack("<I", len(blob)) + blob
            data[cursor:cursor] = tag
            cursor += len(tag)
        while True:
            end = data.index(0, cursor + 1)
            name = bytes(data[cursor + 1:end])
            cursor = end + 5 + struct.unpack_from("<I", data, end + 1)[0]
            if name == b"#EndOfFile#":
                break
        cursor += 4
    Path(path).write_bytes(bytes(data))


# ---- the inventory picture -----------------------------------------------------------------------------------------
IMAGE_TO_PAA = Path(r"F:/Program Files (x86)/Steam/steamapps/common/Arma 3 Tools/ImageToPAA/ImageToPAA.exe")


def paa_convert(src, dst):
    """paa <-> png: Arma 3 Tools' ImageToPAA where it is installed, else hemtt."""
    if IMAGE_TO_PAA.exists():
        subprocess.run([str(IMAGE_TO_PAA), str(src), str(dst)], check=True, capture_output=True)
    else:
        subprocess.run(["hemtt", "utils", "paa", "convert", str(src), str(dst)], check=True, capture_output=True)


def picture(level, out_paa, size=512):
    """Draw the visual level with its own textures (flat light) on a clear background."""
    from PIL import Image
    tex_cache = {}

    def texture(name):
        if name not in tex_cache:
            arr = np.array([[[90, 90, 90]]], float)
            src = ROOT / "addons" / name.replace("\\", "/")
            if name and src.exists():
                with tempfile.TemporaryDirectory() as tmp:
                    png = Path(tmp) / "t.png"
                    paa_convert(src, png)
                    arr = np.asarray(Image.open(png).convert("RGB")).astype(float)
            tex_cache[name] = arr
        return tex_cache[name]

    P = np.array(level["points"], float)
    # v7: the worn bag hangs turned (SLOUCH_*); the picture shows it upright: the bag's turn taken back off about
    # its middle (the strap's loop turns with it)
    use_variant("talon_carry_bag")
    c0 = np.array(placed({"points": [((TOP + BOTTOM) / 2, Bag().yc, Bag().zc)], "normals": [(0, 0, 0)]}, Bag())["points"][0])
    P = (P - c0) @ bag_rotation() + c0
    # seen from the front-left and a little above, standing up: screen right = -z, screen up = -x
    yaw, pitch = math.radians(-35), math.radians(12)
    view = np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], float)      # model -> (right, up, toward viewer)
    V = P @ view.T
    Ry = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]])
    V = V @ Ry.T @ Rx.T
    # leave the shoulder strap's far loop out of the framing: frame the bag and the poles
    keep = (P[:, 0] < BOTTOM + 0.01 + SLOUCH_DROP)
    lo, hi = V[keep, :2].min(0), V[keep, :2].max(0)
    span = (hi - lo).max() * 1.1
    c = (hi + lo) / 2
    sx = (V[:, 0] - c[0]) / span * size + size / 2
    sy = size / 2 - (V[:, 1] - c[1]) / span * size
    img = np.zeros((size, size, 4))
    zb = np.full((size, size), -1e9)
    light = unit([0.5, 0.7, 0.5])
    for corners, tex, mat in level["faces"]:
        idx = [cc[0] for cc in corners]
        uv = [(cc[2], cc[3]) for cc in corners]
        tx = texture(tex)
        for a, b in ((1, 2), (2, 3))[: len(idx) - 2]:
            tri = [0, a, b]
            x = sx[[idx[k] for k in tri]]
            y = sy[[idx[k] for k in tri]]
            z = V[[idx[k] for k in tri], 2]
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9:
                continue
            x0, x1 = int(max(0, x.min())), int(min(size - 1, x.max() + 1))
            y0, y1 = int(max(0, y.min())), int(min(size - 1, y.max() + 1))
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
            w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            inside &= zz > sub
            if not inside.any():
                continue
            q = V[[idx[k] for k in tri]]
            nn = np.cross(q[1] - q[0], q[2] - q[0])
            nn = nn / (np.linalg.norm(nn) or 1)
            shade = 0.55 + 0.7 * abs(nn @ light)
            u = w0 * uv[tri[0]][0] + w1 * uv[tri[1]][0] + w2 * uv[tri[2]][0]
            v = w0 * uv[tri[0]][1] + w1 * uv[tri[1]][1] + w2 * uv[tri[2]][1]
            h, w = tx.shape[:2]
            col = tx[(np.mod(v, 1) * h).astype(int).clip(0, h - 1), (np.mod(u, 1) * w).astype(int).clip(0, w - 1)]
            sub[inside] = zz[inside]
            img[y0:y1 + 1, x0:x1 + 1][inside] = np.c_[np.clip(col[inside] * shade * 2.0, 0, 255), np.full(inside.sum(), 255)]
    pic = Image.fromarray(img.astype(np.uint8), "RGBA").resize((256, 256), Image.Resampling.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / out_paa.with_suffix(".png").name
        pic.save(png)
        paa = Path(tmp) / out_paa.name
        paa_convert(png, paa)
        out_paa.write_bytes(paa.read_bytes())
    print("wrote", out_paa.relative_to(ROOT))


def main():
    worn = build("talon_carry_bag")
    build("talon_carry_bag_pack")
    if "--no-picture" not in sys.argv:
        picture(worn, DATA / "talon_carry_bag_x_ca.paa")


if __name__ == "__main__":
    main()
