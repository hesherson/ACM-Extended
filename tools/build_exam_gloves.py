"""Exam gloves a medic wears while treating (2026-12-06, mavis: "make 5 colors of nylon glove models that make it so it
hides the gloves (if applicable) on your hands and temporarily replaces it with the nylon gloves when treating a patient
... the gloves get blood on them over time").

  addons/acme_gloves/exam_gloves.p3d                       both gloves, worn in the facewear slot (CfgGlasses)
  addons/acme_gloves/data/exam_glove_<color>_<stage>_co.paa the picture: 5 colors x 7 stages of blood
  addons/acme_gloves/data/exam_glove_<stage>[_t<tear>].rvmat   thin nitrile, one occlusion map per tear
  addons/acme_gloves/data/ui/exam_gloves_<color>_ca.paa    inventory icons

The glove is the game's own hand: the hands of the Arma 3 Samples character (Test_Character_01,
A3_character_example.p3d; the samples may be changed for free Arma 3 content), every level of detail, cut a little
behind the wrist (tools/assets/arma_sample_hand.json, written by --extract). Each point is pushed out from the skin
(SKIN, a little more toward the cuff), the cuff runs on past the cut and ends in a rolled bead, and every point keeps
the sample's own weights on the hand and finger bones, so it bends exactly as the hand under it does
(2026-12-06, mavis: "they should look like this. use the arma example models if you need").

The picture is laid out by hand region: the back and palm of the hand with the cuff below, one strip per finger above,
each wrapped round its part (u round, palm in the middle; v along). The blood is painted from the glove's shape, not
the picture: from the finest level each pixel knows where on the glove it lies, so the blood runs on across every seam,
lies on the palm, on both sides of the fingers and in the webs between them, hardly on the back of the hand and less
toward the cuff (2026-12-06, mavis).

    # Asset generation requires numpy, Pillow, scipy and embreex.
    python tools/build_exam_gloves.py                      (needs hemtt on PATH or HEMTT=..., for the pictures)
    python tools/build_exam_gloves.py --look               (no files: writes previews to tools/art/exam_gloves_*.png)
    python tools/build_exam_gloves.py --extract <A3_character_example.p3d>    (rewrites the hand asset)
"""
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p3d_skinned  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "addons/acme_gloves"
ASSETS = Path(__file__).with_name("assets")
HAND_ASSET = ASSETS / "arma_sample_hand.json"
# the skeleton's pivots in the model file's axes (x his left, y up, z backward); the json keeps x, backward, up
PIV = {k: np.array(v, float)[[0, 2, 1]] for k, v in json.loads((ASSETS / "man_skeleton.json").read_text()).items()}

# ---- the colors: (name, label, nitrile color as it should look) -----------------------------------------------------
# (painted darker than they should look: in game the sun lifts them by about half, 2026-12-06 check)
COLORS = (
    ("blue", "Blue", (66, 84, 124)),      # softer, toward periwinkle (in-game check 2026-12-06)
    ("purple", "Purple", (62, 50, 96)),
    ("black", "Black", (13, 13, 15)),
    ("khaki", "Khaki", (98, 84, 62)),     # the off-white tan of NAR's Bear Claw gloves (mavis, 2026-12-06)
    ("grey", "Grey", (54, 56, 60)),
)
DISPLAY_LABEL = {"Grey": "Gray"}   # mavis 2026-12-08: American English in what players read; classnames stay "Grey"
WET_POWER = 260                # the bloodied stages' specularPower: small sharp glints, not a sheet of light
STAGES = 7                     # clean and six cumulative deposits
TEXTURE = 1024                 # each glove's own square, left glove on the left half of the picture, right on the
                               # right; in each, fingers in the top half, the hand and cuff in the bottom half
NTEXTURE = 2048                # the normal map's square: twice as fine, for the grain, the grip and the creases
PAD = TEXTURE // 128           # pixels kept round each region (the same share of the picture at any size)
# Round 59 (2026-12-13, mavis: "this texture is so blotchy when you are up close. these gloves need to feel and look
# like REAL nitrile gloves"): the 1024x512 picture carried grain painted into the color and broad soft folds in the
# normal map, and DXT chewed both into blotches. Now the color is one clean, even color (only the rolled bead's darker
# rim and a faint gather at the webs and wrist), at 2048x1024; all the fine detail (grain, the textured fingertips,
# fine creases) lives in a 4096x2048 normal map written as a proper _nohq (DXT5, normal-map mipmaps) and an ambient
# shadow map of the creases (so they show in shade too), and the material is satin with a fresnel sheen.

# ---- the glove over the sample hand, metres ---------------------------------------------------------------------
SAMPLE_LODS = (1.0, 2.0, 3.0, 4.0, 1100.0, 10000.0)
CUT_BEHIND = 0.055             # the sample is cut this far behind the wrist (its edge ring lies at 4.9 cm)
SKIN = 0.0020                  # off the skin, the same everywhere: the glove is the sample's skin pushed out this far
# The glove ends at the wrist, on the sample's own skin (round 58, 2026-12-12, mavis: "just make a glove that doesn't
# clip ... stop complicating it", "make the cuff just sit flush around the wrist without it clipping. use the arma 3
# samples character model"). Rounds 13 to 57 drew a cuff tube of our own up the forearm, with room fields, tuned hand
# and forearm shares, length profiles and a sealed cone, and every bit of clipping in those rounds was in that tube,
# never in the hand. So there is no tube: the glove is the sample's hand and wrist, every point pushed out SKIN along
# its normal and carrying the sample's own weights, so it moves exactly like the skin under it. It ends at the sample's
# skin ring about 12 mm behind the wrist (its faces wholly ahead of END_CUT), the wall runs on EXTEND along the arm's
# own slope there, and the edge is a small bead fused to the wall with a short skirt running in under the skin, all
# carrying the last ring's weights. Tried in game (fix58): ending at the sample's ring at 3.5 mm, at 12 mm, 2 and 4 mm
# past it, and at its rings at 48 and 88 mm; a plain rounded edge; the old extra room over the wrist, web and palm. The
# short ones were all flush, with no skin through, standing, kneeling, holding direct pressure, in first person and
# with a G3 watch, the bead without fins or strands, so the longest of them (4 mm past the ring) was kept. The long ones
# stood off the bare forearm (the sample's forearm is wider than a bare arm) and covered the G3 watch.
END_CUT = 0.030                # faces wholly ahead of this far behind the wrist are kept: the edge is the ring at 12 mm
EXTEND = 0.004                 # the wall carried on past that ring
RIM = "bead"                   # "bead": a small rolled edge fused to the wall; "plain": the wall's corner rounded off
BEAD_R = 0.0010                # the bead's radius
BEAD_SINK = 0.5                # its middle above the wall, in radii: it stands 1.5 mm proud
EDGE_R = 0.0006                # the plain edge's radius
SKIRT = 0.008                  # how far in under the wall the skirt runs (from the edge, toward the arm's middle)
CUFF_CREASES = 0.85         # how strongly the gathered wrist creases stand in the normal map


# torn gloves, the longer a medic works on one casualty (2026-12-06, mavis: "gloves rip a bit cleaner than that, there
# are usually larger sweeping rips rather than a bunch of small jagged rips"): what each stage of tearing opens, on
# the left hand's frame. ("rip", face, half width) one long rip across the palm or the back of the hand, the same
# line at both stages, only pulled wider; ("tip", finger, length) the end of a finger torn clean off
# 2026-12-07, mavis: "add more stepping for rips like smaller tears that can turn into bigger tears. i like the final
# tears we have now, but i feel that there could be 3 versions of rip patterns that follow the same path to the final
# rips and tears ... the final rips and tears should have several flaps and tears around the fingers and palm around
# friction points". So every tear of the final glove is listed once, with how far it has opened at each of the three
# tear stages (grow; 0: not yet): a rip opens along its own line from where it started (span of the line, share of its
# width), a small tear grows from a nick (share of its size), a fingertip comes off only at the end, where the split
# across its pad that came first is lost in it. Kinds, all on the left hand's frame:
#   rip:  one long sweep across a face of the hand (RIPS), open widest in its middle
#   tip:  the end of a finger torn off along a slanting line
#   spot: a short lens-shaped split at a friction point: on a finger (finger, metres back from its tip, round it: 0.5 the
#         pad, 0 the back), in the web between two fingers (FRAME.webs index) or on the palm or the back (along, across);
#         dir is "around" the finger, "along" the hand, or degrees from along; half its length, width its widest
# flaps: tongues of glove still hanging at the hole. rip: (side of its line, from..to along it, reach, degrees at root
# and end); tip: (middle round the finger, share of the way round, reach, root, end); spot: (from..to degrees round
# its middle, 0 along dir, reach, root, end)
TEARS = {
    "left": (
        dict(kind="rip", face="palm", width=0.014, start=0.30, grow=((0.35, 0.40), (0.70, 0.75), (1.0, 1.0)),
             flaps=((1, .14, .50, .019, 15, 88), (-1, .46, .79, .015, 22, 163),
                    (1, .64, .83, .006, 18, 125)), ragged=True, lip=True),
        dict(kind="tip", finger="index", length=0.024, grow=(0, 0, 1), flaps=((0.05, 0.42, 0.0100, 10, 70),)),
        dict(kind="spot", at=("finger", "index", 0.011, 0.5), dir="around", half=0.0067, width=0.0033,
             grow=(0.8, 1.3, 0), flaps=((200, 330, 0.0042, 15, 70),)),
        dict(kind="spot", at=("finger", "middle", 0.027, 0.5), dir="around", half=0.0075, width=0.0036,
             grow=(0, 0.6, 1.0), flaps=((20, 160, 0.0049, 15, 65),)),
        dict(kind="spot", at=("web", 0), dir="along", skin=0.004, half=0.0060, width=0.0042,
             grow=(0, 0.5, 1.0), flaps=((200, 340, 0.0042, 20, 75),)),
        dict(kind="spot", at=("palm", 0.024, -0.022), dir=35, half=0.0105, width=0.0045,
             grow=(0, 0.6, 1.0), flaps=((30, 150, 0.0063, 12, 60),)),
        dict(kind="spot", at=("finger", "ring", 0.030, 0.0), dir="around", half=0.0060, width=0.0030,
             grow=(0, 0, 1.0), flaps=((200, 340, 0.0042, 18, 70),)),
    ),
    "right": (
        dict(kind="rip", face="back", width=0.016, start=0.25, grow=((0.35, 0.40), (0.70, 0.75), (1.0, 1.0)),
             flaps=((-1, .10, .46, .022, 9, 83), (1, .38, .71, .014, 20, 137),
                    (-1, .56, .90, .012, 12, 194)), ragged=True, lip=True),
        dict(kind="tip", finger="thumb", length=0.018, grow=(0, 0, 1), flaps=((0.95, 0.40, 0.0085, 10, 72),)),
        dict(kind="spot", at=("finger", "thumb", 0.009, 0.5), dir="around", half=0.0060, width=0.0030,
             grow=(0.8, 1.3, 0), flaps=((20, 150, 0.0039, 15, 70),)),
        dict(kind="spot", at=("finger", "index", 0.026, 0.5), dir="around", half=0.0075, width=0.0036,
             grow=(0, 0.6, 1.0), flaps=((200, 340, 0.0049, 15, 65),)),
        dict(kind="spot", at=("web", 1), dir="along", skin=0.004, half=0.0060, width=0.0042,
             grow=(0, 0.5, 1.0), flaps=((20, 160, 0.0042, 20, 75),)),
        dict(kind="spot", at=("palm", 0.030, 0.034), dir=70, half=0.0112, width=0.0045,
             grow=(0, 0.6, 1.0), flaps=((200, 330, 0.0063, 12, 60),)),
        dict(kind="spot", at=("finger", "middle", 0.032, 0.0), dir="around", half=0.0060, width=0.0030,
             grow=(0, 0, 1.0), flaps=((20, 160, 0.0042, 18, 70),)),
    ),
}
# each rip's line over the hand: from the wrist metres along (toward the knuckles) and across (toward the thumb),
# start, bend, end
RIPS = {
    "palm": ((0.080, 0.030), (0.050, -0.012), (0.010, 0.008)),      # from the web by the thumb round its ball
    "back": ((0.086, 0.022), (0.070, -0.026), (0.018, -0.028)),     # from the index knuckle to the wrist's far side
}
# The back-of-hand rip reads as torn rubber (2026-12-15, mavis picked "make the rip look torn: ragged edge, lifted
# lip"): with straight polygon edges and no lip it read as skin clipping through the glove. Still one long smooth
# sweep (her taste: a few long rips, not jagged shards), but its two edges wander irregularly along it, as a tear
# does (ragged: a slow meander, a finer one with a few sharp kinks where the tear changed direction, a fine grain;
# metres either way, at the rip fully open, less while it is narrow, none at its two ends). Along both edges the
# rubber lifts off the skin and rolls back on itself (lip): the glove's last LIP_W before the edge rises up to
# LIP_LIFT (more in some places than others), and on the edge sits a rolled bead LIP_R thick whose underside goes
# LIP_WALL below the glove's surface, so that from the side the cut shows a thin wall of rubber. Only the rips that
# say ragged / lip (the right glove's back rip). The lip, and one more round of splitting along the ragged edge so
# its wander shows, only on the closest levels (SMOOTH_LEVELS: LOD 1 and first person); the wander itself on all.
# Flaps grow from the raised boundary and fold back toward the remaining nitrile.
RAGGED = (0.0016, 0.0007, 0.00010)   # metres: meander (11 mm across), kinks (4.5 mm), grain (1.8 mm)
LIP_W = 0.0030
LIP_LIFT = 0.00125
LIP_R = 0.00054
LIP_WALL = 0.00022
# Late wear continues the original splits and strips the material back from
# different fingertips on each hand. Dimensions are measured from the tip.
TEAR_STAGES = 7
for hand, lengths in {
    "left": ((0, 17, 31), (31, 42, 56), (20, 36, 53), (0, 14, 38), (0, 0, 23)),
    "right": ((23, 32, 40), (18, 34, 51), (0, 24, 45), (0, 17, 37), (0, 0, 26)),
}.items():
    cuts = list(TEARS[hand])
    for cut in cuts:
        if cut["kind"] == "rip":
            cut["grow"] += ((1, 1.16), (1, 1.35), (1, 1.57))
        elif cut["kind"] == "spot":
            cut["grow"] += tuple(cut["grow"][-1] * k for k in (1.08, 1.19, 1.32))
    for finger, mm in zip(("thumb", "index", "middle", "ring", "pinky"), lengths):
        tip = next((c for c in cuts if c.get("finger") == finger), None)
        if tip is None:
            tip = dict(kind="tip", finger=finger, length=0.001, grow=(0, 0, 0),
                       flaps=((0.13, 0.43, 0.006, 14, 68),))
            cuts.append(tip)
        # Leave a tongue on one face of the finger, a shorter rolled scrap
        # opposite. Offset the roots from finger to finger and between hands.
        i = ("thumb", "index", "middle", "ring", "pinky").index(finger)
        around = ((.08, .92, .03, .84, .15)[i] + (.45 if hand == "left" else 0)) % 1
        reach = (.013, .013, .010, .015, .009)[i]
        tip["flaps"] = ((around, .245, reach, 12, 81 + 14*i),
                        ((around + .44) % 1, .19, .004, 20, 182))
        tip["grow"] += tuple(length * 0.001 / tip["length"] for length in mm)
    TEARS[hand] = tuple(cuts)

VISUAL = (1.0, 2.0, 3.0, 4.0)
VIEW_PILOT = 1.1e3             # first person: the sample's own view level
VISUAL_PROPS = {"autocenter": "0", "lodnoshadow": "1"}

TEX_ROOT = r"acme_gloves\data"


def material_name(stage, tear):
    return f"exam_glove_{stage}" + (f"_t{tear}" if tear else "") + ".rvmat"


def ambient_name(tear):
    return "exam_glove" + (f"_t{tear}" if tear else "") + "_as"


FINGERS = ("thumb", "index", "middle", "ring", "pinky")
# the picture's finger regions and the bones whose points each holds (the ball of the thumb belongs to the hand)
REGION_BONES = {
    "thumb": ("handthumb2", "handthumb3"),
    "index": ("handindex1", "handindex2", "handindex3"),
    "middle": ("handmiddle1", "handmiddle2", "handmiddle3"),
    "ring": ("handring1", "handring2", "handring3"),
    "pinky": ("handpinky1", "handpinky2", "handpinky3"),
}


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) or 1.0)


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- the sample hand
def read_mlod(path):
    """The levels of a model source file: points, faces (point indices, three or four), weights per selection."""
    b = Path(path).read_bytes()
    o, out = 12, []
    for _ in range(struct.unpack("<I", b[8:12])[0]):
        _, _, n_points, n_normals, n_faces, _ = struct.unpack("<6I", b[o + 4:o + 28])
        o += 28
        P = np.frombuffer(b[o:o + n_points * 16], dtype="<f4").reshape(-1, 4)[:, :3].astype(float)
        o += n_points * 16 + n_normals * 12
        faces = []
        for _ in range(n_faces):
            k = struct.unpack("<I", b[o:o + 4])[0]
            faces.append([struct.unpack("<I", b[o + 4 + 16 * j:o + 8 + 16 * j])[0] for j in range(k)])
            o += 72
            o = b.index(b"\0", o) + 1
            o = b.index(b"\0", o) + 1
        o += 4
        W = {}
        while True:
            o += 1
            e = b.index(b"\0", o)
            name = b[o:e].decode("latin1")
            o = e + 1
            size = struct.unpack("<I", b[o:o + 4])[0]
            data = b[o + 4:o + 4 + size]
            o += 4 + size
            if name == "#EndOfFile#":
                break
            if not name.startswith("#"):
                a = np.frombuffer(data[:n_points], dtype=np.uint8).astype(float)
                W[name.lower()] = np.where(a == 0, 0.0, np.where(a == 1, 1.0, (256 - a) / 255.0))
        res = struct.unpack("<f", b[o:o + 4])[0]
        o += 4
        out.append(dict(res=res, P=P, faces=faces, W=W))
    return out


def extract(sample):
    """Each hand of each level the glove uses: the faces wholly on the hand and fingers or on the forearm within
    CUT_BEHIND of the wrist. Written to HAND_ASSET (points to 0.01 mm, weights in whole 255ths)."""
    levels = {}
    for lv in read_mlod(sample):
        if not any(abs(lv["res"] - r) < 1e-3 * r for r in SAMPLE_LODS):
            continue
        P, W = lv["P"], lv["W"]
        proxy = sum((w for k, w in W.items() if k.startswith("proxy")), np.zeros(len(P))) > 0
        sides = {}
        for side in ("left", "right"):
            wrist = PIV[side + "hand"]
            d = unit(wrist - PIV[side + "forearmroll"])
            along = (P - wrist) @ d
            on_hand = sum(w for k, w in W.items() if k.startswith(side + "hand")) > 0.02
            arm = (W.get(side + "forearm", 0 * along) + W.get(side + "forearmroll", 0 * along)) > 0
            near = (along > -CUT_BEHIND) & (np.linalg.norm(P - wrist, axis=1) < 0.12)
            keep = (on_hand | (arm & near)) & ~proxy
            faces = []
            for f in lv["faces"]:
                if all(keep[i] for i in f):
                    faces.extend([[f[0], f[1], f[2]]] + ([[f[0], f[2], f[3]]] if len(f) == 4 else []))
            used = sorted({i for f in faces for i in f})
            new = {old: k for k, old in enumerate(used)}
            bones = [k for k in W if k.startswith(side) and (W[k][used] > 0).any()]
            weights = []
            for old in used:
                w = {b: W[b][old] for b in bones if W[b][old] > 0} or {side + "forearmroll": 1.0}
                weights.append({b: int(round(255 * v)) for b, v in whole_255ths(w).items()})
            sides[side] = dict(points=[[round(float(x), 5) for x in P[i]] for i in used],
                               faces=[[new[i] for i in f] for f in faces], weights=weights)
        levels["%g" % lv["res"]] = sides
    HAND_ASSET.write_text(json.dumps(dict(
        source="Arma 3 Samples, Addons/Test_Character_01/A3_character_example.p3d (Bohemia Interactive; may be "
               "changed for free Arma 3 content): its hands, cut %.3f m behind the wrist" % CUT_BEHIND,
        axes="model file: x his left, y up, z backward; metres; weights in 255ths",
        levels=levels), separators=(",", ":")))
    return levels


def whole_255ths(w):
    """Weights as the file holds them (whole 255ths) and adding up to one, so that the bones carry a point exactly."""
    total = sum(w.values())
    parts = {b: int(round(255 * v / total)) for b, v in w.items()}
    top = max(parts, key=parts.get)
    parts[top] += 255 - sum(parts.values())
    return {b: u / 255.0 for b, u in parts.items() if u > 0}


# ---------------------------------------------------------------- the glove's shape
def vertex_normals(P, faces):
    """Out of the surface. The sample's faces turn so that cross(p1 - p0, p2 - p0) points into it."""
    N = np.zeros_like(P)
    F = np.array(faces)
    c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3):
        np.add.at(N, F[:, k], -c)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def edge_ring(faces):
    """The open edge (the cut behind the wrist) as one loop of points, in the order the faces run along it."""
    edges = set()
    for f in faces:
        for k in range(3):
            edges.add((f[k], f[(k + 1) % 3]))
    nxt = {a: b for (a, b) in edges if (b, a) not in edges}
    start = min(nxt)
    ring = [start]
    while nxt[ring[-1]] != start:
        ring.append(nxt[ring[-1]])
    assert len(ring) == len(nxt), "the cut is not one loop"
    return ring


def glove(res, side, tear=0, smooth=False):
    """One glove of one level: points, faces (sample winding), weights [{bone: w}], the ring at the skirt's end; torn
    so far (tear 0..6), faces opened where it tore. smooth: all visible levels are rounded first
    (round 60, see rounded); the picture's frame, the bake and the tears' anchors use the glove as it is."""
    # the coarse levels (3, 4) are built on the sample's level 2: in game the engine draws the coarsest level it has
    # loaded while a glove first comes on, and the sample's own coarse hands were mittens without fingers (a
    # one-frame blue blob, 2026-12-08)
    src = json.loads(HAND_ASSET.read_text())["levels"]["%g" % COARSE_FROM.get(res, res)][side]
    P0 = np.array(src["points"], float)
    W0 = [{b: u / 255.0 for b, u in w.items()} for w in src["weights"]]
    wrist = PIV[side + "hand"]
    d = unit(wrist - PIV[side + "forearmroll"])
    # (points the sample keeps twice at one place, along its own picture's seams, become one: the glove has its own
    # picture, and a doubled point would open a slit or put a step in the edge)
    first, used, remap = {}, [], {}
    for i in range(len(P0)):
        key = tuple(np.round(P0[i], 5))
        if key not in first:
            first[key] = len(used)
            used.append(i)
        remap[i] = first[key]
    Pf = P0[used]
    Wf = [W0[i] for i in used]
    Ff = [f for f in (tuple(remap[i] for i in f) for f in src["faces"]) if len(set(f)) == 3]
    Nf = vertex_normals(Pf, Ff)                  # from the whole sample skin, so the edge's normals are its own
    alf = (Pf - wrist) @ d
    keep = [f for f in Ff if alf[list(f)].min() >= -END_CUT]
    sub = sorted({i for f in keep for i in f})
    to_sub = {o: k for k, o in enumerate(sub)}
    faces = [tuple(to_sub[i] for i in f) for f in keep]
    P, N, weights = Pf[sub], Nf[sub], [dict(Wf[i]) for i in sub]
    # When the thumb opens during treatment the skin at the web can
    # reach through the membrane. Add clearance there only. Keep the
    # fingers, rolled cuff and all weights on the original hand.
    web = .5 * (PIV[side + "handthumb2"] + PIV[side + "handindex1"])
    clearance = .00195 * np.exp(-np.sum((P-web)**2, axis=1)/.022**2)
    G = P + N * (SKIN + clearance[:, None])
    # past the edge: each edge point's own way up the arm (toward its neighbour on the sample's next ring, the arm's
    # slope there) and out of the wall
    ring = edge_ring(faces)
    nb = {}
    for f in Ff:
        for a in f:
            nb.setdefault(a, set()).update(f)
    tdir, rdir = [], []
    for i in ring:
        o = sub[i]
        best, bt = -d, 0.6
        for j in nb[o]:
            v = Pf[j] - Pf[o]
            if alf[j] < alf[o] - 0.002 and -(v @ d) / np.linalg.norm(v) > bt:
                best, bt = unit(v), -(v @ d) / np.linalg.norm(v)
        tdir.append(best)
        rdir.append(unit(N[i] - best * (N[i] @ best)))
    # the profile past the edge: (along the arm toward the elbow, out of the wall), from the edge ring
    prof = [(EXTEND * (k + 1) / max(1, round(EXTEND / 0.002)), 0.0) for k in range(int(round(EXTEND / 0.002)))]
    if RIM == "bead":
        a0 = -math.asin(BEAD_SINK)
        front = BEAD_R * math.cos(a0)
        middle = EXTEND + front
        for deg in (60, 90, 120, 150, 180, 205, 180 - math.degrees(a0)):
            a = math.radians(deg)
            prof.append((middle - BEAD_R * math.cos(a), BEAD_SINK * BEAD_R + BEAD_R * math.sin(a)))
        end = middle + front
    else:
        for deg in (30, 60, 90):
            b = math.radians(deg)
            prof.append((EXTEND - EDGE_R + EDGE_R * math.sin(b), -EDGE_R + EDGE_R * math.cos(b)))
        end = EXTEND
    prof += [(end + 0.0004, -0.0020), (end + 0.0008, -0.0050), (end + 0.0010, -SKIRT)]
    points = list(G)
    rings = [list(ring)]
    for s, h in prof:
        rings.append([])
        for k, i in enumerate(ring):
            points.append(G[i] + tdir[k] * s + rdir[k] * h)
            weights.append(dict(weights[i]))
            rings[-1].append(len(points) - 1)
    G = np.array(points)
    n = len(ring)
    glove.last = dict(nskin=len(points) - n * len(prof), ring=list(ring), prof=prof)
    strips = []
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            strips += [(a[(k + 1) % n], a[k], b[k]), (a[(k + 1) % n], b[k], b[(k + 1) % n])]
    # turned like the hand's own faces: a face beside the edge runs along it the other way
    if (strips[0][0], strips[0][1]) in {(f[k], f[(k + 1) % 3]) for f in faces for k in range(3)}:
        strips = [f[::-1] for f in strips]
    faces = faces + strips
    smoothed = smooth and res in SPLIT_LIMITS
    if smoothed:
        G, faces, weights = rounded(G, faces, weights, glove.last["nskin"], set(ring), Pf, Ff, alf, sub, side, SPLIT_LIMITS[res])
    if tear:
        fine = res <= 2.0 or res == VIEW_PILOT
        # (a rounded glove is already split once over most of it: the tear's first, widest round of splitting is
        # skipped there, which keeps the torn models' faces below round 59's; with it, the torn-open pair had 36000)
        G, faces, weights = torn(G, faces, weights, side, tear, rounds=3 if fine else 2, lips=False,
                                 first=1 if smoothed else 0, rag_lip=smoothed and res in SMOOTH_LEVELS)
    return G, faces, weights, rings[-1]


# ---- round 60 (2026-12-13, mavis: the gloves must "feel and look like REAL nitrile gloves, not shitty emulations"):
# the fingertips and the fingers' outlines showed the sample hand's straight facets. The finest seen levels are split
# once (each triangle into four), the new point on each edge set on the curve its two ends' normals describe (as
# curved point-normal triangles do), so the outlines round out between the old points, which stay where they were;
# the new points carry the mean of their edge's weights. (Loop's smoothing, tried first, also moves the old points and
# shrank the coarse hand by up to 4 mm, and pulled the webs between the fingers into the next finger.) No new point may
# lie closer than MIN_OFF to the sample's own skin, nor closer than the old glove's face it replaces did: any that
# does gets less of its bulge (none: the old face). The wrist is left exactly as installed (round 58's flush fit): the ring the
# glove ends on, the wall, bead and skirt are not split or moved, and on the skin from that ring to SMOOTH_FROM the new
# points lie on the old faces, fading in to full rounding by SMOOTH_FULL on the hand.
SMOOTH_LEVELS = (1.0, VIEW_PILOT)  # the closest view and the first-person view
MIN_OFF = 0.0015               # no glove point nearer the sample's skin than this
# Bound the interpolation error at joints by weight change times edge
# length. The distance levels used to fall straight to the raw sample
# hand. Keep the second level on the detailed hand, tapering the number
# of curved edges before switching to the lighter mesh.
SPLIT_LIMITS = {1.0: .007, 2.0: .002, 3.0: .006, 4.0: .002, VIEW_PILOT: .007}
MAX_BULGE = 0.0010             # no new point further out than this from its edge (in game the long edges at the
                               # thumb's root bulged 2.4 mm and stood out as a flat plate)
SMOOTH_FROM = -0.004           # along the arm from the wrist's pivot (negative: toward the elbow)
SMOOTH_FULL = 0.008


def closest_on_triangles(Q, A, B, C):
    """For each point of Q (n x 3), the nearest point on each triangle (m): returns (n x m x 3)."""
    ab, ac = B - A, C - A
    ap = Q[:, None, :] - A[None]
    d1 = (ap * ab).sum(-1)
    d2 = (ap * ac).sum(-1)
    bp = Q[:, None, :] - B[None]
    d3 = (bp * ab).sum(-1)
    d4 = (bp * ac).sum(-1)
    cp = Q[:, None, :] - C[None]
    d5 = (cp * ab).sum(-1)
    d6 = (cp * ac).sum(-1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v = vb / den
    w = vc / den
    out = A[None] + ab[None] * v[..., None] + ac[None] * w[..., None]          # inside the face
    def put(mask, val):
        out[mask] = val[mask]
    # edges and corners (Ericson's regions)
    t = np.clip(d1 / np.where(np.abs(d1 - d3) < 1e-30, 1e-30, d1 - d3), 0, 1)
    put((vc <= 0) & (d1 >= 0) & (d3 <= 0), A[None] + ab[None] * t[..., None])
    t = np.clip(d2 / np.where(np.abs(d2 - d6) < 1e-30, 1e-30, d2 - d6), 0, 1)
    put((vb <= 0) & (d2 >= 0) & (d6 <= 0), A[None] + ac[None] * t[..., None])
    t = np.clip((d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-30, 1e-30, (d4 - d3) + (d5 - d6)), 0, 1)
    put((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), B[None] + (C - B)[None] * t[..., None])
    put((d1 <= 0) & (d2 <= 0), np.broadcast_to(A[None], out.shape))
    put((d3 >= 0) & (d4 <= d3), np.broadcast_to(B[None], out.shape))
    put((d6 >= 0) & (d5 <= d6), np.broadcast_to(C[None], out.shape))
    return out


def skin_offset(Q, P, faces):
    """Each point's signed distance from a skin (points P, faces in the sample's winding): positive outside; and
    the skin's outward normal at the nearest place."""
    F = np.asarray(faces)
    A, B, C = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    fn = unit_rows(-np.cross(B - A, C - A))
    dist = np.zeros(len(Q))
    nrm = np.zeros((len(Q), 3))
    for k in range(0, len(Q), 64):
        q = Q[k:k + 64]
        c = closest_on_triangles(q, A, B, C)
        d = np.linalg.norm(q[:, None, :] - c, axis=-1)
        j = d.argmin(axis=1)
        r = np.arange(len(q))
        v = q - c[r, j]
        # beside an edge or a corner several faces are nearest: the side is read off their normals together
        tie = d <= d[r, j][:, None] + 1e-7
        n = unit_rows((tie[..., None] * fn[None]).sum(axis=1))
        s = np.sign((v * n).sum(-1))
        dist[k:k + 64] = d[r, j] * np.where(s == 0, 1, s)
        nrm[k:k + 64] = n
    return dist, nrm


def rounded(G, faces, weights, nskin, ring, Pf, Ff, alf, sub, side, limit):
    """The glove split once and rounded on its skin (points below nskin); the edge ring's edges and the wall, bead and
    skirt past it as they were; new points held clear of the sample's skin (Pf, Ff)."""
    G = np.asarray(G, float)
    weights = [dict(w) for w in weights]
    skin = [tuple(f) for f in faces if max(f) < nskin]
    rest = [tuple(f) for f in faces if max(f) >= nskin]
    N = shading_normals(G, skin)
    along = np.zeros(len(G))
    along[:nskin] = alf[np.asarray(sub)]
    wgt = smoothstep(SMOOTH_FROM, SMOOTH_FULL, along)
    # Ease isolated corners toward the neighbouring arc along the
    # normal only. Preserve at least 1.65 mm at original skin vertices.
    # Long edges are downweighted so the palm cannot pull on a fingertip.
    f = np.asarray(skin)
    a, b = f.ravel(), np.roll(f, -1, axis=1).ravel()
    edge = G[b] - G[a]
    k = 1 / np.maximum(np.linalg.norm(edge, axis=1), .002)**2
    avg = np.zeros_like(G)
    np.add.at(avg, a, edge * k[:, None])
    avg /= np.maximum(np.bincount(a, weights=k, minlength=len(G)), 1)[:, None]
    inset = np.clip(np.sum(avg*N, axis=1)*.42, -.00035, .00024)
    inset[list(ring)] = 0
    G = G + N * (inset*wgt)[:, None]
    edges = sorted({(min(u, v), max(u, v)) for f in skin for u, v in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))})
    new, lin, sm, mids = [], [], [], {}
    for u, v in edges:
        if u in ring and v in ring:
            continue                                  # the edge the wall stands on: not split
        bones = set(weights[u]) | set(weights[v])
        dw = sum(abs(weights[u].get(b, 0) - weights[v].get(b, 0)) for b in bones)
        if len(bones) > 4 or dw * np.linalg.norm(G[v] - G[u]) > limit:
            continue                                  # across a joint: a new point there would not follow the face
        m = (G[u] + G[v]) / 2
        bulge = -(((G[v] - G[u]) @ N[u]) * N[u] + ((G[u] - G[v]) @ N[v]) * N[v]) / 8
        bulge *= min(1.0, MAX_BULGE / max(np.linalg.norm(bulge), 1e-12))
        s_ = min(wgt[u], wgt[v])
        new.append(m + s_ * bulge)
        lin.append(m)
        sm.append(s_)
        w = {}
        for src in (u, v):
            for bone, x in weights[src].items():
                w[bone] = w.get(bone, 0) + 0.5 * x
        weights.append(w)
        mids[(u, v)] = len(G) + len(new) - 1
    new, lin, sm = np.array(new), np.array(lin), np.array(sm)
    has = lambda a, b: mids.get((min(a, b), max(a, b)))
    out = []
    for a, b, c in skin:
        for _ in range(3):
            if has(a, b) is not None:
                break
            a, b, c = b, c, a
        ab, bc, ca = has(a, b), has(b, c), has(c, a)
        if ab is None:
            out.append((a, b, c))
        elif bc is None and ca is None:
            out += [(a, ab, c), (ab, b, c)]
        elif ca is None:
            out += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
        elif bc is None:
            out += [(a, ab, ca), (ab, b, c), (ab, c, ca)]
        else:
            out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    # held clear of the skin: a rounded point no nearer the skin than MIN_OFF, nor than the old face it replaces (where
    # the sample's fingers touch, the old glove already lies nearer); one that is gets less of its bulge, down to none
    # (the old face). Pushing such a point out along its normal was tried: in the webs that drove it into the next finger
    free = np.nonzero(sm > 0)[0]
    floor = np.minimum(MIN_OFF, skin_offset(lin[free], Pf, Ff)[0])
    bulge = new[free] - lin[free]
    share = np.ones(len(free))
    for t in (0.5, 0.25, 0.0):
        d, _ = skin_offset(lin[free] + bulge * share[:, None], Pf, Ff)
        low = d < floor - 1e-6
        if not low.any():
            break
        share[low] = t
    new[free] = lin[free] + bulge * share[:, None]
    P = np.vstack([G, new])
    rounded.last = dict(side=side, new=np.arange(len(G), len(P)), free=len(G) + free, floor=floor, share=share)
    return P, out + rest, weights


COARSE_FROM = {2.0: 1.0, 3.0: 2.0, 4.0: 2.0}   # visual level -> the sample level it is built on
# Every glove also carries six small triangles inside the forearm under the cuff (never seen), named camo1..camo6,
# which the classes paint with the color's other three blood stages: those pictures are then always loaded while
# gloves are worn, and a change of blood stage shows at once (it drew a flat pink or purple glove for three frames
# while the new picture loaded, 2026-12-08). Each covers about the glove's own share of picture per millimetre.
PRELOAD = STAGES - 1
PRELOAD_SIZE = 0.008           # m, each triangle's side
PRELOAD_UV = 0.03              # its share of the picture's width

class Faces(list):
    """A glove's faces with, for a torn glove, the picture's region of each (a split face keeps its parent's)."""
    regions = None
    flat = None                 # for a flap's points: where each lay on the glove before it was torn (for the picture)


_RIP_LINES = {}


def rip_line(face):
    """A rip's line laid on the glove itself (the left one, whole, at its finest): the points of RIPS's curve, each
    set on that face of the hand where it lies."""
    if face not in _RIP_LINES:
        G, faces, weights, _ = glove(1.0, "left")
        N = vertex_normals(G, faces)
        q = G - FRAME.wrist
        flat = np.stack([q @ FRAME.al, q @ FRAME.ac], axis=1)
        facing = (N @ FRAME.n) * (1.0 if face == "palm" else -1.0)
        hand = np.array([r == "hand" for r in regions_of(weights)]) & (facing > 0.35)
        p0, p1, p2 = (np.array(p) for p in RIPS[face])
        ts = np.linspace(0, 1, 81)
        curve = np.outer((1 - ts) ** 2, p0) + np.outer(2 * ts * (1 - ts), p1) + np.outer(ts ** 2, p2)
        line = []
        for c in curve:
            dist = np.where(hand, np.linalg.norm(flat - c, axis=1), 9.0)
            near = np.argsort(dist)[:4]
            w = 1.0 / (dist[near] + 0.002) ** 2
            line.append((G[near] * w[:, None]).sum(axis=0) / w.sum())
        line = np.array(line)
        for _ in range(40):                                        # one smooth sweep, not the faces' steps
            line[1:-1] = 0.25 * line[:-2] + 0.5 * line[1:-1] + 0.25 * line[2:]
        _RIP_LINES[face] = (ts, line)
    return _RIP_LINES[face]


_ANCHORS = {}


def spot_anchor(tear):
    """Where a small tear sits (a point of the whole left glove), the surface's normal there and the direction its
    length runs."""
    key = (tear["at"], tear["dir"])
    if key not in _ANCHORS:
        G, faces, weights, _ = glove(1.0, "left")
        G = np.asarray(G)
        N = vertex_normals(G, faces)
        regs = np.array(regions_of(weights))
        at = tear["at"]
        axis = FRAME.al
        if at[0] == "finger":
            name, back, round_ = at[1:]
            idx = np.nonzero(regs == name)[0]
            u, t, r = FRAME.wrap(name, G[idx])
            a, d = FRAME.axes[name]
            end = (FRAME.tips[name] - a) @ d + 0.005
            du = (u - round_ + 0.5) % 1.0 - 0.5
            score = (t - (end - back)) ** 2 + (du * 2 * math.pi * 0.008) ** 2
            i = idx[score.argmin()]
            axis = d
        elif at[0] == "web":
            i = int(np.linalg.norm(G - FRAME.webs[at[1]], axis=1).argmin())
        else:
            q = G - FRAME.wrist
            flat = np.stack([q @ FRAME.al, q @ FRAME.ac], axis=1)
            facing = (N @ FRAME.n) * (1.0 if at[0] == "palm" else -1.0)
            ok = (regs == "hand") & (facing > 0.35)
            i = int(np.where(ok, np.linalg.norm(flat - np.array(at[1:]), axis=1), 9.0).argmin())
        c, n = G[i], N[i]
        along = unit(axis - n * (axis @ n))
        if tear["dir"] == "around":
            e = unit(np.cross(axis, n))
        elif tear["dir"] == "along":
            e = along
        else:
            ang = math.radians(tear["dir"])
            e = unit(along * math.cos(ang) + np.cross(n, along) * math.sin(ang))
        _ANCHORS[key] = (c, n, e)
    return _ANCHORS[key]


def ragged(L, seed, share):
    """The torn edge's irregular wander (RAGGED), metres either way, for a rip open to the given share of its width."""
    a, b, c = RAGGED
    meander = 2.0 * (noise3(L, 0.011, seed + 100) - 0.5)
    # ridged: smooth runs, a sharp turn now and then (its crease rounded a little: no hooks where the bead goes round)
    kinks = 1.0 - 4.0 * np.sqrt((noise3(L, 0.0045, seed + 101) - 0.5) ** 2 + 0.03 ** 2)
    grain = 2.0 * (noise3(L, 0.0018, seed + 102) - 0.5)
    return (a * meander + b * kinks + c * grain) * min(1.0, share / 0.75) ** 0.5


def tear_depth(L, side, tear, only=None):
    """How far inside a tear each point lies, metres (above 0: torn away), on the left hand's frame, at tear stage
    1..6. Nitrile rips clean: long sweeping rips with smooth edges, not many small jagged ones (2026-12-06, mavis); a
    few short splits at the friction points; each grows along its own line from stage to stage (TEARS). only: that one
    tear of TEARS alone."""
    seed = 41 + (side == "right")
    sway = 0.0010 * (noise3(L, 0.040, seed) - 0.5)                 # a slow wander only: the edges stay clean
    out = np.full(len(L), -1.0)
    if not tear:
        return out
    q = L - FRAME.wrist
    flat = np.stack([q @ FRAME.al, q @ FRAME.ac], axis=1)
    for what in TEARS[side]:
        if only is not None and what is not only:
            continue
        g = what["grow"][tear - 1]
        if not np.any(g):
            continue
        if what["kind"] == "tip":
            name, length = what["finger"], what["length"] * g
            u, t, r = FRAME.wrap(name, L)
            a, d = FRAME.axes[name]
            end = (FRAME.tips[name] - a) @ d + 0.005
            ang = (u - 0.5) * 2 * math.pi                          # 0 down the middle of the pad
            slant = 0.005 * np.sin(ang + (0.9 if side == "left" else -0.7))
            # A V-shaped split with one side longer, breaking up the
            # otherwise uniform cut across each missing fingertip.
            phase = FINGERS.index(name) * 1.63 + (.6 if side == "right" else 0)
            notch = .006 * np.maximum(np.cos(ang + phase), 0) ** 8
            trail = .0038 * np.sin(2*ang + phase) + .0015 * np.sin(5*ang - phase)
            m = t - (end - length) + slant + sway + notch + trail
            m = np.where((r < 0.016) & (np.linalg.norm(L - FRAME.tips[name], axis=1) < length + 0.016), m, -1.0)
        elif what["kind"] == "rip":
            span, share = g
            ts, line = rip_line(what["face"])
            lo = what["start"] * (1 - span)
            hi = what["start"] + span * (1 - what["start"])
            dist = np.linalg.norm(L[:, None, :] - line[None, :, :], axis=2)
            k = dist.argmin(axis=1)
            p = np.clip((ts[k] - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
            wide = what["width"] * share * np.sin(math.pi * p) ** 0.6     # open in the middle, a point at each end
            m = wide - dist[np.arange(len(L)), k] + sway
            if what.get("ragged"):
                # (toward the two ends, where the rip closes to a point, it may still bite into the hole but not tear
                # beyond its line: no islands torn out past the end; and a bite never closes the hole across, or a
                # narrow rip (stage 1, in game) was split in two by a strip of glove)
                r = np.maximum(ragged(L, seed, share), -0.5 * wide)
                fade = np.clip(wide / (0.55 * what["width"] * share), 0.0, 1.0)
                m = m + np.where(r > 0, r * fade ** 1.5, r * np.clip(fade * 3.0, 0.0, 1.0))
            m = np.where((wide > 1e-5) & (flat[:, 0] < FRAME.knuckles - 0.004), m, -1.0)
        else:
            c, n, e = spot_anchor(what)
            half, width = what["half"] * g, what["width"] * g
            d = L - c
            dn = d @ n
            dt = d - np.outer(dn, n)
            x = dt @ e
            y = np.linalg.norm(dt - np.outer(x, e), axis=1)
            pp = x / half
            wide = width * np.clip(1.0 - pp ** 2, 0.0, 1.0) ** 0.6
            m = np.where(np.abs(pp) < 1.0, wide - y, -(np.abs(x) - half) - y)
            m = m - 1.5 * np.maximum(np.abs(dn) - what.get("skin", 0.0015), 0.0) + 0.5 * sway
            m = np.where(np.linalg.norm(d, axis=1) < 0.03, m, -1.0)
        out = np.maximum(out, m)
    return out


def torn(G, faces, weights, side, tear, rounds=2, lips=True, flaps=True, first=0, rag_lip=False):
    """The glove torn to the given stage: round each tear the faces are split finer (so that its edge is ragged
    rubber, not the sample's big triangles), those inside it are taken out, and the torn edge is given a thin lip
    that curls up off the skin, taller in places where a flap stands. Returns points, faces, weights."""
    fit_frame()
    G = [np.array(p) for p in G]
    weights = list(weights)
    faces = [tuple(f) for f in faces]
    regs = face_regions(faces, regions_of(weights))
    left = lambda P: FRAME.to_left(np.array(P), side)
    # a ragged rip's edge is split twice more, there only, so that its wander shows (RAGGED; the closest levels only,
    # SMOOTH_LEVELS: rag_lip)
    rag = [w for w in TEARS[side] if w.get("ragged") and np.any(w["grow"][tear - 1])] if rag_lip else []
    for turn in list(range(first, rounds)) + ([0.0018] if rag else []):
        if isinstance(turn, float):
            # (inside it too: a face reaching right across a narrow rip, its corners all outside, was kept as a strip
            # of glove that split the stage 1 rip in two)
            near = tear_depth(left(G), side, tear, only=rag[0]) > -turn
        else:
            # finer each time and closer to the tear's own line, so that its edge can follow one clean curve
            depth = tear_depth(left(G), side, tear)
            near = (depth > -0.007) if turn == 0 else (np.abs(depth) < (0.0045, 0.0025)[min(turn, 2) - 1])
        mids = {}

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in mids:
                G.append((G[a] + G[b]) / 2)
                w = {}
                for src in (a, b):
                    for bone, x in weights[src].items():
                        w[bone] = w.get(bone, 0) + 0.5 * x
                weights.append(w)
                mids[key] = len(G) - 1
            return mids[key]

        pick = [bool(near[a] or near[b] or near[c]) for a, b, c in faces]
        for (a, b, c), yes in zip(faces, pick):
            if yes:
                mid(a, b), mid(b, c), mid(c, a)
        has = lambda a, b: mids.get((min(a, b), max(a, b)))
        out, out_regs = [], []
        for (a, b, c), region in zip(faces, regs):
            # a face beside a split one is split to meet it, so that no point is left half way along an edge
            for _ in range(3):
                if has(a, b) is not None:
                    break
                a, b, c = b, c, a
            ab, bc, ca = has(a, b), has(b, c), has(c, a)
            if ab is None:
                new = [(a, b, c)]
            elif bc is None and ca is None:
                new = [(a, ab, c), (ab, b, c)]
            elif ca is None:
                new = [(ab, b, bc), (a, ab, bc), (a, bc, c)]
            elif bc is None:
                new = [(a, ab, ca), (ab, b, c), (ab, c, ca)]
            else:
                new = [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
            out += new
            out_regs += [region] * len(new)
        faces, regs = out, out_regs
    P = np.array(G)
    F = np.array(faces)
    # a face goes when all its corners lie inside a tear; corners inside that kept faces still hold are drawn back
    # onto the tear's own line, so the edge is that clean curve and not the faces' zigzag
    inside = tear_depth(left(P), side, tear) > 0
    gone = inside[F].all(axis=1)
    if rounds:
        edge = np.zeros(len(P), bool)
        edge[F[~gone].ravel()] = True
        edge &= inside
        idx = np.nonzero(edge)[0]
        Nv = vertex_normals(P, faces)
        Q = left(P[idx])
        NL = left(Nv[idx]) if side == "left" else -left(Nv[idx])
        for _ in range(8):
            f0 = tear_depth(Q, side, tear)
            g = np.stack([(tear_depth(Q + e * 0.0004, side, tear) - f0) / 0.0004 for e in np.eye(3)], axis=1)
            g -= NL * (g * NL).sum(axis=1)[:, None]                 # along the surface only
            gg = np.maximum((g * g).sum(axis=1), 0.25)
            step = -g * (np.clip(f0, -0.004, 0.004) / gg)[:, None]
            ok = np.abs(f0) < 0.5
            Q[ok] += step[ok]
        P[idx] = left(Q)
        for i in idx:
            G[i] = P[i]
    # a ragged rip is narrow where it starts: a kept face whose corners all sit on its edges (drawn there just now)
    # or past the rip's own reach can still reach right across it, a strip of glove splitting the hole in two. Its
    # middle, or the middle of one of its sides, lies inside the rip: such a face goes too
    for what in TEARS[side]:
        if what.get("ragged") and np.any(what["grow"][tear - 1]):
            LP = left(P)
            cen = tear_depth(LP[F].mean(axis=1), side, tear, only=what)
            sides = np.stack([tear_depth((LP[F[:, k]] + LP[F[:, (k + 1) % 3]]) / 2, side, tear, only=what)
                              for k in range(3)], axis=1)
            # (only a face at the rip itself: its corners on the edge or just beside it, or a small one with a corner
            # past the rip's reach; the glove's big faces beyond the rip's end stay, else they cut a square notch)
            d = tear_depth(LP, side, tear, only=what)[F]
            long = np.max([np.linalg.norm(LP[F[:, k]] - LP[F[:, (k + 1) % 3]], axis=1) for k in range(3)], axis=0)
            at = ((d > -0.0015) | ((d < -0.5) & (long < 0.0035)[:, None])).all(axis=1)
            gone = gone | (at & ((cen > 0.0003) | (sides.max(axis=1) > 0.0006)))
    kept = Faces(f for f, g in zip(faces, gone) if not g)
    kept.regions = [r for r, g in zip(regs, gone) if not g]
    if rag_lip and gone.any():
        P = rip_lip(G, P, faces, gone, kept, weights, side, tear)
    if flaps and rounds and gone.any():
        return hang_flaps(G, P, faces, gone, kept, weights, side, tear, 5 if rounds > 1 else 3)
    if not lips or not gone.any():
        return P, kept, weights
    # the torn edge: the kept faces' edges that a removed face shared
    N = vertex_normals(P, faces)
    removed = {}
    toward = {}
    for f, g in zip(faces, gone):
        if g:
            c = P[list(f)].mean(axis=0)
            for k in range(3):
                removed[(f[k], f[(k + 1) % 3])] = True
                toward.setdefault(f[k], []).append(c)
    Lp = left(P)
    seed = 47 + (side == "right")
    # a thin edge standing just off the skin, and here and there one long flap lifting away
    # (no standing flaps: in game they read as shards)
    tall = np.full(len(Lp), 0.0005)
    lifted, backs = {}, {}

    def copy(i, where):
        G.append(where)
        weights.append(dict(weights[i]))
        return len(G) - 1

    def lift(i):
        if i not in lifted:
            away = P[i] - np.mean(toward[i], axis=0)
            away -= N[i] * (away @ N[i])
            away = away / max(np.linalg.norm(away), 1e-9)
            top = P[i] + N[i] * tall[i] + away * 0.45 * tall[i]
            # (its own points at the foot too, so that the glove's shading beside the rip is not bent by the lip)
            lifted[i] = (copy(i, P[i]), copy(i, top))
            backs[i] = (copy(i, P[i]), copy(i, top))
        return lifted[i]

    for (a, b, c), region in zip(list(kept), list(kept.regions)):
        for u, v in ((a, b), (b, c), (c, a)):
            if (v, u) in removed and u in toward and v in toward:
                (u0, u1), (v0, v1) = lift(u), lift(v)
                kept += [(v0, u0, u1), (v0, u1, v1)]                  # turned like the face that was torn away
                (ub, ub1), (vb, vb1) = backs[u], backs[v]
                kept += [(ub, vb, ub1), (vb, vb1, ub1)]            # and its underside
                kept.regions += [region] * 4
    return np.array(G), kept, weights


def rip_lip(G, P, faces, gone, kept, weights, side, tear):
    """The lifted, rolled lip along both edges of a rip that asks for one (TEARS lip, see RAGGED): the glove's last
    LIP_W before the edge lifted off the skin, and a rolled bead on the edge with a thin wall under it. Lifts points of
    G in place and adds the bead's points to G and its faces to kept (each on the picture where its edge point lay
    before it tore: kept.flat). Returns the points as an array."""
    rips = [w for w in TEARS[side] if w["kind"] == "rip" and w.get("lip") and np.any(w["grow"][tear - 1])]
    if not rips:
        return P
    what = rips[0]
    span, share = what["grow"][tear - 1]
    left = lambda X: FRAME.to_left(np.array(X), side)
    removed = {(f[k], f[(k + 1) % 3]) for f, g in zip(faces, gone) if g for k in range(3)}
    edges = []                                     # (u, v, the kept face's third point, its region)
    for (a, b, c), region in zip(list(kept), list(kept.regions)):
        for u, v, w in ((a, b, c), (b, c, a), (c, a, b)):
            if (v, u) in removed:
                edges.append((u, v, w, region))
    if not edges:
        return P
    on = sorted({e[0] for e in edges} | {e[1] for e in edges})
    near = tear_depth(left(P[on]), side, tear, only=what) > -0.004
    rim = {i for i, y in zip(on, near) if y}
    edges = [e for e in edges if e[0] in rim and e[1] in rim]
    if not edges:
        return P
    N = vertex_normals(P, faces)
    # into the hole at each edge point: across its edges, in the surface, away from the glove that is kept
    into = {}
    for u, v, w, _ in edges:
        t = unit(P[v] - P[u])
        m = (P[u] + P[v]) / 2 - P[w]
        for i in (u, v):
            x = m - t * (m @ t)
            x -= N[i] * (x @ N[i])
            into[i] = into.get(i, 0) + unit(x)
    rim = sorted(into)
    E0 = P[rim].copy()
    h = unit_rows(np.array([into[i] for i in rim]))
    n = N[rim]
    # each edge point's neighbours along the edge: the bead's direction and size are smoothed along it, or it twists
    # from point to point where the split faces leave the edge zigzagging (a chain of lumps)
    at = {i: q for q, i in enumerate(rim)}
    nb = [[q] for q in range(len(rim))]
    for u, v, w, _ in edges:
        nb[at[u]].append(at[v])
        nb[at[v]].append(at[u])
    def along(X, times=4):
        for _ in range(times):
            X = np.array([X[k].mean(axis=0) for k in nb])
        return X
    h = along(h)
    h = unit_rows(h - n * (h * n).sum(axis=1)[:, None])
    # how high each stretch lifts: more in some places than others, less while the rip is narrow, nothing at its ends
    Lr = left(E0)
    seed = 61 + (side == "right")
    ts, line = rip_line(what["face"])
    k = np.linalg.norm(Lr[:, None, :] - line[None, :, :], axis=2).argmin(axis=1)
    lo, hi = what["start"] * (1 - span), what["start"] + span * (1 - what["start"])
    p = np.clip((ts[k] - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    ends = np.clip(np.sin(math.pi * p) / 0.35, 0.0, 1.0)
    vary = 0.30 + 0.70 * smoothstep(0.30, 0.72, noise3(Lr, 0.007, seed))
    lift = LIP_LIFT * vary * ends * min(1.0, share / 0.75)
    R = LIP_R * (0.75 + 0.50 * noise3(Lr, 0.005, seed + 1)) * (0.55 + 0.45 * ends) * min(1.0, share / 0.75) ** 0.5
    lift, R = along(lift, 2), along(R, 2)
    flat = dict(kept.flat or {})
    # the glove's last LIP_W before the edge rises with it (its picture stays where it was)
    used = np.unique(np.array(list(kept), int).ravel())
    regs = regions_of(weights)
    used = used[np.array([regs[i] == "hand" for i in used])]
    # (by the distance to the edge itself, its lift taken along it: by the nearest edge point alone it rose in scallops)
    used = used[np.linalg.norm(P[used][:, None, :] - E0[None, :, :], axis=2).min(axis=1) < LIP_W + 0.003]
    su = np.array([at[u] for u, v, w, r in edges])
    sv = np.array([at[v] for u, v, w, r in edges])
    A, D = E0[su], E0[sv] - E0[su]
    X = P[used][:, None, :] - A[None, :, :]
    s = np.clip((X * D[None]).sum(-1) / np.maximum((D * D).sum(-1), 1e-12)[None], 0.0, 1.0)
    dist = np.linalg.norm(X - s[..., None] * D[None], axis=2)
    j = dist.argmin(axis=1)
    dd = dist[np.arange(len(used)), j]
    sj = s[np.arange(len(used)), j]
    rise = (lift[su[j]] * (1 - sj) + lift[sv[j]] * sj) * np.clip(1.0 - dd / LIP_W, 0.0, 1.0) ** 2
    for i, r in zip(used, rise):
        if r > 1e-6:
            flat.setdefault(int(i), P[i].copy())
            P[i] = P[i] + N[i] * r
            G[i] = P[i]
    # the bead, in the lifted surface's own slope at the edge: (x into the hole, z out of the surface), from its back
    # (sunk into the glove behind the edge) over its top and round its front to below the surface (the cut's wall),
    # and back in under the glove
    slope = 2.0 * lift / LIP_W
    hh = unit_rows(h + n * slope[:, None])
    nn = unit_rows(n - h * slope[:, None])
    prof = []
    for deg in (212, 150, 90, 30, -30, -95):
        a = math.radians(deg)
        prof.append((0.25 + math.cos(a), 0.5 + math.sin(a) * 1.0, deg))
    rows = {}
    for q, i in enumerate(rim):
        Ri = R[q]
        wall = max(LIP_WALL, 0.5 * Ri)
        pts = []
        for x, z, deg in prof:
            zz = z * Ri if z * Ri > -wall else -wall
            pts.append(P[i] + hh[q] * (x * Ri) + nn[q] * zz)
        pts.append(P[i] + hh[q] * (-1.6 * Ri) + nn[q] * (-wall))      # under the glove, out of sight from above
        idx = []
        for where in pts:
            G.append(where)
            weights.append(dict(weights[i]))
            flat[len(G) - 1] = E0[q]
            idx.append(len(G) - 1)
        rows[i] = idx
    P = np.array(G)
    # outward at each profile point: from the bead's middle, or down under it
    def outward(i, r):
        q = rim.index(i)
        c = P[i] + hh[q] * (0.25 * R[q]) + nn[q] * (0.5 * R[q])
        o = P[rows[i][r]] - c
        return unit(o) if r < len(prof) else -nn[q]
    for u, v, w, region in edges:
        a, b = rows[u], rows[v]
        for r in range(len(a) - 1):
            for f in ((a[r], b[r], b[r + 1]), (a[r], b[r + 1], a[r + 1])):
                c = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])
                if np.linalg.norm(c) < 1e-14:
                    continue
                # the file's faces turn so that cross(p1 - p0, p2 - p0) points into the surface
                if c @ outward(u, r) > 0:
                    f = f[::-1]
                kept.append(f)
                kept.regions.append(region)
    kept.flat = flat
    return P


def hang_flaps(G, P, faces, gone, kept, weights, side, tear, rows):
    """The torn glove with flaps of its material still hanging at the holes (TEARS): along a stretch of a hole's edge
    a tongue of rubber, joined to the glove there, reaching in over the hole and curling up off the hand, seen from
    both sides. Its picture is the glove's own where the piece lay before it tore. Returns points, faces, weights."""
    G = [np.array(p) for p in G]
    weights = list(weights)
    N = vertex_normals(P, faces)
    left = lambda X: FRAME.to_left(np.array(X), side)
    removed = {(f[k], f[(k + 1) % 3]) for f, g in zip(faces, gone) if g for k in range(3)}
    nxt, edge_region = {}, {}
    for (a, b, c), region in zip(list(kept), list(kept.regions)):
        for u, v in ((a, b), (b, c), (c, a)):
            if (v, u) in removed:
                nxt[u] = v
                edge_region[u] = region
    loops, seen = [], set()
    for start in sorted(nxt):
        if start in seen:
            continue
        loop = [start]
        seen.add(start)
        while nxt.get(loop[-1]) is not None and nxt[loop[-1]] not in seen:
            loop.append(nxt[loop[-1]])
            seen.add(loop[-1])
        if len(loop) >= 6:
            loops.append(loop)
    regs = regions_of(weights)
    flat = dict(kept.flat or {})          # (a rip's lip: its points' places on the glove before it tore, rip_lip)
    flaps = []
    for k, what in enumerate(TEARS[side]):
        g = what["grow"][tear - 1]
        if not np.any(g):
            continue
        for spec in what["flaps"]:
            flaps.append((k, what, g, spec))
    for number, (k, what, g, spec) in enumerate(flaps):
        # the hole this flap hangs at, and for each point of its edge how far along the flap's stretch it lies
        best = None
        scale = g[1] if what["kind"] == "rip" else g
        for loop in loops:
            idx = np.array(loop)
            Lp = left(P[idx])
            hand = sum(regs[i] == "hand" for i in loop) > len(loop) / 2
            if what["kind"] == "rip":
                if not any(regs[i] == "hand" for i in loop):
                    continue
                ts, line = rip_line(what["face"])
                span = g[0]
                lo = what["start"] * (1 - span)
                hi = what["start"] + span * (1 - what["start"])
                f0, f1 = max(spec[1], lo), min(spec[2], hi)
                if f1 - f0 < 0.08:
                    continue
                dist = np.linalg.norm(Lp[:, None, :] - line[None, :, :], axis=2)
                k_ = dist.argmin(axis=1)
                tan = line[np.minimum(k_ + 1, len(line) - 1)] - line[np.maximum(k_ - 1, 0)]
                which = np.sign(np.einsum("ij,ij->i", np.cross(tan, Lp - line[k_]), left(N[idx])))
                at = (ts[k_] - f0) / (f1 - f0)
                near = dist[np.arange(len(idx)), k_] < what["width"] * g[1] + 0.005
                pick = (which == spec[0]) & (at > 0) & (at < 1) & near
                # Projected points can switch sides of a tight bend for
                # a single sample. Keep that vertex in the attached base.
                pick |= near & np.roll(pick, 1) & np.roll(pick, -1)
            elif what["kind"] == "tip":
                name = what["finger"]
                if not any(regs[i] == name for i in loop):
                    continue
                u, _, _ = FRAME.wrap(name, Lp)
                at = ((u - spec[0] + 0.5) % 1.0 - 0.5) / spec[1] + 0.5
                pick = (at > 0) & (at < 1) & np.array([regs[i] == name for i in loop])
                pick &= tear_depth(Lp, side, tear, only=what) > -.003
            else:
                c, n, e = spot_anchor(what)
                d = Lp - c
                if np.median(np.linalg.norm(d, axis=1)) > what["half"] * g + 0.004:
                    continue
                dt = d - np.outer(d @ n, n)
                ang = np.degrees(np.arctan2(dt @ np.cross(n, e), dt @ e)) % 360.0
                at = (ang - spec[0]) / (spec[1] - spec[0])
                pick = (at > 0) & (at < 1)
            if what["kind"] == "rip":
                # Distances along the fitted line jump at high curvature.
                # Use the fraction across the hand as a stable second anchor.
                prog = (left(P[idx])-FRAME.wrist) @ FRAME.al
                loc = np.interp([f0,f1], ts, (line-FRAME.wrist)@FRAME.al)
                pick |= (which == spec[0]) & near & (prog > min(loc)) & (prog < max(loc))
            # A split can join a second opening. Choose the longest actual
            # continuous edge, never bridge separate holes or a seam.
            for first in np.flatnonzero(pick & ~np.roll(pick, 1)):
                path = []
                for j in range(len(loop)):
                    pos = (first + j) % len(loop)
                    i = loop[pos]
                    if not pick[pos] or (path and nxt[path[-1]] != i):
                        break
                    path.append(i)
                if len(path) < 3:
                    continue
                span = np.linalg.norm(P[path[-1]] - P[path[0]])
                if span > .0015 and (best is None or span > best[0]):
                    best = span, path
        if best is None:
            continue
        width, run = best
        reach, root, end = spec[-3] * min(scale, 1.0), math.radians(spec[-2]), math.radians(spec[-1])
        reach = min(reach, 1.1 * width)
        R = P[run]
        Nr = N[run].copy()
        # Smooth the frame along the edge to avoid spikes at individual
        # retriangulated points. Keep the actual root positions intact.
        for _ in range(4):
            Nr[1:-1] = unit_rows(Nr[:-2] + 2*Nr[1:-1] + Nr[2:])
        Nr = unit_rows(.65 * Nr + .35 * Nr.mean(axis=0))
        # into the hole, along the surface
        Q = left(R)
        f0 = tear_depth(Q, side, tear)
        g = np.stack([(tear_depth(Q + e * 0.0004, side, tear) - f0) / 0.0004 for e in np.eye(3)], axis=1)
        g = left(g)
        g -= Nr * (g * Nr).sum(axis=1)[:, None]
        # (where the tear's own slope says nothing, across the edge away from the kept glove)
        inward = np.cross(np.gradient(R, axis=0), Nr)
        flip = np.sign((inward * g).sum(axis=1).sum()) or 1.0
        inward = unit_rows(inward * flip)
        for _ in range(6):
            inward[1:-1] = unit_rows(0.25 * inward[:-2] + 0.5 * inward[1:-1] + 0.25 * inward[2:])
        if what["kind"] == "rip":
            # Aim the broad flap across the gap. Use the centre line to
            # avoid flipping the strip inside-out along a ragged boundary.
            closest = np.linalg.norm(Q[:, None] - line[None], axis=2).argmin(axis=1)
            across = left(line[closest] - Q)
            across -= Nr * (across * Nr).sum(axis=1)[:, None]
            inward = unit_rows(.7*unit(across.mean(axis=0)) + .3*unit_rows(across))
        else:
            inward = unit_rows(.45*inward + .55*unit(inward.mean(axis=0)))
        step = np.linalg.norm(np.diff(R, axis=0), axis=1)
        a = np.concatenate([[0.0], np.cumsum(step)]) / max(step.sum(), 1e-9)
        seed = 53 + 7 * k + (side == "right")
        wave = noise3(Q, 0.012, seed) - 0.5
        # a tongue: nothing at either end of its stretch, longest past the middle, its end uneven
        long = reach * np.clip(np.sin(math.pi * a), 0.0, 1.0) ** .48 * (.78 + .29*a) * (1.0 + .37*wave + .08*np.sin(11*a + seed))
        lift0 = root + 0.25 * wave + .08*np.sin(7*a+seed)
        lift1 = end + .55*np.sin(6*a + seed) + .55*wave
        if what["kind"] == "rip":
            lift1 += .22*np.sin(16*a + seed)
            lift0 += .17*np.cos(10*a + seed)
        if what["kind"] == "spot":
            lift1 += 1.3
        region = edge_region[run[len(run) // 2]]

        def sheet(under):
            grid = []
            for j, i in enumerate(run):
                col = []
                for r in range(rows + 1):
                    s = long[j] * r / rows
                    kappa = (lift1[j] - lift0[j]) / max(long[j], .25*reach)
                    if abs(kappa) < 1e-6:
                        x, z = s * math.cos(lift0[j]), s * math.sin(lift0[j])
                    else:
                        x = (math.sin(lift0[j] + kappa * s) - math.sin(lift0[j])) / kappa
                        z = (math.cos(lift0[j]) - math.cos(lift0[j] + kappa * s)) / kappa
                    where = R[j] + inward[j] * x + Nr[j] * z
                    if under:
                        # Thickness follows the roll, including the part
                        # bent back over the glove. The underside is visible.
                        angle = lift0[j] + kappa*s
                        where += .00013 * (math.sin(angle)*inward[j] - math.cos(angle)*Nr[j])
                    G.append(where)
                    weights.append(dict(weights[i]))
                    flat[len(G) - 1] = R[j] + inward[j] * s
                    col.append(len(G) - 1)
                grid.append(col)
            return grid

        top, under = sheet(False), sheet(True)
        # turned like the glove's own faces: checked against the first kept face on the edge
        outward = -np.cross(np.diff(R,axis=0), inward[1:]) * Nr[1:]
        outward = outward.sum()
        for grid, turn in ((top, outward > 0), (under, outward <= 0)):
            for j in range(len(run) - 1):
                for r in range(rows):
                    p00, p10, p01, p11 = grid[j][r], grid[j + 1][r], grid[j][r + 1], grid[j + 1][r + 1]
                    for f in ((p00, p10, p11), (p00, p11, p01)):
                        if np.linalg.norm(np.cross(G[f[1]] - G[f[0]], G[f[2]] - G[f[0]])) < 1e-12:
                            continue
                        kept.append(f if turn else f[::-1])
                        kept.regions.append(region)
    kept.flat = flat
    return np.array(G), kept, weights


def unit_rows(V):
    return V / np.maximum(np.linalg.norm(V, axis=1), 1e-12)[:, None]


# ---------------------------------------------------------------- where on the picture
class Frame:
    """The left hand's own axes, from the skeleton: al along (wrist to middle knuckle), n out of the palm, ac across
    toward the thumb. Right-hand points are mirrored onto the left first, so that both gloves share the picture."""

    def __init__(self):
        b = lambda name: PIV["left" + name]
        self.wrist = b("hand")
        self.al = unit(b("handmiddle1") - self.wrist)
        ac = b("handindex1") - b("handpinky1")
        self.ac = unit(ac - self.al * (ac @ self.al))
        n = np.cross(self.al, self.ac)
        # the fingers and thumb curl toward the palm
        self.n = n if (b("handmiddle3") + b("handthumb3") - 2 * self.wrist) @ n > 0 else -n
        self.axes = {"hand": (self.wrist, self.al)}
        for name in FINGERS:
            bones = REGION_BONES[name]
            a, z = b(bones[0]), b(bones[-1])
            self.axes[name] = (a, unit(z - a))
        # the webs between the fingers: between neighbouring knuckles, a little toward the fingers
        k = [b(x) for x in ("handindex1", "handmiddle1", "handring1", "handpinky1")]
        self.webs = [(p + q) / 2 + self.al * 0.012 for p, q in zip(k, k[1:])]
        self.webs.append(0.5 * (b("handthumb2") + b("handindex1")) + self.al * 0.004)
        self.knuckles = (b("handmiddle1") - self.wrist) @ self.al
        self.ranges = None

    @staticmethod
    def to_left(P, side):
        return P * np.array([-1.0, 1.0, 1.0]) if side == "right" else P

    @staticmethod
    def region_of(bones):
        """The region a point belongs to by its heaviest bone."""
        bone = max(bones, key=bones.get)
        bone = bone[4:] if bone.startswith("left") else bone[5:]
        for name, names in REGION_BONES.items():
            if bone in names:
                return name
        return "hand"

    def wrap(self, region, P):
        """u round the region's axis (0.5 the palm's side, 0 and 1 the back), t along it in metres, r off it."""
        a, d = self.axes[region]
        q = P - a
        t = q @ d
        off = q - np.outer(t, d)
        up = unit(self.n - d * (self.n @ d))
        side = np.cross(d, up)
        ang = np.arctan2(off @ side, off @ up)              # 0 on the palm's side
        u = (0.5 + ang / (2 * math.pi)) % 1.0
        return u, t, np.linalg.norm(off, axis=1)

    @staticmethod
    def box(region, side="left"):
        """The region's rectangle on the picture, in pixels: x0, y0, x1, y1 (y down), in its glove's half."""
        # (laid out on the round 58 picture's 512 grid and scaled, so that the model's UVs stay exactly as they were)
        scale = TEXTURE / 512.0
        return tuple(v * scale for v in Frame._box512(region, side))

    @staticmethod
    def _box512(region, side="left"):
        S, half, PAD = 512, 256, 4
        x = S if side == "right" else 0
        if region == "hand":
            return x + PAD, half + PAD, x + S - PAD, S - PAD
        k = FINGERS.index(region)
        w = S / len(FINGERS)
        return x + round(k * w) + PAD, PAD, x + round((k + 1) * w) - PAD, half - PAD

    def fit(self, P, regions):
        """How far along each region reaches, from the finest glove: the picture's v runs over it."""
        self.ranges = {}
        # the hand is wrapped round the middle of its own cross-section, not the wrist's pivot: fewer folds by the
        # ball of the thumb
        H = P[[i for i, r in enumerate(regions) if r == "hand"]]
        t = (H - self.wrist) @ self.al
        off = H[(t > 0) & (t < 0.07)].mean(axis=0) - self.wrist
        self.axes["hand"] = (self.wrist + off - self.al * (off @ self.al), self.al)
        # each fingertip: the middle of the finger's last centimetre
        self.tips = {}
        for name in FINGERS:
            a, d = self.axes[name]
            F = P[[i for i, r in enumerate(regions) if r == name]]
            t = (F - a) @ d
            self.tips[name] = F[t > t.max() - 0.010].mean(axis=0)
        for region in ("hand",) + FINGERS:
            idx = [i for i, r in enumerate(regions) if r == region]
            _, t, _ = self.wrap(region, P[idx])
            lo, hi = t.min(), t.max()
            m = 0.02 * (hi - lo)
            self.ranges[region] = (lo - m, hi + m)

    def face_uv(self, region, P, side="left"):
        """The three corners of one face on the picture (0..1, v down): the seam at the back is crossed by letting u
        run past 1, and a corner on the axis (a fingertip) takes the others' u."""
        u, t, r = self.wrap(region, P)
        if u.max() - u.min() > 0.5:
            u = np.where(u < 0.5, u + 1.0, u)
        pole = r < 0.25 * max(r.max(), 1e-6)
        if pole.any() and not pole.all():
            u = np.where(pole, u[~pole].mean(), u)
        # a face across the seam that would still reach past the region's box (coarse levels): held inside it,
        # or it would show the other glove's half of the picture
        u = np.clip(u, -0.04, 1.08)
        lo, hi = self.ranges[region]
        s = np.clip((t - lo) / (hi - lo), 0, 1)
        x0, y0, x1, y1 = self.box(region, side)
        # u runs from -0.04 to 1.08 across the box, so that faces over the seam stay inside it
        x = x0 + (x1 - x0) * (u + 0.04) / 1.12
        y = y1 - (y1 - y0) * s                             # the far end (fingertips, knuckles) at the top
        return x / (2 * TEXTURE), y / TEXTURE


FRAME = Frame()


def regions_of(weights):
    return [FRAME.region_of(w) for w in weights]


def face_regions(faces, regions):
    out = []
    for f in faces:
        rs = [regions[i] for i in f]
        out.append(max(sorted(set(rs)), key=lambda r: (rs.count(r), r != "hand")))
    return out


def fit_frame():
    if FRAME.ranges is None:
        FRAME.ranges = {}                       # (the gloves below are whole: no tearing needs the ranges yet)
        Gl, _, Wl, _ = glove(1.0, "left")
        Gr, _, Wr, _ = glove(1.0, "right")
        FRAME.fit(np.vstack([Gl, FRAME.to_left(Gr, "right")]), regions_of(Wl) + regions_of(Wr))


def shading_normals(points, faces):
    """Corner-angle weights resist long slivers along tears. Smooth small
    changes on the same sheet, preserving the turn of a lip or a fingertip."""
    f = np.asarray(faces, dtype=int)
    result = np.zeros_like(points)
    tri = points[f]
    normals = unit_rows(np.cross(tri[:, 2]-tri[:, 0], tri[:, 1]-tri[:, 0]))
    for i in range(3):
        u = unit_rows(tri[:, (i+1)%3] - tri[:, i])
        v = unit_rows(tri[:, (i+2)%3] - tri[:, i])
        angle = np.arccos(np.clip((u*v).sum(axis=1), -1, 1))
        np.add.at(result, f[:, i], normals * angle[:, None])
    result = unit_rows(result)
    a, b = f.ravel(), np.roll(f, 1, axis=1).ravel()
    # Average along the curved surface, never across a finger gap or
    # from one side of a turned tear to the other. The former threshold
    # rejected the very edges causing facets on broad thumb triangles.
    length = np.linalg.norm(points[a] - points[b], axis=1)
    agreement = (result[a]*result[b]).sum(axis=1)
    strength = smoothstep(.05, .78, agreement) / (1 + (length/.018)**2)
    for _ in range(2):
        blended = 6 * result
        np.add.at(blended, a, strength[:, None] * result[b])
        np.add.at(blended, b, strength[:, None] * result[a])
        result = unit_rows(blended)
    return result


def glove_visibility(side, tear, size=512, samples=64):
    """Short-range, cosine-weighted hemisphere visibility in the bind pose.
    Bake once per hand and tear, shared by all colours and stain levels.
    Requires scipy and embreex only at asset generation time.
    """
    from embreex.rtcore_scene import EmbreeScene
    from embreex.mesh_construction import TriangleMesh
    from scipy.ndimage import distance_transform_edt, gaussian_filter

    fit_frame()
    points, faces, weights, _ = glove(1., side, tear, smooth=True)
    normal = shading_normals(points, faces)
    uvpos = points.copy()
    for idx, anchor in (getattr(faces, "flat", None) or {}).items():
        uvpos[idx] = anchor
    uvpos = FRAME.to_left(uvpos, side)
    regions = getattr(faces, "regions", None) or face_regions(faces, regions_of(weights))
    # Rasterize from the exact UVs exported by level(). The two sides of
    # a curled flap share UVs. Prefer the outer face on overlaps.
    origin = np.zeros((size, size, 3), np.float32)
    surface = np.zeros_like(origin)
    filled = np.zeros((size, size), bool)
    for face, region in zip(faces, regions):
        ids = list(face)
        x, y = FRAME.face_uv(region, uvpos[ids], side)
        xy = np.stack([(2*x - int(side == "right"))*size, y*size], axis=1) - .5
        (ax, ay), (bx, by), (cx, cy) = xy
        det = (by-cy)*(ax-cx) + (cx-bx)*(ay-cy)
        if abs(det) < 1e-8:
            continue
        x0, y0 = np.maximum(0, np.ceil(xy.min(axis=0))).astype(int)
        x1, y1 = np.minimum(size-1, np.floor(xy.max(axis=0))).astype(int)
        if x1 < x0 or y1 < y0:
            continue
        yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
        u = ((by-cy)*(xx-cx) + (cx-bx)*(yy-cy))/det
        v = ((cy-ay)*(xx-cx) + (ax-cx)*(yy-cy))/det
        hit = (u >= 0) & (v >= 0) & (u+v <= 1) & ~filled[yy, xx]
        if not hit.any():
            continue
        uv = np.stack((u[hit], v[hit], 1-u[hit]-v[hit]), axis=1)
        idx = yy[hit], xx[hit]
        origin[idx] = uv @ points[ids]
        surface[idx] = uv @ normal[ids]
        filled[idx] = True

    # Trace against the actual raised lips, rolled cuff and loose strips.
    # Millimetres keep the ray bias well below the width of a crease.
    scene = EmbreeScene()
    mesh = TriangleMesh(scene, np.asarray(points*1000, dtype=np.float32), np.asarray(faces, np.int32))
    n = unit_rows(surface[filled])
    start = np.ascontiguousarray(1000*origin[filled] + .085*n, dtype=np.float32)
    basis = np.zeros_like(n)
    basis[:, 1] = 1
    basis[np.abs(n[:, 1]) > .9] = [1, 0, 0]
    tx = unit_rows(np.cross(n, basis))
    ty = np.cross(n, tx)
    ambient = np.zeros(len(n), np.float32)
    for i in range(samples):
        r2 = (i + .5) / samples
        phi = i * 2.399963229728653
        rays = n*math.sqrt(1-r2) + math.sqrt(r2)*(math.cos(phi)*tx + math.sin(phi)*ty)
        d = scene.run(start, np.ascontiguousarray(rays, dtype=np.float32), query="DISTANCE")
        # Ignore distant fingers. Their positions change in treatment poses.
        ambient += np.clip(1 - d/15., 0, 1)**2
    field = np.ones_like(filled, dtype=np.float32)
    # In the hand's own frame, broad wrap across each rounded strip of
    # nitrile. Keep both palm and back lit so the glove works inverted.
    # Use the actual surface including the cuff roll and loose flap edges.
    posed = FRAME.to_left(n, side)
    crown = posed @ unit(FRAME.n + .26 * FRAME.ac - .12 * FRAME.al)
    across = posed @ FRAME.ac
    # Keep a soft ridge along the taut surface over each knuckle. It is
    # independent of sun angle and follows the skinned vertices.
    pos = FRAME.to_left(origin[filled], side)
    ridge = np.zeros_like(crown)
    for name in FINGERS:
        for joint in REGION_BONES[name]:
            delta = pos - PIV["left" + joint]
            radius = .014 if joint.endswith("1") else .007
            ridge = np.maximum(ridge, np.exp(-np.sum(delta**2, axis=1) / radius**2))
    wrap = .66 + .21*crown**2 + .095*crown**12 - .035*across + .12*ridge

    # A broad satin reflection in glove space avoids coupling dry rubber
    # to the angular shadow hull. The secondary rim catches turned edges.
    strip = posed @ unit(FRAME.n - .31 * FRAME.ac + .14 * FRAME.al)
    rim = posed @ unit(FRAME.n + .79 * FRAME.ac + .19 * FRAME.al)
    # Soft elongated reflections on the stretched film. Follow each digit
    # back towards the wrist and let the band taper off between knuckles.
    bands = np.zeros_like(crown)
    for name in FINGERS:
        start, axis = FRAME.axes[name]
        q = pos - start
        along = q @ axis
        lateral = q @ unit(np.cross(axis, FRAME.n))
        digit = np.exp(-((lateral - .002) / .0032)**2 - ((along - .029) / .042)**4)
        if name != "thumb":
            tendon = unit(start - FRAME.wrist)
            dist = q @ unit(np.cross(tendon, FRAME.n))
            digit = np.maximum(digit, np.exp(-(dist / .005)**2 - ((q @ tendon + .009) / .027)**2))
        bands = np.maximum(bands, digit)
    satin = .51 * bands * np.abs(posed @ FRAME.n)**2 + .20 * strip**36 + .20 * rim**36
    field[filled] = ((np.clip(wrap, .62, 1) + satin) / 1.34) * (1 - .70 * ambient / samples)
    pad = distance_transform_edt(~filled, return_distances=False, return_indices=True)
    return gaussian_filter(field[tuple(pad)], 1.15)


def visibility_picture(visibility, creases):
    """Combine broad mesh contacts with high-resolution wrinkle shading."""
    w, h = creases.size
    contact = Image.fromarray(visibility).resize((w, h), Image.Resampling.BILINEAR)
    light = np.asarray(creases)[:, :, 0] * np.asarray(contact)
    return Image.fromarray(np.rint(np.clip(light, 103, 255)).astype(np.uint8)).convert("RGB")


def level(res, sides, texture, props, with_uv=True, tear=0):
    fit_frame()
    points, normals, faces, weights = [], [], [], {}
    camo = {}
    material = TEX_ROOT + "\\" + material_name(0, tear)
    for side in sides:
        G, F, W, _ = glove(res, side, tear, smooth=True)
        # Points on opposite sides of a thin fold may coincide. Welding
        # their normals cancels them and creates dark triangular patches.
        N = shading_normals(G, F)
        base = len(points)
        L = np.array(FRAME.to_left(G, side), float)
        for i, where in (getattr(F, "flat", None) or {}).items():
            L[i] = FRAME.to_left(where, side)
        # No bones or zero normals for points removed by the cuts.
        used = sorted({i for face in F for i in face})
        index = {i: base + k for k, i in enumerate(used)}
        for i in used:
            if not 0.999 < np.linalg.norm(N[i]) < 1.001:
                raise ValueError(f"Invalid normal on {side} tear {tear} LOD {res}, vertex {i}")
            points.append(tuple(G[i]))
            normals.append(tuple(-N[i]))         # the file keeps its normals pointing into the surface
            for bone, w in whole_255ths(W[i]).items():
                weights.setdefault(bone, {})[index[i]] = w
            camo[index[i]] = 1.0
        for f, region in zip(F, getattr(F, "regions", None) or face_regions(F, regions_of(W))):
            if with_uv:
                x, y = FRAME.face_uv(region, L[list(f)], side)
            vs = [(index[i], index[i], float(x[k]) if with_uv else 0.0, float(y[k]) if with_uv else 0.0)
                  for k, i in enumerate(f)]
            faces.append((vs, texture if with_uv else "", material if with_uv else ""))
    weights["camo"] = camo
    if with_uv:
        for k in range(PRELOAD):
            side = sides[k % len(sides)]
            wrist = PIV[side + "hand"]
            back = PIV[side + "forearmroll"]
            d = unit(wrist - back)
            # in the middle of the palm, carried by the hand: always inside the glove. (Until 2026-12-09 they lay
            # inside the forearm 3.5 cm behind the wrist, and on another uniform's arm one showed above the cuff.)
            c = wrist + d * (0.030 + 0.004 * k)
            u = unit(np.cross(d, [0.0, 1.0, 0.0]))
            v = unit(np.cross(d, u))
            tri = [c + u * PRELOAD_SIZE * 0.5, c - u * PRELOAD_SIZE * 0.5, c + v * PRELOAD_SIZE * 0.5]
            uv = [(0.25, 0.75), (0.25 + PRELOAD_UV, 0.75), (0.25, 0.75 + PRELOAD_UV)]
            base = len(points)
            sel = {}
            for i, q in enumerate(tri):
                points.append(tuple(q))
                normals.append(tuple(-v))
                weights.setdefault(side + "hand", {})[base + i] = 255
                sel[base + i] = 1.0
            weights["camo%d" % (k + 1)] = sel
            faces.append(([(base + i, base + i, uv[i][0], uv[i][1]) for i in range(3)], texture, material))
    return dict(res=res, points=points, normals=normals, faces=faces, weights=weights, props=props)


def model(tear=0):
    tex = TEX_ROOT + r"\exam_glove_blue_0_co.paa"
    both = ("left", "right")
    levels = [level(res, both, tex, VISUAL_PROPS, tear=tear) for res in VISUAL]
    levels.append(level(VIEW_PILOT, both, tex, VISUAL_PROPS, tear=tear))
    # The uniform already casts a skinned hand shadow. A second near-coincident
    # volume clips through bent fingers, especially with the ViewPilot rig.
    levels.append(dict(res=1e13, points=[], normals=[], faces=[], weights={}, props={"autocenter": "0"}))
    return levels


def rim_distance(G, side):
    """Each point's distance in metres past the glove's edge (the sample's skin ring it ends on), along the arm toward
    the elbow: negative on the hand side, 0 at the edge, the wall, bead and skirt past it. For the glove just built
    (whole, tear 0)."""
    info = glove.last
    wrist = PIV[side + "hand"]
    d = unit(wrist - PIV[side + "forearmroll"])
    G = np.asarray(G, float)
    back = (G - wrist) @ -d
    ring = info["ring"]
    ref = unit(np.cross(d, [0.0, 1.0, 0.0]))
    ref2 = np.cross(d, ref)
    ang = lambda Q: np.arctan2((Q - wrist) @ ref2, (Q - wrist) @ ref)
    ra = ang(G[ring])
    order = np.argsort(ra)
    e = back - np.interp(ang(G), ra[order], back[ring][order], period=2 * math.pi)
    n = len(ring)
    for k, (s_, _) in enumerate(info["prof"]):
        e[info["nskin"] + k * n: info["nskin"] + (k + 1) * n] = s_
    return e


# Round 61 (2026-12-13): the bake drew the whole glove's faces only, but since round 60 the closest levels are rounded:
# their faces are split, and each half of a face across the back's seam (u 0 and 1 of the hand and fingers) or round a
# fingertip's pole picks its own side of the picture. On the back of the hand toward the wrist, and on the fingers,
# such halves read pixels the bake never drew, filled from the nearest drawn pixel a ring at a time: straight streaks
# and nested steps, in the normal map most of all, which showed as a stepped, maze-like pattern wherever the
# highlight crossed them (fix61). Now the bake also draws, into any pixel still empty, the faces of every level drawn
# close up, whole and torn, the way level() lays them on the picture.
BAKE_SEEN = True
_SEEN = {}


def seen_meshes(side):
    """[(points on the left hand's frame, faces, outward normals, distance past the edge, regions)] for every rounded
    level of the whole and the torn gloves (SMOOTH_LEVELS, all six torn stages), as level() puts them on the picture."""
    if not BAKE_SEEN:
        return []
    if side in _SEEN:
        return _SEEN[side]
    out = []
    shift, NOISE_SHIFT[0] = NOISE_SHIFT[0], np.zeros(3)      # built exactly as model() builds them
    for res in SMOOTH_LEVELS:
        whole = None
        for tear in range(TEAR_STAGES):
            G, F, W, _ = glove(res, side, tear, smooth=True)
            if tear == 0:
                rim = rim_distance(G, side)
            L = np.array(FRAME.to_left(G, side), float)
            for i, where in (getattr(F, "flat", None) or {}).items():
                L[i] = FRAME.to_left(where, side)
            if tear == 0:
                whole = (L, rim)
            else:
                # a torn glove's points take the distance of the whole glove's nearest point (most are the same points)
                rim = np.zeros(len(L))
                for a in range(0, len(L), 512):
                    d = ((L[a:a + 512, None, :] - whole[0][None, :, :]) ** 2).sum(-1)
                    rim[a:a + 512] = whole[1][d.argmin(1)]
            N = vertex_normals(L, F) * (-1.0 if side == "right" else 1.0)
            regions = getattr(F, "regions", None) or face_regions(F, regions_of(W))
            out.append((L, [tuple(f) for f in F], N, rim, regions))
    NOISE_SHIFT[0] = shift
    _SEEN[side] = out
    return out


def bake(side, S=None):
    """Each pixel of one glove's half of the picture (S pixels square, TEXTURE by default): where on the glove it lies
    (on the left hand's frame), the outward normal there and its region, from the finest level; pixels between the
    regions take their nearest neighbour's. Also (bake.extra) the picture's own directions on the glove (dP/dx,
    dP/dy, for the normal map) and the distance past the edge (rim_distance)."""
    fit_frame()
    G, F, W, _ = glove(1.0, side)
    rim = rim_distance(G, side)
    G = FRAME.to_left(G, side)
    N = vertex_normals(G, F) * (-1.0 if side == "right" else 1.0)
    regs = regions_of(W)
    S = S or TEXTURE
    xoff = S if side == "right" else 0
    pos = np.zeros((S, S, 3))
    nrm = np.zeros((S, S, 3))
    tx = np.zeros((S, S, 3))
    ty = np.zeros((S, S, 3))
    rd = np.zeros((S, S))
    reg = np.full((S, S), -1, int)
    names = ("hand",) + FINGERS
    # the faces of the glove as the bake has always drawn it (whole, not rounded) first; then, only into pixels still
    # empty, the faces of every level the game draws close up (rounded, whole and torn: round 61, see seen_meshes)
    painted = np.zeros((S, S), bool)
    for G_, F_, N_, rim_, regions_ in [(G, F, N, rim, face_regions(F, regs))] + seen_meshes(side):
        for f, region in zip(F_, regions_):
            f = list(f)
            x, y = FRAME.face_uv(region, G_[f], side)
            xy = np.stack([x * 2 * S - xoff, y * S], axis=1) - 0.5
            M = np.array([xy[1] - xy[0], xy[2] - xy[0]]).T
            if abs(np.linalg.det(M)) > 1e-12:
                dP = np.array([G_[f[1]] - G_[f[0]], G_[f[2]] - G_[f[0]]]).T @ np.linalg.inv(M)   # columns: dP/dx, dP/dy
            else:
                dP = np.zeros((3, 2))
            x0, y0 = np.floor(xy.min(axis=0)).astype(int)
            x1, y1 = np.ceil(xy.max(axis=0)).astype(int)
            (ax, ay), (bx, by), (cx, cy) = xy
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            ys, xs = np.mgrid[max(0, y0):min(S, y1 + 1), max(0, x0):min(S, x1 + 1)]
            l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
            l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
            l3 = 1 - l1 - l2
            m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02) & ~painted[ys, xs]
            if not m.any():
                continue
            L = np.stack([l1[m], l2[m], l3[m]], axis=1)
            pos[ys[m], xs[m]] = L @ G_[f]
            nrm[ys[m], xs[m]] = L @ N_[f]
            tx[ys[m], xs[m]] = dP[:, 0]
            ty[ys[m], xs[m]] = dP[:, 1]
            rd[ys[m], xs[m]] = L @ rim_[f]
            reg[ys[m], xs[m]] = names.index(region)
        painted = reg >= 0
    # Extend the nearest valid UV samples in a single pass. This avoids
    # directional streaks on the padded boundaries of curved fingers.
    from scipy.ndimage import distance_transform_edt
    gaps = reg < 0
    nearest = distance_transform_edt(gaps, return_distances=False, return_indices=True)
    source = tuple(nearest[:, gaps])
    for channel in (pos, nrm, tx, ty, rd, reg):
        channel[gaps] = channel[source]
    nrm /= np.maximum(np.linalg.norm(nrm, axis=2), 1e-9)[..., None]
    bake.extra = dict(tx=tx, ty=ty, rim=rd)
    return pos, nrm, reg, G, N, regs


NOISE_SHIFT = [np.zeros(3)]     # moved for the right glove, so that its folds and blood are its own


def noise3(P, scale, seed):
    """Smooth value noise in space, 0..1, features about scale metres across."""
    q = (np.asarray(P, float) + NOISE_SHIFT[0]) / scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    mask = (1 << 31) - 1

    def h(dx, dy, dz):
        v = ((i[..., 0] + dx) * 73856093) ^ ((i[..., 1] + dy) * 19349663) ^ ((i[..., 2] + dz) * 83492791) ^ (seed * 2654435)
        v &= mask
        v = ((v ^ (v >> 13)) * 1274126177) & mask
        return ((v ^ (v >> 16)) & 0xFFFF) / 65535.0

    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * \
                    (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * h(dx, dy, dz)
    return out


def blood_reach(pos, nrm, finger):
    """How readily blood lies at each place, 0..1: the palm, both sides of the fingers and the webs between them;
    the back of the hand hardly; fading out toward the cuff (2026-12-06, mavis)."""
    palm = nrm @ FRAME.n                                     # 1 facing out of the palm, -1 the back of the hand
    along = (pos - FRAME.wrist) @ FRAME.al
    # how far onto the fingers: past the line of the knuckles, or out along the thumb
    a, d = FRAME.axes["thumb"]
    rag = 0.016 * (noise3(pos, 0.007, 8) - 0.5)
    fingers = np.maximum(smoothstep(FRAME.knuckles - 0.012, FRAME.knuckles + 0.010, along + rag),
                         smoothstep(-0.012, 0.010, (pos - a) @ d) * finger)
    back = 0.08 + 0.82 * smoothstep(-0.15, 0.55, palm)
    w = back + (0.84 + 0.08 * palm - back) * fingers
    # the fingertips meet the wound first
    tip = np.zeros(palm.shape)
    for name in FINGERS:
        a, d = FRAME.axes[name]
        lo, hi = FRAME.ranges[name]
        tip = np.maximum(tip, smoothstep(lo + 0.55 * (hi - lo), hi, (pos - a) @ d) *
                         (np.linalg.norm((pos - a) - np.multiply.outer((pos - a) @ d, d), axis=-1) < 0.016))
    w = w + 0.16 * tip * fingers
    web = np.zeros(palm.shape)
    for p in FRAME.webs:
        web = np.maximum(web, np.exp(-(np.linalg.norm(pos - p, axis=-1) / 0.011) ** 2))
    w = np.maximum(w, 0.95 * web)
    # away from the cuff: nothing past the wrist's crease, the heel of the hand a little
    # (never a straight line round the wrist: long tongues and bays)
    ragged = along + 0.014 * (noise3(pos, 0.006, 9) - 0.5) + 0.034 * (noise3(pos, 0.020, 19) - 0.5)
    return np.clip(w * smoothstep(-0.036, 0.008, ragged), 0, 1.2)


def blood_masks(pos, nrm, reg, G, N, regs, seed=17):
    """Blood at stages 1..3 (each holds the last): how much of the glove it hides (0..1), how thick it lies, and how
    much of it is older and drying darker. Built the way it gets onto a real glove (2026-12-06, mavis's photos, and
    "the blood needs to be WAY more convincing"):
      - fingertips dipped in it, wet all round, with a ragged tide line;
      - a wet film over the palm and the fingers' pads, wiped thin in long streaks so the glove shows through;
      - round it a thin pink wash that dried with a darker rim;
      - drops and spatter beyond, most of it on the palm."""
    rng = np.random.default_rng(seed)
    reach = blood_reach(pos, nrm, reg > 0)
    palm = nrm @ FRAME.n
    along = (pos - FRAME.wrist) @ FRAME.al
    across = (pos - FRAME.wrist) @ FRAME.ac
    # wiping runs along the hand: noise drawn out long that way
    long_p = pos - np.multiply.outer(along, FRAME.al) * 0.86
    wipe = 0.6 * noise3(long_p, 0.0022, 6) + 0.4 * noise3(long_p, 0.0009, 16)
    n = 0.72 * noise3(pos, 0.034, 3) + 0.20 * noise3(pos, 0.011, 5) + 0.08 * noise3(pos, 0.0035, 4)
    # the backs of the fingers take it in patches, never a clean line across the knuckles
    field = reach * (0.55 + 0.45 * n) * (1.0 - smoothstep(0.1, -0.5, palm) * (0.15 + 0.5 * noise3(pos, 0.016, 45)))
    vreach = blood_reach(G, N, np.array([r != "hand" for r in regs])) + 0.03
    vreach = vreach ** 1.5
    valong = (G - FRAME.wrist) @ FRAME.al
    vpalm = (np.array([r == "hand" for r in regs]) * np.clip(N @ FRAME.n - 0.35, 0.0, None)
             * (valong > 0.006) * (valong < FRAME.knuckles + 0.006) + 1e-9)
    # each finger's own length along its axis, 0 at the tip, growing toward the hand
    from_tip = np.full(reg.shape, 1.0)
    for k, name in enumerate(FINGERS):
        a, d = FRAME.axes[name]
        end = (FRAME.tips[name] - a) @ d + 0.005
        from_tip = np.where(reg == k + 1, end - (pos - a) @ d, from_tip)
    # a dip wets the pad; it reaches less far up the back of the finger, and unevenly
    side_of = 0.35 + 0.65 * smoothstep(-0.5, 0.3, palm) + 0.25 * (noise3(pos, 0.008, 44) - 0.5)
    order = list(rng.permutation(len(FINGERS)))
    dips = np.zeros(len(FINGERS))
    masks, thick = [], []
    drops = np.zeros(reg.shape)
    drags = np.zeros(reg.shape)
    # 2026-12-07, mavis: "add blood around the meat of the palm under the thumb, blood that wraps more circumferentially
    # around the index and middle finger and have a few finger shaped "pinch" looking blood stains around the cuffs to
    # make it look like we tried to pull the cuff up to adjust" (stages 2 and 3 only: the first stage stays as it is)
    flat_al, flat_ac = along, across
    thenar = (np.exp(-(((flat_al - 0.030) / 0.020) ** 2 + ((flat_ac - 0.026) / 0.017) ** 2))
              * smoothstep(-0.1, 0.3, palm) * (reg == 0))
    wrapped = np.zeros(reg.shape)
    for name, reach_back in (("index", 0.034), ("middle", 0.030)):
        k = FINGERS.index(name) + 1
        line = reach_back + 0.006 * (noise3(pos, 0.006, 140 + k) - 0.5) + 0.003 * (noise3(pos, 0.0018, 150 + k) - 0.5)
        wrapped = np.maximum(wrapped, (reg == k) * smoothstep(line + 0.0015, line - 0.0015, from_tip))
    # pinches at the cuff: the other hand's thumb and finger pads, pressed on the rubber near the rim and dragged a
    # little toward it, each an oval with a darker edge where it dried, a fainter middle
    pinch = np.zeros(reg.shape)
    pinch_rim = np.zeros(reg.shape)
    galong = (G - FRAME.wrist) @ FRAME.al
    rim_at = galong.min()
    gq = G - FRAME.wrist
    gang = np.degrees(np.arctan2(gq @ FRAME.ac, gq @ FRAME.n)) % 360.0
    # one grab is a thumb on one side and the index and middle pads on the other, side by side and not level; the
    # second stage has one grab, the last a second one elsewhere round the cuff
    pinches = []
    for stage_from, ang, up in ((2, 20, 0.020), (3, 250, 0.017)):
        for off, rise, size in ((0, 0.0, 1.15), (162, 0.003, 0.95), (198, -0.002, 0.90)):
            want = (ang + off) % 360.0
            dist_ = np.abs((gang - want + 180.0) % 360.0 - 180.0) + 400.0 * np.abs(galong - (rim_at + up + rise))
            pinches.append((stage_from, int(dist_.argmin()), size))
    for stage, (cut, count, fingers, dip, ndrag) in enumerate(
            ((0.80, 14, 2, 0.010, 0), (0.700, 46, 5, 0.020, 0), (0.610, 80, 5, 0.030, 0)), start=1):
        # dipped fingertips
        for k in order[:fingers]:
            dips[k] = max(dips[k], dip * (0.55 + 0.6 * rng.random()))
        tide = np.zeros(reg.shape)
        bead = np.zeros(reg.shape)
        for k in range(len(FINGERS)):
            if dips[k] > 0:
                line = dips[k] + 0.0045 * (noise3(pos, 0.0045, 50 + k) - 0.5) + 0.0015 * (noise3(pos, 0.0012, 60 + k) - 0.5)
                off = from_tip - line * side_of
                tide = np.maximum(tide, (reg == k + 1) * smoothstep(0.0004, -0.0004, off))
                # where the smear ends the blood stands a little thicker and darker, in places
                bead = np.maximum(bead, (reg == k + 1) * np.exp(-((off + 0.0006) / 0.0009) ** 2)
                                  * smoothstep(0.42, 0.62, noise3(pos, 0.0035, 90 + k)))
        # drops and spatter: round, a few larger
        for i in rng.choice(len(G), count, p=vreach / vreach.sum()):
            r = 0.0004 + rng.random() ** 3 * (0.0016 + 0.0009 * stage)
            dist = np.linalg.norm(pos - G[i], axis=2)
            drops = np.maximum(drops, smoothstep(r, r * 0.85, dist) * (nrm @ N[i] > 0.3))
        # spatter on the palm (2026-12-07, mavis: "the palms should have more of the splatters instead of the odd
        # lines"): blots with uneven edges, each with a spray of small drops thrown out to one side of it
        for i in rng.choice(len(G), (9, 20, 34)[stage - 1], p=vpalm / vpalm.sum()):
            r = 0.0007 + rng.random() ** 2.2 * (0.0020 + 0.0007 * stage)
            t1 = unit(np.cross(N[i], FRAME.al))
            t2 = np.cross(N[i], t1)
            c = G[i] + (t1 * (rng.random() - 0.5) + t2 * (rng.random() - 0.5)) * 0.008
            facing = nrm @ N[i] > 0.3
            dist = np.linalg.norm(pos - c, axis=2) * (1.0 + 0.5 * (noise3(pos, 0.0016, 75) - 0.5))
            wet = 0.60 + 0.40 * rng.random()                        # some thin, the glove showing through
            drops = np.maximum(drops, wet * smoothstep(r, r * 0.8, dist) * facing)
            way = rng.random() * 2 * math.pi
            for _ in range(int(2 + 6 * rng.random())):
                ang = way + 0.9 * (rng.random() - 0.5)
                far = r * (1.6 + 4.5 * rng.random() ** 1.5)
                small = r * (0.12 + 0.30 * rng.random()) * (1.0 - 0.08 * far / r)
                cc = c + (t1 * math.cos(ang) + t2 * math.sin(ang)) * far
                dist = np.linalg.norm(pos - cc, axis=2)
                drops = np.maximum(drops, wet * smoothstep(small, small * 0.75, dist) * facing)
        # (fingers dragged across the palm in fine parallel lines: no longer drawn, they read as odd lines)
        for _ in range(ndrag):
            c_al = FRAME.knuckles * (0.25 + 0.55 * rng.random())
            c_ac = 0.030 * (rng.random() - 0.5)
            turn = 0.5 * (rng.random() - 0.5)
            length, width = 0.016 + 0.022 * rng.random(), 0.0035 + 0.0035 * rng.random()
            x = (along - c_al) * math.cos(turn) + (across - c_ac) * math.sin(turn)
            y = -(along - c_al) * math.sin(turn) + (across - c_ac) * math.cos(turn)
            body = smoothstep(length, length * 0.45, np.abs(x)) * smoothstep(width, width * 0.7, np.abs(y))
            lines = smoothstep(0.25, 0.60, noise3(np.stack([y / 0.0009 + 3 * noise3(pos, 0.01, 71), x / 0.020, 0 * x + stage], axis=-1), 1.0, 70))
            fade = 0.55 + 0.45 * smoothstep(-length, length, x)
            drags = np.maximum(drags, body * lines * fade * (palm > 0.25) * (reg == 0))
        film = field - cut
        if stage >= 2:
            more = (0.0, 0.0, 0.28, 0.44)[stage]
            film = np.maximum(film, field + more * thenar * (0.75 + 0.5 * noise3(pos, 0.010, 131)) - cut)
            film = np.maximum(film, (0.10 + 0.08 * (stage - 2)) * wrapped * (0.6 + 0.8 * noise3(pos, 0.006, 132)))
            for stage_from, i, size in pinches:
                if stage < stage_from:
                    continue
                c, cn = G[i], N[i]
                d = pos - c
                da = d @ FRAME.al
                dc = np.linalg.norm(d - np.multiply.outer(da, FRAME.al), axis=-1)
                # a pad's oval, smeared a little toward the rim (lower along), its edge uneven
                e = np.sqrt((np.maximum(da, da * 0.6) / (0.0068 * size)) ** 2 + (dc / (0.0050 * size)) ** 2)
                e = e * (1.0 + 0.30 * (noise3(pos, 0.0022, 160 + i % 11) - 0.5))
                face = (nrm @ cn) > 0.3
                # the pad touched unevenly: patches of contact, not a stamped oval
                touch = smoothstep(0.12, 0.38, noise3(pos, 0.0030, 175 + i % 13))
                inside = smoothstep(1.0, 0.80, e) * face
                pinch = np.maximum(pinch, inside * (0.35 + 0.65 * touch) * (0.55 + 0.30 * noise3(pos, 0.0009, 170)))
                pinch_rim = np.maximum(pinch_rim, face * np.exp(-((e - 0.92) / 0.08) ** 2) * 0.75 * (0.4 + 0.6 * touch))
        solid = np.maximum(smoothstep(0.0, 0.006, film), tide)
        # the film is wiped thin in streaks; thick where it pooled
        wiped = smoothstep(0.50, 0.72, wipe) * (1.0 - 0.8 * smoothstep(0.05, 0.30, film))
        # a smear on a glove is a thin film the glove shows through, mottled, with small bare gaps; only where it
        # pooled or beaded at an edge is it dense (2026-12-06, mavis's photo of blood on a real glove)
        mottle = 0.55 * noise3(pos, 0.0030, 31) + 0.45 * noise3(pos, 0.0011, 32)
        gaps = smoothstep(0.30, 0.20, noise3(pos, 0.0060, 33)) * (1.0 - smoothstep(0.10, 0.30, film))
        pooled = smoothstep(0.16, 0.40, film) * (0.5 + 0.5 * noise3(pos, 0.012, 27))
        # the later stages carry more blood (2026-12-07, mavis: "by the word saturated, i mean volume of blood"): the
        # film denser and less wiped, fewer bare gaps, still mottled
        heavy = (stage - 1) / 2.0
        cover = solid * np.clip(0.50 + 0.14 * heavy + 0.42 * mottle - 0.30 * (1 - 0.4 * heavy) * wiped + 0.45 * pooled,
                                0.0, 0.97) * (1.0 - (0.60 - 0.25 * heavy) * gaps)
        cover = np.maximum(cover, 0.97 * bead)
        # the wash round it, and the darker rim where it dried
        stain = smoothstep(-0.085, -0.070, film) * (0.06 + 0.20 * noise3(pos, 0.009, 21) ** 1.5)
        rim = np.exp(-((film + 0.078) / 0.004) ** 2) * 0.45 * smoothstep(0.3, 0.6, noise3(pos, 0.010, 22))
        # the later stages are the first one carried on (2026-12-06, mavis: "the first tier of blood stains are the
        # best looking and i want you to continue that pattern instead of just making the gloves pure red"): more of
        # the same thin washes with their dried rims, laid one beyond the other, more dipped tips, smears and drops;
        # the glove still shows between and through them, the wet film stays in patches
        for more in range(1, stage):
            out = 0.078 + 0.062 * more
            patchy = smoothstep(0.30, 0.55, noise3(pos, 0.013, 80 + more))
            stain = np.maximum(stain, smoothstep(-out - 0.007, -out + 0.008, film) * patchy
                               * (0.07 + 0.24 * noise3(pos, 0.009, 21 + 3 * more) ** 1.5))
            rim = np.maximum(rim, np.exp(-((film + out) / 0.004) ** 2) * 0.42 * patchy
                             * smoothstep(0.3, 0.6, noise3(pos, 0.010, 22 + 3 * more)))
        alpha = np.maximum.reduce([cover, np.maximum(stain, rim) * (reach > 0.05) * (palm > 0.2), 0.85 * drags, 0.96 * drops,
                                   pinch, pinch_rim])
        depth = np.maximum.reduce([np.clip(film / 0.55, 0, 1) * (0.4 + 0.6 * noise3(pos, 0.012, 27)) * (1 - 0.6 * wiped),
                                   tide * (0.10 + 0.35 * noise3(pos, 0.006, 28)), drops * 0.7,
                                   0.35 * drags, 0.95 * bead, 0.25 * pinch, 0.55 * pinch_rim])
        masks.append(np.clip(alpha, 0, 1))
        thick.append(np.clip(depth, 0, 1))
    dried = [np.zeros(reg.shape)] + [m * (0.5 + 0.5 * noise3(pos, 0.008, 7)) for m in masks[:-1]]
    return masks, dried, thick


_BAKED = {}


def baked():
    """Both gloves' halves side by side."""
    if not _BAKED:
        halves = []
        for side in ("left", "right"):
            NOISE_SHIFT[0] = np.zeros(3) if side == "left" else np.array([0.371, -0.213, 0.529])
            halves.append(bake_half(side))
        NOISE_SHIFT[0] = np.zeros(3)
        for key in halves[0]:
            if isinstance(halves[0][key], list):
                _BAKED[key] = [np.concatenate([a, b], axis=1) for a, b in zip(halves[0][key], halves[1][key])]
            else:
                _BAKED[key] = np.concatenate([halves[0][key], halves[1][key]], axis=1)
    return _BAKED


def deposits(pos, masks, depth, back, joints, seed):
    """Build six successive transfers in hand coordinates, continuous across UV seams."""
    q = pos - FRAME.wrist
    y, x = q @ FRAME.al, q @ FRAME.ac
    rng = np.random.default_rng(seed)
    large = noise3(pos, .008, seed) - .5
    grit = noise3(pos, .0014, seed + 1) - .5
    islands = smoothstep(.46, .69, noise3(pos, .0032, seed + 2) + .33 * grit)
    # Streaks where another glove touched and pulled away, then a different
    # direction of transfer over the first. Keep gaps between the finger marks.
    angle = rng.uniform(-.7, .7)
    amounts, age, density = [], [], []
    coverage, pool = np.zeros_like(y), np.zeros_like(y)
    for i in range(6):
        earlier = coverage
        k = i // 2
        fraction = 1 if i % 2 else smoothstep(-.22, .18, large + .32 * grit)
        swipe = np.zeros_like(y)
        if i:
            a = angle + rng.uniform(-1.5, 1.5)
            dx = x - rng.uniform(-.027, .027)
            dy = y - (.10 - .013*i + rng.uniform(-.020, .020))
            along = dx * math.sin(a) + dy * math.cos(a)
            across = dx * math.cos(a) - dy * math.sin(a) + .007 * large
            streak = noise3(np.stack([across, .065*along, .12*(q @ FRAME.n)], -1), .0011, seed+i)
            # Broken contact edges, round satellites and darker tide lines.
            # Evaluate in metres so a droplet keeps its size across UV islands.
            speck = noise3(pos, .00068, seed+100+i)
            mottling = noise3(pos, .0045, seed+10+i)
            lobes = noise3(pos, .010, seed+20+i)
            for j in range(1 + (i >= 4)):
                w = rng.uniform(.009, .019)
                r = np.hypot((across - j*.014)/w, (along+.009*j)/rng.uniform(.021,.041))
                edge = r + .8*large + .52*grit + .29*(streak-.5) + .72*(lobes-.5) + .23*(speck-.5)
                rim = np.exp(-((edge-.89)/.12)**2)
                body = smoothstep(1.03, .78, edge) * smoothstep(.13, .53, .56*mottling+.24*speck+.20*streak)
                halo = smoothstep(1.35, .84, edge) * (.1 + .23*lobes)
                trail = smoothstep(1.5,.74,r) * smoothstep(.59,.78,.41*streak+.59*mottling)
                swipe = np.maximum(swipe, np.maximum.reduce([.72*rim, body, halo, trail]))
            for j in range(12):
                ox, oy = rng.normal(0,.019), rng.normal(0,.026)
                radius = .00045 + rng.random()**2 * .0025
                d = np.hypot(across-ox, (along-oy)*.92)
                swipe = np.maximum(swipe, smoothstep(1.12, .84, d/radius) * (.68 + .32*speck))
            swipe *= (.52 + .48*back) * smoothstep(-.025, .008, y)
        fresh = np.maximum(masks[k]*fraction, swipe)
        coverage = np.maximum(earlier, fresh)
        # Coagulated pools gather in creases and at intersections. Break the
        # edges with small clots and keep the fresh film brighter in the gaps.
        crossing = earlier * swipe
        pool = np.maximum(pool, np.maximum(depth[k]*fraction, .39*swipe+.45*crossing))
        clot = coverage * (.19 + .48*pool + .28*joints + .28*crossing) * islands
        amounts.append(coverage.astype('f'))
        density.append(np.clip(.82*pool + clot + .24*large + .13*grit, 0, 1).astype('f'))
        age.append(np.clip(earlier*(.45 + .32*large) + clot - .44*swipe, 0, 1).astype('f'))
    return amounts, age, density


def bake_half(side):
    out = {}
    if True:
        pos, nrm, reg, G, N, regs = bake(side)
        masks, dried, thick = blood_masks(pos, nrm, reg, G, N, regs, seed=17 if side == "left" else 29)
        # the rubber: a fine grain, a few creases round the cuff, a little shade in the webs
        along = (pos - FRAME.wrist) @ FRAME.al
        cuff = smoothstep(-0.006, -0.050, along)
        crease = np.sin(along / 0.0042 * math.pi + 6 * noise3(pos, 0.008, 12)) ** 8 * cuff
        webs = np.zeros(reg.shape)
        for p in FRAME.webs:
            webs = np.maximum(webs, np.exp(-(np.linalg.norm(pos - p, axis=2) / 0.007) ** 2))
        # creases over the finger joints, and the rubber pulled a little tighter over the knuckles
        joints = np.zeros(reg.shape)
        for name in FINGERS:
            bones = REGION_BONES[name]
            a, d = FRAME.axes[name]
            for bone in bones[1:]:
                j = PIV["left" + bone]
                t = (pos - j) @ d
                near = np.linalg.norm(pos - j, axis=2) < 0.016
                joints = np.maximum(joints, near * np.exp(-(t / 0.0018) ** 2) * (0.5 + 0.5 * noise3(pos, 0.003, 13)))
        folds = fold_height(pos, along, webs)
        # the color carries no grain or painted folds any more (round 59: they read as blotches up close); only
        # how the film lies: lighter where it is stretched thin, darker where it gathers and at the rolled bead
        stretch, gather = film(pos, nrm, reg, bake.extra["rim"])
        tips = grip_zone(pos, reg)
        back = smoothstep(0.05, 0.65, -(nrm @ FRAME.n))        # facing out of the back of the hand and the fingers
        masks, dried, thick = deposits(pos, masks, thick, back, joints, 417 if side == "left" else 931)
        out.update(masks=masks, dried=dried, thick=thick, stretch=stretch, gather=gather, tips=tips, back=back, pos=pos,
                   reg=reg, joints=joints, height=0.45 * folds - 0.15 * crease)
    return out


# ---------------------------------------------------------------- round 59: how real nitrile lies on a hand
def finger_frame(pos, reg):
    """For every pixel on a finger: t along its finger's axis (metres from the first bone's pivot), how far round
    toward the palm it faces (palm 1 .. back -1), and the finger's index (-1 on the hand)."""
    t = np.zeros(reg.shape)
    palm = np.zeros(reg.shape)
    for k, name in enumerate(FINGERS):
        m = reg == k + 1
        if not m.any():
            continue
        u, tt, _ = FRAME.wrap(name, pos[m])
        t[m] = tt
        palm[m] = np.cos(2 * math.pi * (u - 0.5))
    return t, palm


def grip_zone(pos, reg):
    """The textured grip of a nitrile glove: the last 25 mm or so of every finger and the thumb, all round, strongest
    on the pads; faded out over a few millimetres."""
    t, palm = finger_frame(pos, reg)
    z = np.zeros(reg.shape)
    for k, name in enumerate(FINGERS):
        m = reg == k + 1
        if not m.any():
            continue
        lo, hi = FRAME.ranges[name]
        reach = 0.022 if name == "thumb" else 0.026
        z[m] = smoothstep(hi - reach - 0.004, hi - reach + 0.003, t[m]) * (0.65 + 0.35 * smoothstep(-0.4, 0.6, palm[m]))
    return z


def film(pos, nrm, reg, rim):
    """stretch 0..1 (film pulled thin: knuckles, fingertips and pads, the ball of the thumb) and gather 0..1 (thicker:
    the webs, the wrist just before the edge, and most of all the rolled bead, several layers thick). All smooth."""
    t, palm = finger_frame(pos, reg)
    back = -(nrm @ FRAME.n)
    stretch = np.zeros(reg.shape)
    for name in ("index", "middle", "ring", "pinky"):
        j = PIV["left" + REGION_BONES[name][0]]
        stretch = np.maximum(stretch, np.exp(-(np.linalg.norm(pos - j, axis=-1) / 0.011) ** 2)
                             * smoothstep(0.0, 0.6, back))
    for k, name in enumerate(FINGERS):
        m = reg == k + 1
        if not m.any():
            continue
        a, d = FRAME.axes[name]
        lo, hi = FRAME.ranges[name]
        s = np.zeros(m.sum())
        for bone in REGION_BONES[name][1:]:        # the knuckles of the finger, on its back
            tj = (PIV["left" + bone] - a) @ d
            s = np.maximum(s, 0.7 * np.exp(-((t[m] - tj) / 0.0045) ** 2) * smoothstep(0.0, 0.7, -palm[m]))
        # the pad and the very tip
        s = np.maximum(s, 0.8 * smoothstep(hi - 0.020, hi - 0.008, t[m]) * smoothstep(-0.1, 0.7, palm[m]))
        s = np.maximum(s, 0.6 * smoothstep(hi - 0.006, hi, t[m]))
        stretch[m] = np.maximum(stretch[m], s)
    # the ball of the thumb, on the palm
    thenar = 0.55 * PIV["lefthandthumb1"] + 0.45 * FRAME.wrist if "lefthandthumb1" in PIV else \
        0.5 * (PIV["lefthandthumb2"] + FRAME.wrist)
    stretch = np.maximum(stretch, 0.7 * np.exp(-(np.linalg.norm(pos - thenar, axis=-1) / 0.017) ** 2)
                         * smoothstep(0.1, 0.7, nrm @ FRAME.n) * (reg == 0))
    gather = np.zeros(reg.shape)
    for k, p in enumerate(FRAME.webs):
        gather = np.maximum(gather, 0.35 * np.exp(-(np.linalg.norm(pos - p, axis=-1) / 0.0065) ** 2))
    gather = np.maximum(gather, 0.30 * smoothstep(-0.008, -0.001, rim))
    bead = smoothstep(EXTEND - 0.0004, EXTEND + 0.0003, rim)
    gather = np.maximum(gather, bead)
    return np.clip(stretch, 0, 1), np.clip(gather, 0, 1)


def worley_domes(P, cell, seed):
    """Little rounded pebbles (0..1 high) on a jittered grid in space, about cell metres apart."""
    q = np.asarray(P, float) / cell
    i = np.floor(q).astype(np.int64)
    best = np.full(q.shape[:-1], 9.0)
    mask = (1 << 31) - 1
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz])
                v = (c[..., 0] * 73856093) ^ (c[..., 1] * 19349663) ^ (c[..., 2] * 83492791) ^ (seed * 2654435)
                jit = []
                for k in range(3):
                    v = ((v & mask) * 1103515245 + 12345 + k * 977) & mask
                    jit.append(((v >> 8) & 0xFFFF) / 65535.0)
                f = c + np.stack(jit, axis=-1) * 0.8 + 0.1 - q
                best = np.minimum(best, np.einsum("...k,...k->...", f, f))
    r = np.sqrt(best) / 0.62
    return np.clip(1.0 - r * r, 0.0, 1.0) ** 1.5


RELIEF = 0.74                   # how strongly the whole fine relief stands (1: as tuned offline in round 59)


def nitrile_height(P, ctx, grain=True):
    """The fine relief of the film, metres (negative: a crease). ctx holds the slow per-pixel masks (taken at the
    pixel's own place); everything fine is computed from P, so it can be differentiated in space."""
    reg = ctx["reg"]
    h = np.zeros(len(P))
    if grain:
        h += RELIEF * (11e-6 * (2 * noise3(P, 0.0007, 101) - 1) + 4e-6 * (2 * noise3(P, 0.0003, 102) - 1))
    # the textured grip on the fingertips: a fine pebbling
    g = ctx["tips"]
    if (g > 0).any():
        m = g > 0
        h[m] += RELIEF * (55e-6 * g[m] * (worley_domes(P[m], 0.0007, 7) - 0.35) + 8e-6 * g[m] * (2 * noise3(P[m], 0.00035, 103) - 1))
    # fine transverse creases over each finger joint: on the back short ones where the film wrinkles as the joint
    # straightens, on the palm the flexion creases where it bunches
    for k, name in enumerate(FINGERS):
        m = reg == k + 1
        if not m.any():
            continue
        a, d = FRAME.axes[name]
        Pm = P[m]
        t = (Pm - a) @ d
        palm = ctx["palm"][m]
        # wavy, arched a little round the finger, unevenly spaced, broken into short lines of their own lengths
        warp = (0.0005 * (2 * noise3(Pm, 0.0035, 110 + k) - 1) + 0.00025 * (2 * noise3(Pm, 0.0016, 115 + k) - 1)
                + 0.0007 * palm)
        hm = np.zeros(len(Pm))
        for j, bone in enumerate(REGION_BONES[name]):
            tj = (PIV["left" + bone] - a) @ d
            if j == 0 and name != "thumb":
                continue                                   # the knuckle itself is on the hand
            tt = t - tj + warp
            sp = 0.0011 + 0.0005 * noise3(Pm, 0.005, 117 + j)
            kk = np.clip(np.round(tt / sp), -3, 3)
            dist = tt - kk * sp
            line = noise3(Pm + kk[:, None] * 0.0137, 0.0030, 120 + k)
            env = np.exp(-(tt / 0.0032) ** 2)
            backside = smoothstep(-0.1, 0.6, -palm) * smoothstep(0.38, 0.70, line)
            front = smoothstep(0.2, 0.7, palm) * (np.abs(kk) <= 1) * smoothstep(0.2, 0.5, line)
            width = 0.00020 + 0.00010 * noise3(Pm, 0.004, 125 + j)
            hm -= RELIEF * (65e-6 * backside + 75e-6 * front) * env * np.exp(-(dist / width) ** 2)
        h[m] += hm
    # the fans of fine creases at the webs: the thumb's larger, the fingers' small
    for k, w in enumerate(FRAME.webs):
        q = P - w
        x, y, z = q @ FRAME.al, q @ FRAME.ac, q @ FRAME.n
        r = np.sqrt(x * x + y * y)
        R = 0.015 if k == 4 else 0.0065
        env = smoothstep(0.0015, 0.0035, r) * smoothstep(R, 0.45 * R, r) * np.exp(-(z / 0.012) ** 2)
        live = env > 1e-3
        if not live.any():
            continue
        th = np.arctan2(y[live], x[live]) + 0.10 * (2 * noise3(P[live], 0.004, 130 + k) - 1)
        step = math.radians(8.0 if k == 4 else 11.0)
        kk = np.round(th / step)
        dist = r[live] * (th - kk * step)
        line = smoothstep(0.30, 0.65, noise3(np.stack([kk, kk * 0.37, np.full_like(kk, k)], 1) * 3.1, 1.0, 140))
        h[live] -= RELIEF * 55e-6 * env[live] * line * np.exp(-(dist / 0.00020) ** 2)
    # the fine gathers round the wrist, just before the bead: thin creases that wander round the arm, lean and end
    rim = ctx["rim"]
    band = smoothstep(-0.010, -0.004, rim) * (1.0 - smoothstep(EXTEND - 0.0006, EXTEND, rim))
    live = band > 1e-3
    if live.any():
        Pl = P[live]
        along = (Pl - FRAME.wrist) @ FRAME.al
        acr = Pl @ FRAME.ac
        q1 = Pl + np.multiply.outer(along * 5.0 + 0.55 * acr, FRAME.al)
        q2 = Pl + np.multiply.outer(along * 8.0 - 0.9 * acr + 0.5 * (Pl @ FRAME.n), FRAME.al)
        c1 = (1.0 - np.abs(2 * noise3(q1, 0.011, 36) - 1)) ** 5
        c2 = (1.0 - np.abs(2 * noise3(q2, 0.008, 37) - 1)) ** 6
        strength = 0.35 + 0.65 * noise3(Pl, 0.012, 39)
        h[live] -= RELIEF * band[live] * strength * (75e-6 * c1 + 45e-6 * c2) * CUFF_CREASES
    # faint lines along the hand over the knuckles, where the film is pulled tight
    kn = ctx["knuckle"]
    live = kn > 1e-3
    if live.any():
        Pl = P[live]
        acr = Pl @ FRAME.ac + 0.0003 * (2 * noise3(Pl, 0.004, 150) - 1)
        sp = 0.0012
        dist = acr - np.round(acr / sp) * sp
        h[live] -= RELIEF * 22e-6 * kn[live] * smoothstep(0.3, 0.7, noise3(Pl, 0.0035, 151)) * np.exp(-(dist / 0.00020) ** 2)
    return h


def nitrile_normals(side):
    """The normal map's half for one glove (NTEXTURE square): the slope of nitrile_height along the picture's own
    directions on the glove, by central differences in space, so it runs on across every seam."""
    NOISE_SHIFT[0] = np.zeros(3) if side == "left" else np.array([0.371, -0.213, 0.529])
    pos, nrm, reg, G, N, regs = bake(side, NTEXTURE)
    ex = bake.extra
    tx = ex["tx"] / np.maximum(np.linalg.norm(ex["tx"], axis=-1), 1e-12)[..., None]
    ty = ex["ty"] / np.maximum(np.linalg.norm(ex["ty"], axis=-1), 1e-12)[..., None]
    _, palm = finger_frame(pos, reg)
    stretch, _ = film(pos, nrm, reg, ex["rim"])
    knuckle = np.zeros(reg.shape)
    back = -(nrm @ FRAME.n)
    for name in ("index", "middle", "ring", "pinky"):
        j = PIV["left" + REGION_BONES[name][0]]
        knuckle = np.maximum(knuckle, np.exp(-(np.linalg.norm(pos - j, axis=-1) / 0.012) ** 2) * smoothstep(0.1, 0.6, back))
    ctx_all = dict(reg=reg, palm=palm, tips=grip_zone(pos, reg), rim=ex["rim"], knuckle=knuckle)
    S = NTEXTURE
    out = np.zeros((S, S, 3))
    occl = np.ones((S, S))
    e = 0.00005
    for r0 in range(0, S, 128):
        sl = slice(r0, min(S, r0 + 128))
        ctx = {k: v[sl].reshape(-1) for k, v in ctx_all.items()}
        P = pos[sl].reshape(-1, 3)
        TX = tx[sl].reshape(-1, 3)
        TY = ty[sl].reshape(-1, 3)
        sx = (nitrile_height(P + TX * e, ctx) - nitrile_height(P - TX * e, ctx)) / (2 * e)
        sy = (nitrile_height(P + TY * e, ctx) - nitrile_height(P - TY * e, ctx)) / (2 * e)
        # Roll off extreme slopes from narrow creases without flattening
        # the fine grain across the rest of the nitrile.
        slope = np.sqrt(1 + (sx*sx + sy*sy) / .36**2)
        n = np.stack([-sx/slope, sy/slope, np.ones_like(sx)], axis=1)     # x right, y up in the picture (as before round 59)
        out[sl] = (n / np.linalg.norm(n, axis=1)[:, None]).reshape(-1, S, 3)
        # Fine creases only. Mesh visibility handles finger webs and curled edges.
        h0 = nitrile_height(P, ctx, grain=False)
        occl[sl] = (1.0 - 0.21 * np.clip(-h0 / (70e-6 * RELIEF), 0, 1)).reshape(-1, S)
    NOISE_SHIFT[0] = np.zeros(3)
    nitrile_normals.occlusion = occl
    return out


def ridges(P, scale, seed, sharp=6.0):
    """Thin creases: lines where smooth noise crosses its middle."""
    return (1.0 - np.abs(2.0 * noise3(P, scale, seed) - 1.0)) ** sharp


def fold_height(pos, along, webs):
    """The folds of thin nitrile, 0..1 high: bunched rings round the cuff, long soft creases over the palm and back
    pulled toward the webs and the ball of the thumb, finer ones along the fingers (2026-12-06, mavis: "add some
    slight texturing as well to show the folds in the gloves")."""
    cuff = smoothstep(-0.004, -0.050, along)      # no line where the wrinkles begin: they grow up the arm
    warp = 5.0 * noise3(pos, 0.012, 31)
    bunch = (0.5 + 0.5 * np.sin(along / 0.0045 * math.pi + warp)) ** 2 * (0.4 + 0.6 * noise3(pos, 0.008, 32))
    hand = smoothstep(-0.030, -0.005, along)
    stretched = pos + np.multiply.outer(pos @ FRAME.ac, FRAME.al) * 0.8 + 0.004 * noise3(pos, 0.01, 35)[..., None]
    palm = 0.8 * ridges(stretched, 0.020, 33, 3.0) + 0.45 * ridges(stretched, 0.009, 34, 4.0)
    # taut and smooth over most of the hand; the creases gather at the knuckles, the webs and the wrist (in-game
    # check 2026-12-06: folds everywhere read as crumpled foil)
    knuckle = np.exp(-((along - FRAME.knuckles) / 0.011) ** 2)
    # round the wrist the rubber gathers in many thin creases that wander, lean, run into each other and end (mavis's
    # photo 2026-12-09: "add more small folds like this on the wrist"); even rings read as ribbing in game (rounds
    # 39-40), so these are lines of noise drawn out round the arm, two sizes, sheared two ways, over the faint rings
    q = pos + np.multiply.outer(along * 5.0 + 0.55 * (pos @ FRAME.ac), FRAME.al)
    q2 = pos + np.multiply.outer(along * 8.0 - 0.9 * (pos @ FRAME.ac) + 0.5 * (pos @ FRAME.n), FRAME.al)
    gather = (0.9 * ridges(q, 0.016, 36, 5.0) + 0.6 * ridges(q2, 0.011, 37, 6.0)
              + 0.35 * ridges(q + 0.003, 0.007, 38, 7.0)) * (0.35 + 0.65 * noise3(pos, 0.014, 39))
    wrist_band = smoothstep(0.012, -0.006, along) * (0.55 + 0.45 * smoothstep(-0.050, -0.020, along))
    return (0.12 * cuff * bunch + CUFF_CREASES * wrist_band * np.clip(gather, 0, 1.4)
            + hand * (0.06 + 0.55 * webs + 0.40 * knuckle) * palm)


def blur(a, r):
    out = np.zeros_like(a)
    n = 0
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out += np.roll(a, (dy, dx), axis=(0, 1))
            n += 1
    return out / n


def normal_map(h, strength=0.6):
    """A normal map (the game's _nohq: x right, y up in the picture) from a height field on the picture."""
    gy, gx = np.gradient(blur(h, 1))
    n = np.stack([-gx * strength * TEXTURE / 64, gy * strength * TEXTURE / 64, np.ones_like(h)], axis=2)
    n /= np.linalg.norm(n, axis=2)[..., None]
    return Image.fromarray(np.uint8(np.clip((n * 0.5 + 0.5) * 255, 0, 255)))




def nitrile_color(rgb):
    """The clean glove: one even color. DXT1 keeps only 5-6 bits a channel, so any broad tint across the hand breaks
    into contour blotches (round 59 in game: the knuckle and pad tints showed as rings and bands); the only tint kept
    is the rolled bead's darker rim and a faint gather at the webs and the wrist, with a fine dither under DXT. The
    rest of how the film lies is in the normal map and the ambient shadow map."""
    b = baked()
    c = np.array(rgb, float)[None, None, :]
    ga = b["gather"][..., None]
    gray = c.mean(axis=-1, keepdims=True)
    col = (gray + (c - gray) * (1.0 + 0.10 * ga)) * (1.0 - 0.10 * ga)
    dither = (noise3(b["pos"], 0.00025, 61) - 0.5)[..., None] * 1.2
    return np.clip(col + dither, 0, 255)


def picture(rgb, stage):
    b = baked()
    base = nitrile_color(rgb)
    sc = TEXTURE // 512                 # the blood's pixel radii were set on the 512 picture
    if stage:
        a = b["masks"][stage - 1][..., None]
        th = b["thick"][stage - 1][..., None]
        old = b["dried"][stage - 1][..., None]
        # it pools darker in the folds and the joints' creases
        h = b["height"]
        pool = np.clip((blur(h, 3 * sc) - h) * 5.0, 0, 1)[..., None]
        th = np.clip(th + 0.5 * pool * (a > 0.5), 0, 1)
        # it runs into the creases over the finger joints and stands there, dark lines round the finger
        crease = (b["joints"] * smoothstep(0.12, 0.35, blur(b["masks"][stage - 1], 3 * sc)))[..., None]
        a = np.maximum(a, 0.95 * smoothstep(0.35, 0.75, crease))
        th = np.clip(th + 0.9 * crease, 0, 1)
        thin = np.array((116, 10, 7), float)
        deep = np.array((30, 1, 4), float)
        dried = np.array((45, 6, 4), float)
        a = np.clip(1.21 * a, 0, 1)
        col = thin * (1 - th) + deep * th
        col = col * (1 - 0.43 * old) + dried * 0.43 * old
        base = base * (1 - a) + col * a
    return Image.fromarray(np.uint8(np.clip(base, 0, 255)))


# the sheen (round 60, 2026-12-13: round 59's was barely there in sun, the glove read flat and painted). Real nitrile
# shows a soft, broad, clearly visible highlight that slides over the knuckles and the backs of the fingers as the hand
# moves, and a brighter rim toward grazing angles; never chrome (round 21: specular 0.90 at power 90 made a white sheet
# of the sky-facing palm). The material sets the clean glove's shine (SHEEN, on the palm) and how broad it is
# (SHEEN_POWER, on the palm); the _smdi map shares them out over the glove: the back of the hand and the knuckles, where
# the film is pulled smooth and tight, the shiniest, the textured fingertips the most matte.
SHEEN = 0.000                  # dry rubber has no shadow-sensitive glint
SHEEN_POWER = 42               # its specularPower (the palm's highlight: power 21, a broad satin lobe)
SHEEN_MAP = 0.5                # the palm's share in the _smdi map, green and blue
SHEEN_BACK = 0.35              # how much more the back of the hand shines than the palm (share of SHEEN_MAP)
SHEEN_KNUCKLES = 0.15          # and the knuckles, where the film is pulled tight, on top of that (round 60: 0.30,
                               # near glossy in the direct-pressure close-up)
# The fresnel curve scales the shine by the angle it is seen at: round 59's fresnel(1.4,0.3) leaves 4 % of it facing the
# eye and all of it at grazing angles, so any shine strong enough to show facing the sun went white at the grazing
# edges (round 60 launch 1: a white sheet on the sky-facing edge of the hand at every stronger setting). A flatter
# curve (more of it facing the eye) with less shine overall gives a highlight that shows over the knuckles and only a
# brighter rim at the edges.
# Round 61 (fix61): round 60's fresnel(1.4,1.4) at 0.07 still turned the sun-facing edge of the hand a broad near-white
# band in afternoon sun. A flatter curve again (about three quarters of the shine already facing the eye) with the
# specular cut to keep the same shine facing the eye: launch fix61 tried (1.4,2.6) at 0.033 and (1.4,4.0) at 0.025;
# the second kept the satin highlight over the knuckles and backs of the fingers and gave the calmest edge.
FRESNEL = "#(ai,32,128,1)fresnel(1.4,6.0)"
WET_SPEC = 0.12                # direct highlights confined to wet deposits
WET_FRESNEL = "#(ai,32,128,1)fresnel(1.4,0.3)"   # and its fresnel (the approved look)


def specular(stage):
    """The _smdi map for a stage: red 1, green how strongly it shines, blue how tight the highlight, each a share of
    the material's specular and specularPower. Nitrile has a broad satin sheen; wet blood shines hard, drying blood
    less."""
    b = baked()
    knuckles = b["stretch"] * b["back"]
    spec = SHEEN_MAP * (1 + SHEEN_BACK * b["back"] + SHEEN_KNUCKLES * knuckles) * (1 - 0.40 * b["tips"])
    gloss = SHEEN_MAP * (1 + 0.15 * b["back"] + 0.15 * knuckles) * (1 - 0.30 * b["tips"])
    if stage:
        # wet blood is glossy (mavis's photo): the bloodied stages' material shines with WET_SPEC and WET_POWER, so the
        # nitrile's share of the map is scaled back to the clean glove's sheen; any blood at all is wet, thin or thick
        # (round 21 in game: at 0.90 with power 90 the palm turned to a silver, chrome-like sheet under the sky and
        # the thin washes flashed too. Wet blood keeps its red and shows small sharp glints: a tight highlight
        # (power WET_POWER), tinted red by the material, and only where the film is real, not on the washes)
        m = smoothstep(0.30, 0.70, b["masks"][stage - 1])
        old = b["dried"][stage - 1]
        spec = spec * (SHEEN / WET_SPEC) * (1 - m) + m * (0.83 - 0.51 * old - 0.21 * b["thick"][stage - 1])
        gloss = gloss * (SHEEN_POWER / WET_POWER) * (1 - m) + m * (0.94 - 0.54 * old)
    img = np.stack([np.ones_like(spec), spec, gloss], axis=2)
    return Image.fromarray(np.uint8(np.clip(img * 255, 0, 255)))


def normal_picture():
    """Both gloves' halves of the normal map, NTEXTURE high (round 59: grain, grip, fine creases; see
    nitrile_normals)."""
    left = nitrile_normals("left")
    occl = [nitrile_normals.occlusion]
    n = np.concatenate([left, nitrile_normals("right")], axis=1)
    occl.append(nitrile_normals.occlusion)
    a = np.concatenate(occl, axis=1)
    normal_picture.occlusion = Image.fromarray(np.uint8(np.clip(np.round(np.stack([a] * 3, -1) * 255), 0, 255)))
    return Image.fromarray(np.uint8(np.clip(np.round((n * 0.5 + 0.5) * 255), 0, 255)))


def icon(rgb):
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = tuple(rgb) + (255,)
    edge = tuple(int(x * 0.6) for x in rgb) + (255,)
    # a flat glove: palm, four fingers, thumb, cuff
    d.rounded_rectangle((38, 52, 92, 104), 10, fill=c, outline=edge, width=2)
    for x, top in ((40, 18), (53, 10), (66, 13), (79, 24)):
        d.rounded_rectangle((x, top, x + 12, 66), 6, fill=c, outline=edge, width=2)
    d.polygon(((38, 74), (16, 52), (22, 44), (44, 64)), fill=c, outline=edge)
    d.rectangle((42, 100, 88, 122), fill=c, outline=edge, width=2)
    d.line((42, 104, 88, 104), fill=edge, width=2)
    return img


FORCED_DIFFUSE = 0.0           # avoid a second shadow-sensitive diffuse term


def rvmat(stage=0, forced=None, shader="Super", sheen=None, power=None, fresnel=None, tear=0):
    """Thin nitrile: the fine relief's normal map, its shine from the stage's _smdi map (wet blood shines), and (Super)
    a fresnel sheen toward grazing angles."""
    forced = FORCED_DIFFUSE if forced is None else forced
    sheen = SHEEN if sheen is None else sheen
    power = SHEEN_POWER if power is None else power
    fresnel = (FRESNEL if not stage else WET_FRESNEL) if fresnel is None else fresnel
    spec = ("%.3f, %.3f, %.3f" % (sheen, sheen, sheen) if not stage
            else "%.2f, %.2f, %.2f" % (WET_SPEC, WET_SPEC * 0.55, WET_SPEC * 0.50))
    stage_ = lambda k, tex: """class Stage%d {
    texture = "%s";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
""" % (k, tex)
    # A uniform's coarse shadow hull crosses the glove on bent hands.
    # Only wet deposits use direct light. The film gets
    # its volume from the occluded, wrap-shaded ambient term.
    head = """ambient[] = {2.78, 2.78, 2.78, 1};
diffuse[] = {0, 0, 0, 1};
forcedDiffuse[] = {%s, %s, %s, 0};
emmisive[] = {0, 0, 0, 1};
specular[] = {%s, 1};
specularPower = %d;
""" % (forced, forced, forced, spec, WET_POWER if stage else power)
    nohq = "acme_gloves\\data\\exam_glove_nohq.paa"
    smdi = "acme_gloves\\data\\exam_glove_%d_smdi.paa" % stage
    if shader != "Super":
        return head + 'PixelShaderID = "NormalMapSpecularDIMap";\nVertexShaderID = "NormalMap";\n' + \
            stage_(1, nohq) + stage_(2, smdi) + 'class StageTI {\n    texture = "a3\\data_f\\default_ti_ca.paa";\n};\n'
    return (head + 'PixelShaderID = "Super";\nVertexShaderID = "Super";\n' + stage_(1, nohq)
            + stage_(2, "#(argb,8,8,3)color(0.5,0.5,0.5,0.5,DT)") + stage_(3, "#(argb,8,8,3)color(0,0,0,0,MC)")
            + stage_(4, TEX_ROOT + "\\" + ambient_name(tear) + ".paa") + stage_(5, smdi)
            + 'class Stage6 {\n    texture = "%s";\n    uvSource = "none";\n};\n' % fresnel
            + 'class Stage7 {\n    texture = "a3\\data_f\\env_land_co.paa";\n    useWorldEnvMap = "true";\n    uvSource = "none";\n};\n'
            + 'class StageTI {\n    texture = "a3\\data_f\\default_ti_ca.paa";\n};\n')


def imagetopaa():
    """Arma 3 Tools' ImageToPAA: it writes a _nohq as a real normal map (DXT5, swizzled, normal-map mipmaps), which
    hemtt does not."""
    exe = os.environ.get("IMAGETOPAA") or r"F:\Program Files (x86)\Steam\steamapps\common\Arma 3 Tools\ImageToPAA\ImageToPAA.exe"
    return exe if Path(exe).is_file() else None


def hemtt():
    exe = os.environ.get("HEMTT") or shutil.which("hemtt")
    if not exe:
        sys.exit("hemtt is needed to write the pictures (set HEMTT=path)")
    return exe


def write_pictures():
    data = OUT / "data"
    (data / "ui").mkdir(parents=True, exist_ok=True)
    exe = hemtt()
    for old in (list(data.glob("exam_glove_*.paa")) + list(data.glob("exam_glove*.rvmat"))
                + list((data / "ui").glob("exam_gloves_*_ca.paa"))):
        old.unlink()
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        jobs = []
        for name, _, rgb in COLORS:
            for stage in range(STAGES):
                png = temp / ("exam_glove_%s_%d_co.png" % (name, stage))
                picture(rgb, stage).save(png)
                jobs.append((png, data / png.with_suffix(".paa").name))
            png = temp / ("exam_gloves_%s_ca.png" % name)
            icon(rgb).save(png)
            jobs.append((png, data / "ui" / png.with_suffix(".paa").name))
        for png, paa in jobs:
            made = png.with_suffix(".paa")      # hemtt will not write over a file: convert here, then copy
            subprocess.run([exe, "utils", "paa", "convert", str(png), str(made)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            shutil.copyfile(made, paa)
    normal = normal_picture()
    fields = (np.concatenate([glove_visibility(side, tear) for side in ("left", "right")], axis=1)
              for tear in range(TEAR_STAGES))
    write_relief(normal, normal_picture.occlusion, fields)
    write_materials()


def write_relief(normal, creases, fields):
    data = OUT / "data"
    exe = hemtt()
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        png = temp / "exam_glove_nohq.png"
        normal.save(png)
        if imagetopaa():
            subprocess.run([imagetopaa(), str(png), str(png.with_suffix(".paa"))], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        else:
            subprocess.run([exe, "utils", "paa", "convert", str(png), str(png.with_suffix(".paa"))], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        shutil.copyfile(png.with_suffix(".paa"), data / png.with_suffix(".paa").name)
        for tear, field in enumerate(fields):
            png = temp / (ambient_name(tear) + ".png")
            visibility_picture(field, creases).save(png)
            subprocess.run([exe, "utils", "paa", "convert", str(png), str(png.with_suffix(".paa"))], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            shutil.copyfile(png.with_suffix(".paa"), data / png.with_suffix(".paa").name)


def write_materials():
    """The _smdi maps and the materials (all that round 60's sheen changes), the other pictures left as they are."""
    data = OUT / "data"
    exe = hemtt()
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        for stage in range(STAGES):
            png = temp / ("exam_glove_%d_smdi.png" % stage)
            specular(stage).save(png)
            subprocess.run([exe, "utils", "paa", "convert", str(png), str(png.with_suffix(".paa"))], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            shutil.copyfile(png.with_suffix(".paa"), data / png.with_suffix(".paa").name)
    for stage in range(STAGES):
        for tear in range(TEAR_STAGES):
            (data / material_name(stage, tear)).write_text(rvmat(stage, tear=tear))


MODEL = {i: "exam_gloves" + ("_t%d" % i if i else "") for i in range(TEAR_STAGES)}
TEAR_LABEL = ("", ", nicked", ", split", ", torn", ", frayed", ", shredded", ", stripped")
STAGE_LABEL = ("", "speckled", "spattered", "stained", "smeared", "bloodied", "blood-soaked")


def stage_order(stage):
    """The blood stages a class paints on camo through camo6: its own first, then the rest (PRELOAD)."""
    return [stage] + [k for k in range(STAGES) if k != stage]


def glasses_classes():
    """The CfgGlasses classes, written into config.cpp between its markers: color x blood stage x tearing. Only the
    clean, whole pairs are in the arsenal, as Nitrile Gloves (<color>)."""
    out = []
    for name, label, _ in COLORS:
        for tear in range(TEAR_STAGES):
            for stage in range(STAGES):
                cls = "ACME_ExamGloves_%s_%d%s" % (label, stage, "_T%d" % tear if tear else "")
                arsenal = stage == 0 and tear == 0
                shown = DISPLAY_LABEL.get(label, label)   # American spelling for players; class names keep the label
                title = shown if arsenal else ", ".join([shown] + ([STAGE_LABEL[stage]] if stage else ["clean"])) + TEAR_LABEL[tear]
                lines = ["    class %s: ACME_ExamGloves_Base {" % cls,
                         "        scope = %d;" % (2 if arsenal else 1)]
                if arsenal:
                    lines.append("        scopeArsenal = 2;")
                lines += ['        displayName = "Nitrile Gloves (%s)";' % title,
                          '        model = "\\acme_gloves\\%s.p3d";' % MODEL[tear],
                          '        picture = "\\acme_gloves\\data\\ui\\exam_gloves_%s_ca.paa";' % name,
                          '        hiddenSelectionsTextures[] = {%s};' % ", ".join(
                              '"\\acme_gloves\\data\\exam_glove_%s_%d_co.paa"' % (name, k) for k in stage_order(stage)),
                          '        hiddenSelectionsMaterials[] = {%s};' % ", ".join(
                              '"\\acme_gloves\\data\\%s"' % material_name(k, tear) for k in stage_order(stage)),
                          '        ACME_examGlovesColor = "%s";' % name,
                          "        ACME_examGlovesStage = %d;" % stage,
                          "        ACME_examGlovesTear = %d;" % tear,
                          "    };"]
                out += lines
    return "\n".join(out)


def write_config():
    path = OUT / "config.cpp"
    text = path.read_text()
    a = text.index("    // ---- generated by tools/build_exam_gloves.py")
    b = text.index("    // ---- end generated")
    head = "    // ---- generated by tools/build_exam_gloves.py (glasses_classes): do not edit by hand\n"
    path.write_text(text[:a] + head + glasses_classes() + "\n" + text[b:])


# ---------------------------------------------------------------- a look at it, without the game
def look(folder, colors=None, stages=range(STAGES), res=1.0):
    """Previews of the left glove from the back, the palm and the thumb's side, shaded, one row per picture."""
    folder.mkdir(parents=True, exist_ok=True)
    lv = level(res, ("left",), "", {})
    P = np.array(lv["points"])
    N = -np.array(lv["normals"])
    views = ((-FRAME.n, FRAME.al), (FRAME.n, FRAME.al), (FRAME.ac, FRAME.al))
    made = []
    for name, label, rgb in colors or COLORS:
        for stage in stages:
            tex = np.asarray(picture(rgb, stage).convert("RGB"), float)
            imgs = [render(P, N, lv["faces"], tex, cam, up) for cam, up in views]
            row = Image.new("RGB", (sum(i.width for i in imgs), imgs[0].height), (40, 40, 40))
            for k, i in enumerate(imgs):
                row.paste(i, (k * i.width, 0))
            path = folder / ("exam_gloves_%s_%d.png" % (name, stage))
            row.save(path)
            made.append(path)
    return made


def render(P, N, faces, tex, cam, up, size=360):
    cam = unit(cam)
    up = unit(up - cam * (up @ cam))
    R = np.stack([np.cross(up, cam), up, cam])
    Q = P @ R.T
    M = N @ R.T
    used = sorted({v[0] for vs, _, _ in faces for v in vs})
    lo, hi = Q[used, :2].min(axis=0), Q[used, :2].max(axis=0)
    mid = (lo + hi) / 2
    s = (size - 24) / max(hi - lo)
    img = np.full((size, size, 3), 40.0)
    zbuf = np.full((size, size), -np.inf)
    th, tw = tex.shape[:2]
    light = unit((-0.35, 0.55, 0.75))
    half = unit(light + np.array((0, 0, 1)))
    for vs, _, _ in faces:
        idx = [v[0] for v in vs]
        p = Q[idx]
        xy = (p[:, :2] - mid) * s + size / 2
        xy[:, 1] = size - xy[:, 1]
        z = p[:, 2]
        uvs = np.array([(v[2], v[3]) for v in vs])
        x0, y0 = np.floor(xy.min(axis=0)).astype(int)
        x1, y1 = np.ceil(xy.max(axis=0)).astype(int)
        (ax, ay), (bx, by), (cx, cy) = xy
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        ys, xs = np.mgrid[max(0, y0):min(size, y1 + 1), max(0, x0):min(size, x1 + 1)]
        if xs.size == 0:
            continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
        l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        zz = l1 * z[0] + l2 * z[1] + l3 * z[2]
        m &= zz > zbuf[ys, xs]
        if not m.any():
            continue
        ys, xs, l1, l2, l3, zz = ys[m], xs[m], l1[m], l2[m], l3[m], zz[m]
        zbuf[ys, xs] = zz
        uu = l1[:, None] * uvs[0] + l2[:, None] * uvs[1] + l3[:, None] * uvs[2]
        c = tex[np.clip((uu[:, 1] * th).astype(int), 0, th - 1), np.clip((uu[:, 0] * tw).astype(int), 0, tw - 1)]
        nn = l1[:, None] * M[idx[0]] + l2[:, None] * M[idx[1]] + l3[:, None] * M[idx[2]]
        nn /= np.linalg.norm(nn, axis=1)[:, None]
        nn = np.where(nn[:, 2:3] < 0, -nn, nn)    # the inside of the cuff's bead: light it as if outside
        shade = 0.32 + 0.68 * np.clip(nn @ light, 0, None)
        spec = np.clip(nn @ half, 0, None) ** 28 * 0.28
        img[ys, xs] = np.clip(c * shade[:, None] + 255 * spec[:, None], 0, 255)
    return Image.fromarray(np.uint8(img))


def main():
    if "--extract" in sys.argv:
        levels = extract(sys.argv[sys.argv.index("--extract") + 1])
        for res, sides in levels.items():
            print("res %s: %d faces a hand" % (res, len(sides["left"]["faces"])))
        return
    if "--look" in sys.argv:
        for path in look(Path(__file__).with_name("art")):
            print("preview", path)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for tear in range(TEAR_STAGES):
        levels = model(tear)
        print("%s: %s" % (MODEL[tear], ", ".join("res %g %d faces" % (lv["res"], len(lv["faces"])) for lv in levels)))
        p3d_skinned.write(OUT / (MODEL[tear] + ".p3d"), levels)
    if "--materials" in sys.argv:
        write_materials()               # (python tools/build_exam_gloves.py --materials: the models and the sheen only)
    else:
        write_pictures()
    write_config()
    print("wrote", OUT)


if __name__ == "__main__":
    main()
