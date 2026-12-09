"""Exam gloves a medic wears while treating (2026-12-06, mavis: "make 5 colors of nylon glove models that make it so it
hides the gloves (if applicable) on your hands and temporarily replaces it with the nylon gloves when treating a patient
... the gloves get blood on them over time").

  addons/acme_gloves/exam_gloves.p3d                       both gloves, worn in the facewear slot (CfgGlasses)
  addons/acme_gloves/data/exam_glove_<color>_<stage>_co.paa the picture: 5 colors x 4 stages of blood
  addons/acme_gloves/data/exam_glove.rvmat                 thin nitrile: a soft sheen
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
WET = 2.0                      # how many times stronger the bloodied stages' material shines than clean nitrile's
WET_POWER = 260                # the bloodied stages' specularPower: small sharp glints, not a sheet of light
STAGES = 4                     # 0 clean, 1 spotted, 2 soiled, 3 soaked
TEXTURE = 512                  # each glove's own square, left glove on the left half of the picture, right on the
                               # right; in each, fingers in the top half, the hand and cuff in the bottom half
PAD = 4                        # pixels kept round each region

# ---- the glove over the sample hand, metres ---------------------------------------------------------------------
SAMPLE_LODS = (1.0, 2.0, 3.0, 4.0, 1100.0, 10000.0)
CUT_BEHIND = 0.055             # the sample is cut this far behind the wrist (its edge ring lies at 4.9 cm)
SKIN = 0.0020                  # off the skin on the hand and fingers
CUFF_ROOM = 0.0035             # off the skin at the cut, a little looser up the forearm (1.2 mm until 2026-12-09:
                               # forearms of other uniforms came through the cuff in game, mavis's screenshots)
# the cuff runs on so far past the cut, and the radius of the rolled rim at its end: each glove pulled up its own way
# (2026-12-06, mavis: "make the left and right gloves look different ... differences in lengths of the cuffs")
WRIST_ROOM = 0.0012            # more room over the wrist's crease and the heel of the hand
WRIST_CUT = 0.012              # the sample hand is kept to here behind the wrist; the cuff from there is our own
NARROW = {"left": 0.0040, "right": 0.0030}   # 5.3 / 4.3 mm until 2026-12-09 (tuned on one bare arm)
                               # how much narrower (radius) each cuff's end is than its start. Set per glove, not per
                               # length: the right cuff is longer and ends where the arm is thicker, and at 7 mm the arm
                               # came through it below the rim in every real animation (round 13, 2026-12-06); the left
                               # at 5.3 mm was clean, and both at 2.6 to 3.6 mm stood too loose (mavis). Judge the cuff
                               # only in the game's own animations, never in made-up poses that turn the hand bone alone.
# how far up the arm each cuff is pulled, and the radius of the rolled rim at its end: each glove its own way
# (2026-12-06, mavis: "make the left and right gloves look different ... differences in lengths of the cuffs")
CUFF = {"left": (0.022, 0.0016), "right": (0.030, 0.0015)}
WEB_ROOM = 0.0025              # more room over the web between thumb and index finger, where a bent thumb's skin
                               # came through (in-game check 2026-12-06)
# The cuff's cross-section up the arm, radius per length. In-game checks 2026-12-06: with a round cuff the rim stood
# clear of the back of the wrist (round 7); a strongly oval one (across +0.11, back -0.22) fitted worse, a bell on
# the palm's side and the arm through the back of the wrist (round 8). The gap also moves with the forearm's twist, so
# the cuff is kept short, where glove and arm cannot differ much.
CUFF_ACROSS = 0.0              # (an oval cuff was tried and fitted worse in game: the arm is close to round)
CUFF_BACK = 0.0
# Extra room on one side across the wrist (m at the full cuff, reached 8 mm from the cut), toward the little finger
# (ULNAR) or the thumb (RADIAL): in the direct-pressure hold the arm came through the outer side in saw-teeth, ~5 mm,
# while room on the back changed nothing (rounds 37-38, 2026-12-09).
ULNAR_ROOM = 0.0
RADIAL_ROOM = 0.0040
SECTOR_ROOM = 0.0070
SECTOR2_ROOM = 0.0055
RIM_ROOM = 0.0030
RIM_SHARE = 0.4
# Small bunched folds round the cuff (2026-12-09, mavis's photo: "add more small folds like this on the wrist"): ridges
# standing out up to FOLD_AMP, FOLD_WAVE apart, wavy and uneven round the arm, none at the seam or at the rim.
FOLD_AMP = 0.0             # 0.9 mm rings stood in the mesh for rounds 39-40 and read as ribbing: off, the creases
                            # are drawn in the normal map instead (fold_height)
CUFF_LIFT = 0.0008          # the room the mesh rings gave, kept as a smooth lift (without it one more tooth, round 41)
CUFF_CREASES = 0.85         # how strongly the gathered wrist creases stand in the normal map
FOLD_WAVE = 0.0042
FOLD_RINGS = 26
CUFF_PALM = 0.0
BACK_SHIFT = 0.0               # the cuff's end moved toward the back of the hand (negative: toward the palm).
                               # -4.5 mm and THUMB_SHIFT -7.6 mm until 2026-12-09: tuned on one bare arm; on other
                               # uniforms the forearm came through on top and the rim stood off below (round 35)
PALM_ROOM = 0.0020             # more room over the hollow of the palm, whose creases came through a cupped hand
THUMB_SHIFT = (0.0, 0.0)   # the cuff's middle moved toward the thumb (negative: the little finger), at its start and end.
                               # In the game's own animations (stand, medic, surrender; round 11) the bare arm came through by
                               # the little finger and under the wrist while the rim stood 8 mm clear on the other side.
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
             flaps=((1, 0.26, 0.66, 0.0150, 12, 58), (-1, 0.62, 0.90, 0.0070, 20, 80))),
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
             flaps=((-1, 0.22, 0.62, 0.0165, 12, 55), (1, 0.58, 0.88, 0.0075, 20, 78))),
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
TEAR_STAGES = 4                # 0 whole, 1 nicked, 2 split, 3 torn open
UPSAMPLE = 3                   # the cuff past the cut has this many times the points round
VISUAL = (1.0, 2.0, 3.0, 4.0)
VIEW_PILOT = 1.1e3             # first person: the sample's own view level
SHADOW = 1e4
SHADOW_IN = 0.0025              # how far inside the seen glove its shadow's shape lies
VISUAL_PROPS = {"autocenter": "0", "lodnoshadow": "1"}

TEX_ROOT = r"acme_gloves\data"
RVMAT = TEX_ROOT + r"\exam_glove_0.rvmat"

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


def glove(res, side, tear=0):
    """One glove of one level: points, faces (sample winding), weights [{bone: w}], the ring at the cuff's end; torn
    so far (tear 0..3), faces opened where it tore."""
    cuff_on, roll = CUFF[side]
    # the coarse levels (3, 4) are built on the sample's level 2: in game the engine draws the coarsest level it has
    # loaded while a glove first comes on, and the sample's own coarse hands were mittens without fingers (a
    # one-frame blue blob, 2026-12-08)
    src = json.loads(HAND_ASSET.read_text())["levels"]["%g" % COARSE_FROM.get(res, res)][side]
    P = np.array(src["points"], float)
    faces = [tuple(f) for f in src["faces"]]
    weights = [{b: u / 255.0 for b, u in w.items()} for w in src["weights"]]
    wrist = PIV[side + "hand"]
    d = unit(wrist - PIV[side + "forearmroll"])
    along = (P - wrist) @ d
    # The sample's forearm is a uniform's sleeve, wider than a bare arm and not round the same middle: built on it,
    # the cuff stood off bare skin on one side and let the arm through on the other, its rim a bangle (in-game
    # checks 2026-12-06). So only the hand is the sample's: it is cut just behind the wrist, where sample and bare
    # arm agree, and the whole cuff is drawn from that edge.
    keep = [f for f in faces if min(along[list(f)]) >= -WRIST_CUT]
    # (points the sample keeps twice at one place, along its own picture's seams, become one: the glove has its own
    # picture, and a doubled point in the edge puts a step in the cuff)
    first = {}
    used, remap = [], {}
    for i in sorted({i for f in keep for i in f}):
        key = tuple(np.round(P[i], 5))
        if key not in first:
            first[key] = len(used)
            used.append(i)
        remap[i] = first[key]
    faces = [tuple(remap[i] for i in f) for f in keep]
    faces = [f for f in faces if len(set(f)) == 3]
    P = P[used]
    weights = [weights[i] for i in used]
    along = along[used]
    N = vertex_normals(P, faces)
    # points the sample keeps twice at one place (its own picture's seams) are moved out together, or the glove
    # would open a slit there
    key = {}
    for i, p in enumerate(np.round(P, 5)):
        key.setdefault(tuple(p), []).append(i)
    for same in key.values():
        if len(same) > 1:
            N[same] = unit(N[same].sum(axis=0))
    # a little more room over the heel of the hand and the wrist's crease, where a bare hand's skin came through in
    # game (its wrist bends its own way)
    room = SKIN + WRIST_ROOM * np.exp(-((along + 0.006) / 0.016) ** 2)
    mirror = np.array([-1.0, 1.0, 1.0]) if side == "right" else np.ones(3)
    web = FRAME.webs[-1] * mirror
    room = room + WEB_ROOM * np.exp(-(np.linalg.norm(P - web, axis=1) / 0.024) ** 2)
    thumbward = FRAME.ac * mirror
    thumbward = unit(thumbward - d * (thumbward @ d))
    palmward = FRAME.n * mirror
    palmward = unit(palmward - d * (palmward @ d))
    # (and over the root of the thumb at the wrist)
    room = room + 0.0040 * np.exp(-((along + 0.004) / 0.018) ** 2) * np.clip((P - wrist) @ thumbward / 0.02, 0, 1)
    hollow = (FRAME.wrist + FRAME.al * 0.055 - FRAME.ac * 0.004) * mirror
    room = room + PALM_ROOM * np.exp(-(np.linalg.norm(P - hollow, axis=1) / 0.030) ** 2) * np.clip(N @ (FRAME.n * mirror), 0, 1)
    G = P + N * room[:, None]

    # The cuff: drawn from the hand's edge up the arm, ending in a bead rolled outward and back over itself, small and
    # tight on the arm (2026-12-06, mavis: "the most important part about the gloves is the rolled rim of the cuff").
    # The edge itself is ragged (its points lie at different distances behind the wrist), so the cuff has its own
    # even columns round the arm, their radius taken from the edge by angle and smoothed, and is stitched to the edge.
    ring = edge_ring(faces)
    n = len(ring)
    centre = G[ring].mean(axis=0)
    e1 = unit(np.cross(d, [0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.cross(d, [1.0, 0.0, 0.0]))
    e2 = np.cross(d, e1)
    off = G[ring] - centre
    theta = np.unwrap(np.arctan2(off @ e2, off @ e1))
    turn = 1.0 if theta[-1] > theta[0] else -1.0
    prog = np.maximum.accumulate((theta - theta[0]) * turn)        # how far round each edge point lies, never back
    prog = np.minimum(prog, 2 * math.pi - 1e-6)
    rad_ring = np.sqrt((off @ e1) ** 2 + (off @ e2) ** 2)
    m = n * UPSAMPLE
    phi = np.arange(m) * 2 * math.pi / m
    xs = np.concatenate([prog - 2 * math.pi, prog, prog + 2 * math.pi])
    rad = np.interp(phi, xs, np.tile(rad_ring, 3))
    rad_edge = rad.copy()
    for _ in range(2 * UPSAMPLE):
        rad = 0.25 * np.roll(rad, 1) + 0.5 * rad + 0.25 * np.roll(rad, -1)
    axial0 = float(((G[ring] - centre) @ d).min()) - 0.002         # the first ring: just behind the edge's hindmost
    ang = theta[0] + turn * phi
    dirs = np.outer(np.cos(ang), e1) + np.outer(np.sin(ang), e2)
    base = centre + d * axial0 + dirs * rad[:, None]
    radial = dirs
    bones = sorted({bone for i in ring for bone in weights[i]})
    wts = [dict() for _ in range(m)]
    for bone in bones:
        vals = np.interp(phi, xs, np.tile([weights[i].get(bone, 0.0) for i in ring], 3))
        for j in range(m):
            if vals[j] > 0:
                wts[j][bone] = float(vals[j])
    taper = -NARROW[side] / cuff_on
    lift = 0.0002
    top = lift + taper * cuff_on
    # The rolled rim: a small bead sunk a quarter into the cuff's end, not a ring standing on it (in game a whole
    # round bead touching the cuff along one line read as a loose hoop), and behind it a skirt that runs in under the
    # skin, so that from the elbow's side nothing shows through between rim and arm.
    foot = math.degrees(math.asin(0.75))
    front = roll * math.cos(math.radians(foot))
    folds = res <= 2.0 or res == VIEW_PILOT          # the coarse levels and the shadow keep the plain cuff
    steps = [(-f * (cuff_on - front), (lift + taper * cuff_on) * f) for f in (np.linspace(0.0, 1.0, FOLD_RINGS) if folds else (0.0, 0.12, 0.3, 0.5, 0.75, 1.0))]
    body = len(steps)
    for deg in (-foot + 25, 0, 30, 60, 90, 120, 150, 180, 205, 180 + foot):
        a = math.radians(deg)
        steps.append((-cuff_on + roll * math.cos(a), top + 0.75 * roll + roll * math.sin(a)))
    steps.append((-cuff_on - front, top - 0.008))
    points = list(G)
    rings = [ring]
    roll_bone, arm_bone = side + "forearmroll", side + "forearm"
    for k_step, (back, out) in enumerate(steps):
        new = []
        u = -back / (cuff_on - front) if k_step < body else 1.0
        env = math.sin(math.pi * min(max(u, 0.0), 1.0)) ** 0.6 if k_step < body else 0.0
        # up the arm the cuff goes with the forearm alone: nothing of the hand's bend, which would swing the rim out
        t = float(smoothstep(0.0, 0.016, -back))   # 10 mm until 2026-12-09: skin near the wrist bends with the hand longer
        arm = 0.05 + 0.20 * min(1.0, -back / 0.035)
        own = 1.0 - float(smoothstep(0.0, 0.012, -back))            # the edge's own shape where the cuff starts
        shift = thumbward * (THUMB_SHIFT[0] + (THUMB_SHIFT[1] - THUMB_SHIFT[0]) * min(1.0, -back / cuff_on)) * (1 - own)
        shift = shift - palmward * BACK_SHIFT * min(1.0, -back / cuff_on) * (1 - own)
        up = min(max(-back, 0.0), cuff_on)
        for j in range(m):
            ca, cn = dirs[j] @ thumbward, dirs[j] @ palmward
            oval = up * (CUFF_ACROSS * ca * ca + (CUFF_PALM if cn > 0 else CUFF_BACK) * cn * cn)
            side_room = min(1.0, up / 0.008) * (ULNAR_ROOM if ca < 0 else RADIAL_ROOM) * ca * ca
            sect = max(0.0, (-ca - cn) / math.sqrt(2.0))
            side_room = side_room + min(1.0, up / 0.008) * SECTOR_ROOM * sect ** 1.5
            sect2 = max(0.0, (-ca + cn) / math.sqrt(2.0))
            side_room = side_room + min(1.0, up / 0.008) * SECTOR2_ROOM * sect2 ** 3
            side_room = side_room + RIM_ROOM * (up / cuff_on) ** 2 * max(0.0, -ca) * (1.0 if k_step < body else RIM_SHARE)
            ang_j = 2 * math.pi * j / m
            phase = 2.2 * math.sin(ang_j) + 1.3 * math.sin(2 * ang_j + 0.7) + 0.6 * math.sin(5 * ang_j + 2.1)
            ridge = 0.5 + 0.5 * math.sin(2 * math.pi * up / FOLD_WAVE + phase)
            fold = (FOLD_AMP if folds else 0.0) * env * ridge ** 1.5 * (0.6 + 0.4 * math.sin(3 * ang_j + 1.1))
            fold = fold + (CUFF_LIFT if folds else 0.0) * env
            oval = oval + side_room + fold
            points.append(base[j] + shift + d * back + dirs[j] * (out + oval + own * (rad_edge[j] - rad[j])))
            mixed = {bone: x * (1 - t) for bone, x in wts[j].items()}
            mixed[roll_bone] = mixed.get(roll_bone, 0) + t * (1 - arm)
            mixed[arm_bone] = mixed.get(arm_bone, 0) + t * arm
            total = sum(mixed.values())
            weights.append({bone: x / total for bone, x in mixed.items() if x > 0.004})
            new.append(len(points) - 1)
        rings.append(new)
    G = np.array(points)
    strips = []
    # the edge to the first ring: each edge point meets the column at its own angle, the columns between two edge
    # points fan from the second
    a, b = rings[0], rings[1]
    col = [int(round(q / (2 * math.pi) * m)) for q in prog] + [m]
    col = list(np.maximum.accumulate(col))
    for k in range(n):
        a0, a1 = a[k], a[(k + 1) % n]
        j0, j1 = col[k], col[k + 1] if k + 1 < n else m + col[0]
        strips.append((a1, a0, b[j0 % m]))
        for j in range(j0, j1):
            strips.append((a1, b[j % m], b[(j + 1) % m]))
    probe = len(strips)                                            # a face of the cuff's plain tube
    for a, b in zip(rings[1:], rings[2:]):
        for k in range(m):
            a0, a1, b0, b1 = a[k], a[(k + 1) % m], b[k], b[(k + 1) % m]
            strips += [(a1, a0, b0), (a1, b0, b1)]
    # the strips must face outward like the hand's own faces: checked on the first cuff face
    p = G[list(strips[probe])]
    if -np.cross(p[1] - p[0], p[2] - p[0]) @ (p.mean(axis=0) - centre - d * ((p.mean(axis=0) - centre) @ d)) < 0:
        strips = [f[::-1] for f in strips]
    faces = faces + strips
    G = smooth_wrist(G, faces, P, N, room, (G - wrist) @ d, float(((G[ring] - wrist) @ d).mean()), centre, d)
    if tear:
        fine = res <= 2.0 or res == VIEW_PILOT
        G, faces, weights = torn(G, faces, weights, side, tear, rounds=3 if fine else 1, lips=False)
    return G, faces, weights, rings[-1]


COARSE_FROM = {3.0: 2.0, 4.0: 2.0}   # visual level -> the sample level it is built on
# Every glove also carries three small triangles inside the forearm under the cuff (never seen), named camo1..camo3,
# which the classes paint with the color's other three blood stages: those pictures are then always loaded while
# gloves are worn, and a change of blood stage shows at once (it drew a flat pink or purple glove for three frames
# while the new picture loaded, 2026-12-08). Each covers about the glove's own share of picture per millimetre.
PRELOAD = 3
PRELOAD_SIZE = 0.008           # m, each triangle's side
PRELOAD_UV = 0.03              # its share of the picture's width

WRIST_SMOOTH = 1.0              # how far the band where the hand meets the cuff is drawn onto a straight run (0..1)


def smooth_wrist(G, faces, P, N, room, along, seam, centre, d):
    """The glove with the band where the hand meets the cuff straightened: the sample's edge is already a little of
    its sleeve, so the cuff began wider than the hand just ahead of it, a hump and then a dip all round the wrist
    (2026-12-06, mavis: "fix that bump in the wrist. smooth that out"). Each point of the band is moved, to or from
    the arm's middle line, toward the straight run from the cuff 14 mm up the arm to the heel of the hand, taken at
    its own angle round the arm. Smoothing the points among themselves did not do: it drew the seam in to a waist, a
    V in the outline in game (round 15). The hand's points never come nearer the sample's skin than 1 mm."""
    G = G.copy()
    a, b = seam - 0.014, 0.006
    q = G - centre
    q = q - np.outer(q @ d, d)
    r = np.linalg.norm(q, axis=1)
    e1 = unit(np.cross(d, [0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.cross(d, [1.0, 0.0, 0.0]))
    e2 = np.cross(d, e1)
    phi = np.arctan2(q @ e2, q @ e1)
    bins = 40

    mid = (np.arange(bins) + 0.5) / bins * 2 * math.pi - math.pi

    def station(at, half):
        # the radius round the arm at one place along it: each angle's from the points near it (the hand's points
        # are few there, 8 mm apart)
        wl = np.exp(-((along - at) / half) ** 2)
        got = np.empty(bins)
        for i in range(bins):
            da = (phi - mid[i] + math.pi) % (2 * math.pi) - math.pi
            wt = wl * np.exp(-(da / 0.22) ** 2)
            got[i] = (wt * r).sum() / wt.sum()
        return got

    ra, rb = station(a, 0.0025), station(b, 0.004)
    hand = len(P)
    for i in np.where((along > a) & (along < b))[0]:
        t = (along[i] - a) / (b - a)
        x = (phi[i] + math.pi) / (2 * math.pi) * bins - 0.5
        i0, f = int(math.floor(x)) % bins, x - math.floor(x)
        ta = ra[i0] * (1 - f) + ra[(i0 + 1) % bins] * f
        tb = rb[i0] * (1 - f) + rb[(i0 + 1) % bins] * f
        want = ta + (tb - ta) * t
        k = WRIST_SMOOTH * min(1.0, 2.2 * math.sin(math.pi * t))
        G[i] += q[i] / r[i] * (want - r[i]) * k
        if i < hand:
            gap = (G[i] - P[i]) @ N[i]
            if gap < min(room[i], 0.0010):
                G[i] += N[i] * (min(room[i], 0.0010) - gap)
    return G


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


def tear_depth(L, side, tear):
    """How far inside a tear each point lies, metres (above 0: torn away), on the left hand's frame, at tear stage
    1..3. Nitrile rips clean: long sweeping rips with smooth edges, not many small jagged ones (2026-12-06, mavis); a
    few short splits at the friction points; each grows along its own line from stage to stage (TEARS)."""
    seed = 41 + (side == "right")
    sway = 0.0010 * (noise3(L, 0.040, seed) - 0.5)                 # a slow wander only: the edges stay clean
    out = np.full(len(L), -1.0)
    if not tear:
        return out
    q = L - FRAME.wrist
    flat = np.stack([q @ FRAME.al, q @ FRAME.ac], axis=1)
    for what in TEARS[side]:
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
            m = t - (end - length) + slant + sway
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


def torn(G, faces, weights, side, tear, rounds=2, lips=True, flaps=True):
    """The glove torn to the given stage: round each tear the faces are split finer (so that its edge is ragged
    rubber, not the sample's big triangles), those inside it are taken out, and the torn edge is given a thin lip
    that curls up off the skin, taller in places where a flap stands. Returns points, faces, weights."""
    fit_frame()
    G = [np.array(p) for p in G]
    weights = list(weights)
    faces = [tuple(f) for f in faces]
    regs = face_regions(faces, regions_of(weights))
    left = lambda P: FRAME.to_left(np.array(P), side)
    for turn in range(rounds):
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
    kept = Faces(f for f, g in zip(faces, gone) if not g)
    kept.regions = [r for r, g in zip(regs, gone) if not g]
    if flaps and rounds and gone.any():
        return hang_flaps(G, P, faces, gone, kept, weights, side, tear, 7 if rounds > 1 else 3)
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
    flat = {}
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
                if not hand:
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
                near = dist[np.arange(len(idx)), k_] < what["width"] + 0.004
                pick = (which == spec[0]) & (at > 0) & (at < 1) & near
            elif what["kind"] == "tip":
                name = what["finger"]
                if hand or sum(regs[i] == name for i in loop) < len(loop) / 2:
                    continue
                u, _, _ = FRAME.wrap(name, Lp)
                at = ((u - spec[0] + 0.5) % 1.0 - 0.5) / spec[1] + 0.5
                pick = (at > 0) & (at < 1)
            else:
                c, n, e = spot_anchor(what)
                d = Lp - c
                if np.median(np.linalg.norm(d, axis=1)) > what["half"] * g + 0.004:
                    continue
                dt = d - np.outer(d @ n, n)
                ang = np.degrees(np.arctan2(dt @ np.cross(n, e), dt @ e)) % 360.0
                at = (ang - spec[0]) / (spec[1] - spec[0])
                pick = (at > 0) & (at < 1)
            if pick.sum() >= 3 and (best is None or pick.sum() > best[1].sum()):
                best = (loop, pick)
        if best is None:
            continue
        loop, pick = best
        # the picked points as one run, in the edge's own order
        n = len(loop)
        first = next((j for j in range(n) if pick[j] and not pick[j - 1]), 0)
        run = []
        for j in range(n):
            if not pick[(first + j) % n]:
                break
            run.append(loop[(first + j) % n])
        if len(run) < 3:
            continue
        reach, root, end = spec[-3] * min(scale, 1.0), math.radians(spec[-2]), math.radians(spec[-1])
        R = P[run]
        Nr = N[run]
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
        step = np.linalg.norm(np.diff(R, axis=0), axis=1)
        a = np.concatenate([[0.0], np.cumsum(step)]) / max(step.sum(), 1e-9)
        seed = 53 + 7 * number + (side == "right")
        wave = noise3(Q, 0.012, seed) - 0.5
        # a tongue: nothing at either end of its stretch, longest past the middle, its end uneven
        long = reach * np.clip(np.sin(math.pi * a), 0.0, 1.0) ** 0.55 * (0.62 + 0.38 * a) * (1.0 + 0.30 * wave)
        lift0 = root + 0.25 * wave
        lift1 = end + 0.9 * (noise3(Q, 0.020, seed + 1) - 0.5)
        region = edge_region[run[len(run) // 2]]

        def sheet(under):
            grid = []
            for j, i in enumerate(run):
                col = []
                for r in range(rows + 1):
                    s = long[j] * r / rows
                    kappa = (lift1[j] - lift0[j]) / reach
                    if abs(kappa) < 1e-6:
                        x, z = s * math.cos(lift0[j]), s * math.sin(lift0[j])
                    else:
                        x = (math.sin(lift0[j] + kappa * s) - math.sin(lift0[j])) / kappa
                        z = (math.cos(lift0[j]) - math.cos(lift0[j] + kappa * s)) / kappa
                    where = R[j] + inward[j] * x + Nr[j] * z
                    if under:
                        where = where - Nr[j] * 0.00006             # its own points: its own shading
                    G.append(where)
                    weights.append(dict(weights[i]))
                    flat[len(G) - 1] = R[j] + inward[j] * s
                    col.append(len(G) - 1)
                grid.append(col)
            return grid

        top, under = sheet(False), sheet(True)
        # turned like the glove's own faces: checked against the first kept face on the edge
        a0, b0, c0 = top[0][0], top[1][0], top[1][1]
        outward = -np.cross(G[b0] - G[a0], G[c0] - G[a0]) @ Nr[1]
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


def cap(G, faces, weights, ring):
    """Close the cuff's opening (for the shadow): a fan to its middle, turned like its neighbours."""
    c = len(G)
    G = np.vstack([G, G[ring].mean(axis=0)])
    weights = weights + [dict(weights[ring[0]])]
    edges = {(f[k], f[(k + 1) % 3]) for f in faces for k in range(3)}
    fan = []
    n = len(ring)
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        fan.append((b, a, c) if (a, b) in edges else (a, b, c))
    return G, list(faces) + fan, weights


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
        S, half = TEXTURE, TEXTURE // 2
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


def level(res, sides, texture, props, with_uv=True, closed=False, tear=0):
    fit_frame()
    points, normals, faces, weights = [], [], [], {}
    camo = {}
    for side in sides:
        G, F, W, ring = glove(res, side, tear)
        if closed:
            G, F, W = cap(G, F, W, ring)
        N = vertex_normals(G, F)
        # points the sample keeps twice at one place share one normal, or a hard line shows there (round the wrist)
        same = {}
        for i, q in enumerate(np.round(np.asarray(G), 5)):
            same.setdefault(tuple(q), []).append(i)
        for idx in same.values():
            if len(idx) > 1:
                N[idx] = unit(N[idx].sum(axis=0))
        if closed:
            # the shadow's shape lies a little inside the one seen, from the fingers to just short of the rim (not
            # the rim's bead, too small to draw in): its points are few and do not follow the seen glove's wrist
            # exactly, and where it came through, hard-edged dark spots lay on the glove (round 16)
            wrist = PIV[side + "hand"]
            d = unit(wrist - PIV[side + "forearmroll"])
            G = np.asarray(G, float)
            along = (G - wrist) @ d
            end = float(along[list(ring)].mean())
            G = G - N * (SHADOW_IN * np.clip((along - end - 0.004) / 0.004, 0.0, 1.0))[:, None]
        base = len(points)
        L = np.array(FRAME.to_left(G, side), float)
        for i, where in (getattr(F, "flat", None) or {}).items():
            L[i] = FRAME.to_left(where, side)
        for i in range(len(G)):
            points.append(tuple(G[i]))
            normals.append(tuple(-N[i]))         # the file keeps its normals pointing into the surface
            for bone, w in whole_255ths(W[i]).items():
                weights.setdefault(bone, {})[base + i] = w
            camo[base + i] = 1.0
        for f, region in zip(F, getattr(F, "regions", None) or face_regions(F, regions_of(W))):
            if with_uv:
                x, y = FRAME.face_uv(region, L[list(f)], side)
            vs = [(base + i, base + i, float(x[k]) if with_uv else 0.0, float(y[k]) if with_uv else 0.0)
                  for k, i in enumerate(f)]
            faces.append((vs, texture if with_uv else "", RVMAT if with_uv else ""))
    weights["camo"] = camo
    if with_uv and not closed:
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
            faces.append(([(base + i, base + i, uv[i][0], uv[i][1]) for i in range(3)], texture, RVMAT))
    return dict(res=res, points=points, normals=normals, faces=faces, weights=weights, props=props)


def model(tear=0):
    tex = TEX_ROOT + r"\exam_glove_blue_0_co.paa"
    both = ("left", "right")
    levels = [level(res, both, tex, VISUAL_PROPS, tear=tear) for res in VISUAL]
    levels.append(level(VIEW_PILOT, both, tex, VISUAL_PROPS, tear=tear))
    levels.append(level(SHADOW, both, "", {"autocenter": "0"}, with_uv=False, closed=True))
    levels.append(dict(res=1e13, points=[], normals=[], faces=[], weights={}, props={"autocenter": "0"}))
    return levels


# ---------------------------------------------------------------- the pictures, painted from the shape
def bake(side):
    """Each pixel of one glove's half of the picture: where on the glove it lies (on the left hand's frame), the
    outward normal there and its region, from the finest level; pixels between the regions take their nearest
    neighbour's."""
    fit_frame()
    G, F, W, _ = glove(1.0, side)
    G = FRAME.to_left(G, side)
    N = vertex_normals(G, F) * (-1.0 if side == "right" else 1.0)
    regs = regions_of(W)
    xoff = TEXTURE if side == "right" else 0
    S = TEXTURE
    pos = np.zeros((S, S, 3))
    nrm = np.zeros((S, S, 3))
    reg = np.full((S, S), -1, int)
    names = ("hand",) + FINGERS
    for f, region in zip(F, face_regions(F, regs)):
        f = list(f)
        x, y = FRAME.face_uv(region, G[f], side)
        xy = np.stack([x * 2 * S - xoff, y * S], axis=1) - 0.5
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
        m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not m.any():
            continue
        L = np.stack([l1[m], l2[m], l3[m]], axis=1)
        pos[ys[m], xs[m]] = L @ G[f]
        nrm[ys[m], xs[m]] = L @ N[f]
        reg[ys[m], xs[m]] = names.index(region)
    # fill the gaps from the nearest painted pixel, a ring at a time (not round the picture's edges)
    def shift(a, dy, dx):
        out = np.zeros_like(a)
        ys = slice(max(dy, 0), S + min(dy, 0))
        xs = slice(max(dx, 0), S + min(dx, 0))
        out[ys, xs] = a[max(-dy, 0):S - max(dy, 0), max(-dx, 0):S - max(dx, 0)]
        return out

    filled = reg >= 0
    while not filled.all():
        grow = filled.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            take = shift(filled, dy, dx) & ~grow
            if take.any():
                pos[take] = shift(pos, dy, dx)[take]
                nrm[take] = shift(nrm, dy, dx)[take]
                reg[take] = shift(reg, dy, dx)[take]
                grow |= take
        filled = grow
    nrm /= np.maximum(np.linalg.norm(nrm, axis=2), 1e-9)[..., None]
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


def bake_half(side):
    out = {}
    if True:
        pos, nrm, reg, G, N, regs = bake(side)
        masks, dried, thick = blood_masks(pos, nrm, reg, G, N, regs, seed=17 if side == "left" else 29)
        # the rubber: a fine grain, a few creases round the cuff, a little shade in the webs
        grain = noise3(pos, 0.0009, 11) - 0.5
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
        hollow = np.clip(-(folds - blur(folds, 4)) * 4.0, 0, 1)    # the bottoms of the folds, a little darker
        # kept faint: the first in-game look was lumpy and waxy
        shade = 1.0 + 0.03 * grain - 0.04 * crease - 0.06 * webs - 0.05 * hollow
        out.update(masks=masks, dried=dried, thick=thick, shade=shade, pos=pos, reg=reg, joints=joints,
                   height=0.45 * folds - 0.15 * crease)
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




def picture(rgb, stage):
    b = baked()
    base = np.array(rgb, float)[None, None, :] * b["shade"][..., None]
    if stage:
        a = b["masks"][stage - 1][..., None]
        th = b["thick"][stage - 1][..., None]
        old = b["dried"][stage - 1][..., None]
        # it pools darker in the folds and the joints' creases
        h = b["height"]
        pool = np.clip((blur(h, 3) - h) * 5.0, 0, 1)[..., None]
        th = np.clip(th + 0.5 * pool * (a > 0.5), 0, 1)
        # it runs into the creases over the finger joints and stands there, dark lines round the finger
        crease = (b["joints"] * smoothstep(0.12, 0.35, blur(b["masks"][stage - 1], 3)))[..., None]
        a = np.maximum(a, 0.95 * smoothstep(0.35, 0.75, crease))
        th = np.clip(th + 0.9 * crease, 0, 1)
        thin = np.array((104, 22, 10), float)               # a wet film (in game brighter reds read as paint)
        deep = np.array((50, 6, 4), float)                 # where it lies thick
        if stage >= 2:
            # the last two stages more heavily soaked (2026-12-07, mavis: "the blood saturation on the final 2 steps
            # should be more heavily saturated... keep it realistic"): a fuller, deeper red, the film denser
            rich = (stage - 1) / 2.0
            thin = thin * (1 - rich) + np.array((116, 14, 7), float) * rich
            deep = deep * (1 - rich) + np.array((60, 3, 2), float) * rich
            a = np.clip(a * (1.0 + 0.18 * rich), 0, 1)
            th = np.clip(th * (1.0 + 0.25 * rich) + 0.08 * rich * (a > 0.4), 0, 1)
        dried = np.array((40, 9, 6), float)                # older, drying toward brown
        col = thin * (1 - th) + deep * th
        col = col * (1 - 0.40 * old) + dried * 0.40 * old
        col = col * (0.93 + 0.14 * noise3(b["pos"], 0.004, 23 + stage))[..., None]
        base = base * (1 - a) + col * a
    return Image.fromarray(np.uint8(np.clip(base, 0, 255)))


def specular(stage):
    """The _smdi map for a stage: red 1, green how strongly it shines, blue how tight the highlight. Nitrile has a
    soft sheen; wet blood shines hard, drying blood less."""
    b = baked()
    spec = np.full(b["shade"].shape, 0.07)                  # a dull satin (in game 0.22 was still vinyl)
    gloss = np.full(b["shade"].shape, 0.30)
    if stage:
        # wet blood is glossy (mavis's photo): the bloodied stages' material shines WET times as strongly, the
        # nitrile's share of it divided back to what it was; any blood at all is wet, thin or thick
        # (round 21 in game: at 0.90 with power 90 the palm turned to a silver, chrome-like sheet under the sky and
        # the thin washes flashed too. Wet blood keeps its red and shows small sharp glints: a tight highlight
        # (power WET_POWER), tinted red by the material, and only where the film is real, not on the washes)
        m = smoothstep(0.30, 0.70, b["masks"][stage - 1])
        old = b["dried"][stage - 1]
        spec = (spec * (1 - m)) / WET + m * (0.90 - 0.30 * old)
        gloss = gloss * (40.0 / WET_POWER) * (1 - m) + m * (0.92 - 0.25 * old)
    img = np.stack([np.ones_like(spec), spec, gloss], axis=2)
    return Image.fromarray(np.uint8(np.clip(img * 255, 0, 255)))


def normal_picture():
    b = baked()
    h = b["height"]
    return Image.fromarray(np.concatenate([np.asarray(normal_map(h[:, :TEXTURE])), np.asarray(normal_map(h[:, TEXTURE:]))], axis=1))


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


def rvmat(stage=0):
    """Thin nitrile with the folds' normal map; its shine from the stage's _smdi map (wet blood shines)."""
    text = """ambient[] = {1, 1, 1, 1};
diffuse[] = {1, 1, 1, 1};
forcedDiffuse[] = {0, 0, 0, 0};
emmisive[] = {0, 0, 0, 1};
specular[] = {%s, %s, %s, 1};
specularPower = %p;
PixelShaderID = "NormalMapSpecularDIMap";
VertexShaderID = "NormalMap";
class Stage1 {
    texture = "acme_gloves\\data\\exam_glove_nohq.paa";
    uvSource = "tex";
    class uvTransform {
        aside[] = {1, 0, 0};
        up[] = {0, 1, 0};
        dir[] = {0, 0, 0};
        pos[] = {0, 0, 0};
    };
};
class Stage2 {
    texture = "acme_gloves\\data\\exam_glove_%d_smdi.paa";
    uvSource = "tex";
    class uvTransform {
        aside[] = {1, 0, 0};
        up[] = {0, 1, 0};
        dir[] = {0, 0, 0};
        pos[] = {0, 0, 0};
    };
};
class StageTI {
    texture = "a3\\data_f\\default_ti_ca.paa";
};
""".replace("%d", str(stage)).replace("%p", str(WET_POWER) if stage else "40")
    if stage:
        # the highlight tinted toward the blood's red (the nitrile's faint sheen takes the tint too, hardly seen)
        text = text.replace("{%s, %s, %s, 1}", "{%.2f, %.2f, %.2f, 1}" % (0.30 * WET, 0.30 * WET * 0.55, 0.30 * WET * 0.50))
    return text.replace("%s", "0.30")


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
        maps = [(temp / "exam_glove_nohq.png", normal_picture())]
        maps += [(temp / ("exam_glove_%d_smdi.png" % stage), specular(stage)) for stage in range(STAGES)]
        for png, img in maps:
            img.save(png)
            subprocess.run([exe, "utils", "paa", "convert", str(png), str(png.with_suffix(".paa"))], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            shutil.copyfile(png.with_suffix(".paa"), data / png.with_suffix(".paa").name)
    for stage in range(STAGES):
        (data / ("exam_glove_%d.rvmat" % stage)).write_text(rvmat(stage))


MODEL = {0: "exam_gloves", 1: "exam_gloves_t1", 2: "exam_gloves_t2", 3: "exam_gloves_t3"}
TEAR_LABEL = {0: "", 1: ", nicked", 2: ", split", 3: ", torn"}
STAGE_LABEL = {1: "bloodied, light", 2: "bloodied", 3: "blood-soaked"}


def stage_order(stage):
    """The blood stages a class paints on camo, camo1, camo2, camo3: its own first, then the other three (PRELOAD)."""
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
                              '"\\acme_gloves\\data\\exam_glove_%d.rvmat"' % k for k in stage_order(stage)),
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
def look(folder, colors=None, stages=(0, 1, 2, 3), res=1.0):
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
    write_pictures()
    write_config()
    print("wrote", OUT)


if __name__ == "__main__":
    main()
