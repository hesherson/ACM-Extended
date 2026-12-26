"""Put the HPMK-I shell model on a casualty: addons/acme_hpmk/hpmk_worn.p3d, hpmk_worn_sked.p3d, hpmk_worn_open.p3d
from the model as it was drawn (tools/assets/hpmk_worn_source.p3d).

The model as drawn is the shell lying flat and filled, with its hood: good to look at, but bound to the pelvis
alone, so it stood stiff while the casualty in it bent, and he came through it. Here every point of it is laid
on the casualty as he lies in the litter pose and then bound to the bones under it:

  - The bag's top sheet is laid over him as a cloth: a point so far from the bag's middle line in the drawing is
    put that far along the outline of his body and arms (measured in the game, tools/hpmk_body.py), over the top,
    down his side, and what is left over tucked under him. Its creases are kept: how far each point stands off the
    drawn sheet's own smooth shape, it stands off him.
  - The bottom sheet lies under him.
  - The hood is drawn loose round a head that is not there (with a blue disc where the face is). It is drawn in
    to the measured head, keeping its crumples, and the disc is left out.
  - Then each point is bound to the bones nearest to it and carried back to the rest position, so that the litter
    pose brings it exactly where it was laid (see tools/build_hpmk_shell.py for the binding).

Everything else of the drawing stays as it is: faces, pictures, creases marked sharp, all levels of detail. (B410:
but the hood is rounded and lit round, its creases no longer marked sharp; the elastic ring round the face, the
cord and its toggles are laid whole; the pocket at the bag's head end that the hood sits in lies under his head as
bottom sheet; and each point's bone weights add up to one in the file's 255ths, so that the pose puts it exactly
where it was laid. Checked by addons/acm_extended/tools/test_b410_hpmk_hood_smooth.py.)

The two opened models (his chest exposed) have the cover cut along a fold line and, drawn new, the cover folded
over with its lining and closure strip, the bottom sheet beside him and the kit's blanket on him:
tools/hpmk_opened.py. The lining's picture: tools/make_hpmk_lining.py.
It has to be run again whenever the litter pose changes (after a new scan).

  python tools/fit_hpmk_worn.py
  python tools/fit_hpmk_worn.py --look hpmk_worn_open     (only that model's preview, to look at: no model written)
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import build_hpmk_shell as H  # noqa: E402
import hpmk_opened as O  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(__file__).with_name("assets") / "hpmk_worn_source.p3d"
OUT = ROOT / "addons/acme_hpmk"
OUTLINE = Path(__file__).with_name("assets") / "hpmk_shell_outline.npy"

# He is undressed for the bag (ACME_fnc_hpmkDress, 2026-11-20: "you can safely take off the gear while they're in
# the HPMK"), so the room is for bare skin over the measured fire geometry: about 1 cm on trunk and thighs, up
# to 3 cm sideways at the forearms. (For a combat uniform with gloves and pads it was 4.4 cm, 3.0 cm least, and
# up to 3.4 cm more at hands and elbows: a bag of lumps, and wider than a SKED.)
CLEAR = 0.030         # the cloth's smooth shape stands this far off the measured outline
LEAST = 0.018         # and no crease comes closer to him than this
MOST = 0.016          # nor stands further off the cloth's smooth shape than this (the hood's string hangs free in the drawing)
# The drawn creases are kept at this share of their height ("some of the triangles are a little too pointy
# looking"), and almost flat where a strap of a litter lies across the bag, so that the strap lies on cloth and
# not on the tips of creases with air under it. In a SKED the bag is pulled taut all over by five straps.
# (2026-11-23, "too tented in a lot of spots": 0.55 and 2.2 cm before; and the creases are then smoothed, SMOOTH.)
RELIEF, RELIEF_STRAP, RELIEF_SKED = 0.40, 0.12, 0.20
# Along him the cloth leaves a high place no steeper than this (rise over run). At 0.6 (build_hpmk_shell.DROP_BAG)
# it stood off his shins 10 cm on the average and up to 25 cm, a tent from his toes; and from his chest over his belly.
DROP_ALONG = 1.2
# The top sheet's creases are rounded by this many passes of a smoothing that keeps their size (Taubin's: lambda,
# mu): drawn at full size the triangles met at sharp ridges, a fifth of them at more than 30 degrees on his legs.
SMOOTH = (6, 0.5, -0.53)
SMOOTH_DRAWN = 0.25
SHADOW_IN = 0.015
STRAPS_ACROSS = ((-0.215, -0.165), (0.215, 0.277))    # the Talon II's two straps, along him (scan axes)
STRAP_EASE = 0.05     # the creases come back over this distance beside a strap
BACK = -0.155         # the drawn bottom sheet: so far behind the model's middle
# Sideways the bag is held to the width of a SKED, but never closer to his outline than this
SIDE_LEAST = 0.034
# The elbow pads of a combat uniform stand further out of his measured outline than anything else at his sides
# (with 3 cm of cloth room a spot of the right one still came through, with 5.5 cm a speck of it, seen in game).
# Along his elbows the bag is this much wider, except in a SKED (which is no wider than the bag already, and
# undresses him).
# (the pad of a combat uniform's right elbow came through at 0.29 along him, below where this began at 0.34:
# found by casting the camera's ray through the picture's pixel at the fitted shell, after two runs of adding room)
# (bare: his forearms' skin reaches up to 3 cm further sideways than the fire geometry, hands the same)
ELBOWS, ELBOWS_MORE = (0.04, 0.52), 0.012
HANDS_MORE = 0.012
SOLES_DRAWN = -0.98   # where his soles are along the drawn model (rest position), and the bag's end there
END_DRAWN = -1.215
FOOT_END = 0.10       # the bag goes on so far beyond his soles (the drawn 23 cm gathered into it)
SHOULDERS = (0.575, 0.625)   # along him (scan axes): the outline that is carried on beside his neck and head,
FLAT_BY = 0.84               # sinking to a third of its height by here
STEP = 0.01
ROUND = 180           # points of an outline
HOOD_FROM = (0.56, 0.64)     # along the drawn model: below the first a point of the hood goes with the bag,
                             # above the second with the head
# (his head is measured as its fire geometry, which is coarse: with 1.2 cm and 0.5 cm his scalp showed)
HOOD_CLEAR, HOOD_LEAST = 0.020, 0.012
CRUMPLE_KEPT = 0.60   # how much of the drawn hood's crumples is kept
# (B410) The drawn bag has a pocket at its head end that the hood sits in: its floor and lower walls lie at the
# back, near the bottom sheet, but face forward. Taken for top sheet by the way they face, they were laid over
# him beside his head and drawn to it: 82 faces there came out turned over (holes seen from outside) and the
# floor's black hem stood as 7-10 cm slivers stretched up to 33 times their drawn size, round the face. Every
# point of the bag (not of the hood) in it is bottom sheet, its drawn height over that kept: wholly so from the
# first to the second of each pair -- along the drawn bag, across it (out from its middle), forward (its depth) --
# and not at all beyond. (At the end of the bag its top sheet comes down nearly as deep, beside the pocket: taken
# for bottom sheet at once there, the cloth stood in a step with its faces lit from behind.)
POCKET = ((0.57, 0.62), (0.16, 0.30), (-0.13, -0.05))
# and it lies under his head, narrower by this share than the bag is wide there (spread to the bag's width it lay
# beside his head on the ground, its hem in slivers)
POCKET_NARROW = 0.5
# (B410) The bag's head-end corners on his shoulders, beside the hood: from the first to the second along the drawn
# bag this share of the top sheet's crumples is given back after it is rounded (SMOOTH). (Rounded wholly they lay as
# flat boards left and right of the hood, seen in game; the user's own picture of the old model shows crumpled cloth.)
CORNER = ((0.55, 0.62), 0.6)
# and so much of the drawn creases' height is kept there, from the first to the second along him (scan axes)
CORNER_RELIEF = ((0.64, 0.70), 1.0)
# and toward the bag's end, from the first to the second along the drawn bag, the cloth comes down to this share of
# its height over what he lies on
END_ROUND = ((0.58, 0.74), 0.1)
# (B410) The level that casts the shadow is brought inside the bag's cloth from the first to the second along him
# (scan axes), where the cloth is no further than the second number from it, in so many rounds, each moving a
# corner so much of what it needs, no corner further than the last: Fit.into_visual.
SHADOW_FIT = ((0.48, 0.56), 0.04, 40, 1.0, 0.05)
# (B410) The hood's crumples are rounded as the top sheet's are (SMOOTH): passes, lambda, mu.
HOOD_SMOOTH = (4, 0.5, -0.53)
HOOD_DRAWN = 0.10     # and lit as that rounded surface lies, with this much of the drawn normal's turn kept,
HOOD_FOLD = 70        # over the faces round a corner that turn less than this many degrees from its own
# (B452) What lies on the hood's cloth (its cord, the cord's lock, the toggles at its ends) lies on it: no ring of
# it nearer the cloth than the first, lifted along the cloth's own normal (that of the cloth under the cord for the
# third to both sides); beside a lifted place the lift falls off by the second (rise over run), so that the cord
# keeps its line. (Laid by its middle line, which is smoothed along
# it, the cord ran through the cloth's creases: both cords were under the cloth for 3 to 4 cm between the ring
# round his face and the lock, and the lock stood alone: "the draw cord is in loose pieces", seen in game.)
ON_CLOTH = (0.0005, 0.25, 0.04)
# (B452) The level that casts the shadow lies inside his head where his face is. Seen from in front of the
# opening of the hood, on the face's side of his head: every corner of it inside the middle line of the ring
# round the opening, or within the first number outside that line, is brought the second number inside his
# measured head; and no place of its faces further inside that line than the third (the ring is a tube 25 mm
# thick: what is nearer the line lies under it) is left nearer his head's surface than the fourth, inside
# (the corners of such a face that are no further outside the line than the fifth are brought in too). So it comes
# out of his skin under the ring and the hood, where the hood does shade him.
# (It lay 2.5 to 3.5 cm inside his head in the middle of the opening and rose to the hood from there: 976 places
# of it further inside the line than the ring is thick, up to 26 mm, were within 2 cm of his measured head's
# surface, the nearest 6 mm, more of them at his right temple. Where it came out of his skin short of the ring,
# the skin from there to the ring was in the hood's shadow though the sun shone on it: a dark sharp-edged piece
# on his forehead beside the ring, in every view, "bits of the hood cut through the forehead", seen in game.)
# (Not deeper where a face is still near: under his chin its faces go on to corners on his chest, and with their
# corners at his chin brought in up to 10 cm they lay flatter and passed nearer under the ring there, 4 mm inside
# his head for 17. What is left near lies within 11 mm of the line, under the ring, 11 mm inside his head or more.)
FACE_SHADOW = (0.015, 0.035, 0.008, 0.020, 0.040)
# Opened over his chest: the cover is cut at a fold line and what is taken off, the bottom sheet beside him and
# the kit's blanket are drawn new: tools/hpmk_opened.py.
INSIDE = (rb"acme_hpmk\data\hpmk_in_co.paa", rb"acme_hpmk\data\hpmk_in.rvmat")


# ---------------------------------------------------------------- the model file, kept as it is
def read(path):
    d = Path(path).read_bytes()
    count = struct.unpack_from("<I", d, 8)[0]
    c = 12
    levels = []
    for _ in range(count):
        assert d[c:c + 4] == b"P3DM"
        head = d[c:c + 28]
        _, _, npts, nnrm, nfaces, _ = struct.unpack_from("<6I", d, c + 4)
        c += 28
        pts = np.frombuffer(d, "<f4", npts * 4, c).reshape(npts, 4).copy()
        flags = np.frombuffer(d, "<u4", npts * 4, c).reshape(npts, 4)[:, 3].copy()
        c += npts * 16
        nrm = np.frombuffer(d, "<f4", nnrm * 3, c).reshape(nnrm, 3).copy()
        c += nnrm * 12
        faces = []
        for _ in range(nfaces):
            n = struct.unpack_from("<I", d, c)[0]
            vs = [list(struct.unpack_from("<IIff", d, c + 4 + 16 * j)) for j in range(n)]
            fl = struct.unpack_from("<I", d, c + 68)[0]
            e = d.index(0, c + 72)
            e2 = d.index(0, e + 1)
            faces.append([vs, fl, d[c + 72:e], d[e + 1:e2]])
            c = e2 + 1
        assert d[c:c + 4] == b"TAGG"
        c += 4
        tags = []
        while True:
            e = d.index(0, c + 1)
            name = d[c + 1:e].decode("latin1")
            size = struct.unpack_from("<I", d, e + 1)[0]
            tags.append((name, d[e + 5:e + 5 + size]))
            c = e + 5 + size
            if name == "#EndOfFile#":
                break
        res = struct.unpack_from("<f", d, c)[0]
        c += 4
        levels.append(dict(head=head, pts=pts[:, :3].astype(float), flags=flags, nrm=nrm.astype(float), faces=faces, tags=tags, res=res))
    return levels


def write(path, levels):
    b = bytearray(b"MLOD" + struct.pack("<II", 257, len(levels)))
    for lv in levels:
        b += b"P3DM" + struct.pack("<6I", 28, 256, len(lv["pts"]), len(lv["nrm"]), len(lv["faces"]), 0)
        for p, f in zip(lv["pts"], lv["flags"]):
            b += struct.pack("<3fI", p[0], p[1], p[2], int(f))
        for n in lv["nrm"]:
            b += struct.pack("<3f", *n)
        for vs, fl, tex, mat in lv["faces"]:
            b += struct.pack("<I", len(vs))
            for j in range(4):
                b += struct.pack("<IIff", *(vs[j] if j < len(vs) else (0, 0, 0.0, 0.0)))
            b += struct.pack("<I", fl) + tex + b"\0" + mat + b"\0"
        b += b"TAGG"
        for name, data in lv["tags"]:
            b += b"\x01" + name.encode("latin1") + b"\0" + struct.pack("<I", len(data)) + data
        b += struct.pack("<f", lv["res"])
    Path(path).write_bytes(bytes(b))


def selection(lv, name):
    """The weights a level gives its points for a bone: an array, 0..1."""
    out = np.zeros(len(lv["pts"]))
    for tag, data in lv["tags"]:
        if tag == name:
            raw = np.frombuffer(data, "u1", len(lv["pts"]))
            out = np.where(raw == 0, 0.0, np.where(raw == 1, 1.0, (256.0 - raw) / 255.0))
    return out


# ---------------------------------------------------------------- the casualty's outline, as a cloth lies on it
class Outline:
    """At stations along him the line a cloth pulled round him takes, a clearance off him: from the middle of
    his top round each side and under him."""

    def __init__(self, body, clear, pads=True):
        self.body = body
        self.y0 = H.FIRST - FOOT_END
        self.ys = np.arange(self.y0, FLAT_BY + 0.03, STEP)
        shoulders = [p for y in np.arange(SHOULDERS[0], SHOULDERS[1] + 1e-9, 0.01) for p in body.cut(y, 0.011)]
        feet = body.cut(H.FIRST + 0.02, 0.031)
        polys = []
        for y in self.ys:
            c = clear + H.FEET_MORE * H.step((H.FEET_FROM - y) / 0.12)
            if y < H.FIRST:
                # beyond his soles the bag comes down in a quarter round
                f = min(1.0, (H.FIRST - y) / FOOT_END)
                pts = [(x, z * (math.cos(f * math.pi / 2) * 0.9 + 0.1)) for x, z in feet]
            elif y <= SHOULDERS[1]:
                pts = body.cut(y, 0.021 if y < 0.60 else 0.011)
            else:
                # beside his neck and head the cloth lies on, sinking
                g = 1 - 0.67 * H.step((y - SHOULDERS[1]) / (FLAT_BY - SHOULDERS[1]))
                pts = [(x, z * g) for x, z in shoulders]
                c = clear * (0.45 + 0.55 * g)
            xs = [p[0] for p in pts]
            if H.HANDS[0] <= y <= H.HANDS[1]:
                pts = pts + [(min(xs) - HANDS_MORE, 0.03), (max(xs) + HANDS_MORE, 0.03), (min(xs) - HANDS_MORE, 0.09), (max(xs) + HANDS_MORE, 0.09)]
                xs = [p[0] for p in pts]
            # (The cloth turns under him below what he lies on, not at it: rounded in at that level it came 3 cm
            # closer to him just where his elbows and hands rest.)
            if pads and ELBOWS[0] <= y <= ELBOWS[1]:
                pts = pts + [(min(xs) - ELBOWS_MORE, 0.02), (max(xs) + ELBOWS_MORE, 0.02), (min(xs) - ELBOWS_MORE, 0.08), (max(xs) + ELBOWS_MORE, 0.08)]
                xs = [q[0] for q in pts]
            low = H.BOTTOM + c - 0.04
            pts = [(x, max(z, low)) for x, z in pts] + [(min(xs), low), (max(xs), low)]
            polys.append((H.grown(pts, c), (min(-H.SIDE_MOST, min(xs) - SIDE_LEAST), max(H.SIDE_MOST, max(xs) + SIDE_LEAST))))
        centres = np.array([[sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)] for poly, _ in polys])
        cx, cz = H.smooth(centres[:, 0], 3.0), H.smooth(centres[:, 1], 3.0)
        angles = np.linspace(0, 2 * math.pi, ROUND, endpoint=False)
        radii = np.zeros((len(self.ys), ROUND))
        for s, (poly, _) in enumerate(polys):
            inside = min(p[0] for p in poly) < cx[s] < max(p[0] for p in poly) and min(p[1] for p in poly) < cz[s] < max(p[1] for p in poly)
            if not inside:
                cx[s], cz[s] = centres[s]
            for k, a in enumerate(angles):
                radii[s, k] = H.reach(poly, (cx[s], cz[s]), a)
        # a tarp is stiff: along him it leaves a high place no steeper than this, and lies without steps
        # (not beyond his soles: there the bag comes down to close)
        raw = radii.copy()
        for s in range(len(self.ys)):
            if self.ys[s] >= H.FIRST:
                radii[s] = np.max(raw - DROP_ALONG * np.abs(self.ys - self.ys[s])[:, None], axis=0)
        own = self.ys >= H.FIRST
        for k in range(ROUND):
            radii[own, k] = np.maximum(radii[own, k], H.smooth(radii[own, k], 1.5))
        self.paths = []
        for s in range(len(self.ys)):
            x = np.clip(cx[s] + radii[s] * np.cos(angles), polys[s][1][0], polys[s][1][1])
            z = np.maximum(cz[s] + radii[s] * np.sin(angles), H.BOTTOM)
            ring = np.stack([x, z], axis=1)
            # from the middle of the top (straight over x = 0) round each side to the middle underneath
            top = max((k for k in range(ROUND) if z[k] > cz[s]), key=lambda k: -abs(x[k]))
            under = max((k for k in range(ROUND) if z[k] <= cz[s]), key=lambda k: -abs(x[k]))
            sides = {}
            for sign in (1, -1):
                line = [ring[top]]
                k = top
                step = 1 if ring[(top + 1) % ROUND][0] * sign > ring[top][0] * sign else -1
                while k != under:
                    k = (k + step) % ROUND
                    line.append(ring[k])
                line = np.array(line)
                length = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
                sides[sign] = (length, line)
            self.paths.append(sides)

    def station(self, s, u):
        """Where the cloth is at a station, a length u from the middle of his top (his left +), and which way
        is out of it there."""
        length, line = self.paths[s][1 if u >= 0 else -1]
        a = min(abs(u), length[-1] - 1e-6)
        k = int(np.searchsorted(length, a, side="right")) - 1
        k = max(0, min(len(line) - 2, k))
        f = (a - length[k]) / max(length[k + 1] - length[k], 1e-9)
        p = line[k] + (line[k + 1] - line[k]) * f
        t = line[min(k + 2, len(line) - 1)] - line[max(k - 1, 0)]
        t = t / (np.linalg.norm(t) or 1.0)
        # (out of the cloth: to the left of the way it runs on his left side, to the right on his right)
        n = np.array([-t[1], t[0]]) if u >= 0 else np.array([t[1], -t[0]])
        return p, n

    def lengths(self, sign, y):
        """At a place along him, on one side: how long the cloth's line is from the middle of his top to the
        middle underneath, and how much of it (from underneath) lies flat on what he lies on."""
        f = (min(max(y, self.ys[0]), self.ys[-1]) - self.ys[0]) / STEP
        s = min(int(f), len(self.ys) - 2)
        f -= s
        out = []
        for k in (s, s + 1):
            length, line = self.paths[k][sign]
            up = np.nonzero(line[:, 1] > H.BOTTOM + 0.003)[0]
            out.append((length[-1], length[-1] - length[up[-1]] if len(up) else length[-1]))
        return out[0][0] + (out[1][0] - out[0][0]) * f, out[0][1] + (out[1][1] - out[0][1]) * f

    def at(self, u, y):
        """The same at any place along him: the point (x, y, z) and the way out (x, 0, z)."""
        f = (min(max(y, self.ys[0]), self.ys[-1]) - self.ys[0]) / STEP
        s = min(int(f), len(self.ys) - 2)
        f -= s
        (p0, n0), (p1, n1) = self.station(s, u), self.station(s + 1, u)
        p, n = p0 + (p1 - p0) * f, n0 + (n1 - n0) * f
        n = n / (np.linalg.norm(n) or 1.0)
        return np.array([p[0], y, p[1]]), np.array([n[0], 0.0, n[1]])


def blurred(grid, sigma):
    """A grid smoothed (cells without a value take their neighbours')."""
    have = np.isfinite(grid)
    val = np.where(have, grid, 0.0)
    w = have.astype(float)
    r = int(sigma * 3)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    for axis in (0, 1):
        val = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), axis, val)
        w = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), axis, w)
    return val / np.maximum(w, 1e-9)


class Drawn:
    """What the fitting needs to know of the model as drawn (from its finest level)."""

    def __init__(self, lv, body, skin, scan_head):
        x, y, d = lv["pts"][:, 0], lv["pts"][:, 1], -lv["pts"][:, 2]
        fwd = point_normals(lv)[:, 0]
        hood = selection(lv, "head") + selection(lv, "neck1")
        front = (fwd > 0.3) & (hood < 0.5)
        # the top sheet's own smooth shape, on a grid of 2 cm
        self.x0, self.y0, self.cell = -0.60, -1.26, 0.02
        grid = np.full((62, 108), np.nan)
        for i in np.nonzero(front)[0]:
            a, b = int((x[i] - self.x0) / self.cell), int((y[i] - self.y0) / self.cell)
            if 0 <= a < 62 and 0 <= b < 108:
                grid[a, b] = d[i] if not np.isfinite(grid[a, b]) else max(grid[a, b], d[i])
        self.base = blurred(grid, 2.5)
        # how wide the bag is at each place along it
        self.wide = {}
        for i in np.nonzero(hood < 0.5)[0]:
            b = int(round(y[i] / 0.02))
            self.wide[b] = max(self.wide.get(b, 0.0), abs(x[i]))
        # his head in the model's rest position, as far out from its middle in every direction
        # (The rays saw his head from above and from the sides: nothing of the back of it, which he lies on. Seen in
        # game: a hood drawn in to that alone left his crown and the back of his head bare. So at every station
        # along his head its whole outline is taken: the hull of what was measured there, down to what he lies on.)
        cloud = []
        last = max(at for (kind, j), (at, pts) in body.cuts.items() if kind == "hscan" and pts)
        for (kind, j), (at, pts) in body.cuts.items():
            if kind == "hscan" and at >= 0.705 and pts:
                xs = [q[0] for q in pts]
                ring = H.hull(list(pts) + [(min(xs) * 0.8, 0.0), (max(xs) * 0.8, 0.0)])
                for (x1, z1), (x2, z2) in zip(ring, ring[1:] + ring[:1]):
                    steps = max(1, int(math.hypot(x2 - x1, z2 - z1) / 0.006))
                    cloud += [(x1 + (x2 - x1) * k / steps, at, z1 + (z2 - z1) * k / steps) for k in range(steps)]
                if at >= last - 0.011:
                    # his crown: the same outline, closing over 2 cm beyond the last station that met him
                    mx, mz = sum(q[0] for q in ring) / len(ring), sum(q[1] for q in ring) / len(ring)
                    for f, far in ((0.7, 0.008), (0.35, 0.016), (0.0, 0.02)):
                        cloud += [(mx + (qx - mx) * f, at + far, mz + (qz - mz) * f) for qx, qz in ring]
        back = np.linalg.inv(scan_head)
        rest = np.array([(back @ np.append(skin.to_tool(p), 1.0))[:3] for p in cloud])
        self.middle = (rest.min(axis=0) + rest.max(axis=0)) / 2
        self.head = self.sphere(rest, np.max)
        hx = np.stack([x, -d, y], axis=1)[(hood > 0.5) & (y > HOOD_FROM[1])]
        self.hood = self.sphere(hx, np.mean)
        print("   his head in the rest position: middle %s, %.3f to %.3f out; the drawn hood there %.3f to %.3f out" % (
            np.round(self.middle, 3), np.nanmin(self.head), np.nanmax(self.head), np.nanmin(self.hood), np.nanmax(self.hood)))

    def bin(self, v):
        r = np.linalg.norm(v) or 1e-9
        return int((math.acos(max(-1.0, min(1.0, v[2] / r))) / math.pi) * 11.999), int(((math.atan2(v[1], v[0]) + math.pi) / (2 * math.pi)) * 23.999)

    def at(self, grid, v):
        """A grid of directions (sphere) read at a direction, between the middles of its cells: smooth from one cell
        to the next. (B410: read cell by cell, a point of the hood on one side of a cell's border was set up to
        3 cm further out than its neighbour on the other side; the hood's crumples and the elastic ring round
        his face stood in steps and sawteeth there, faces turned over.)"""
        r = np.linalg.norm(v) or 1e-9
        fa = math.acos(max(-1.0, min(1.0, v[2] / r))) / math.pi * 12 - 0.5
        fb = (math.atan2(v[1], v[0]) + math.pi) / (2 * math.pi) * 24 - 0.5
        fa = min(max(fa, 0.0), 11.0)
        a0 = min(int(math.floor(fa)), 10)
        b0 = int(math.floor(fb))
        ta, tb = fa - a0, fb - b0
        b0, b1 = b0 % 24, (b0 + 1) % 24
        return ((grid[a0, b0] * (1 - tb) + grid[a0, b1] * tb) * (1 - ta)
                + (grid[a0 + 1, b0] * (1 - tb) + grid[a0 + 1, b1] * tb) * ta)

    def at_all(self, grid, vs):
        """(B452) at() for many directions at once (vs: n by 3)."""
        r = np.maximum(np.linalg.norm(vs, axis=1), 1e-9)
        fa = np.clip(np.arccos(np.clip(vs[:, 2] / r, -1.0, 1.0)) / math.pi * 12 - 0.5, 0.0, 11.0)
        fb = (np.arctan2(vs[:, 1], vs[:, 0]) + math.pi) / (2 * math.pi) * 24 - 0.5
        a0 = np.minimum(np.floor(fa).astype(int), 10)
        b0 = np.floor(fb).astype(int)
        ta, tb = fa - a0, fb - b0
        b0, b1 = b0 % 24, (b0 + 1) % 24
        return ((grid[a0, b0] * (1 - tb) + grid[a0, b1] * tb) * (1 - ta)
                + (grid[a0 + 1, b0] * (1 - tb) + grid[a0 + 1, b1] * tb) * ta)

    def sphere(self, points, pick):
        """How far out a cloud of points is from the head's middle, by direction (12 by 24), every direction filled."""
        cells = {}
        for p in points:
            v = p - self.middle
            cells.setdefault(self.bin(v), []).append(np.linalg.norm(v))
        grid = np.full((12, 24), np.nan)
        for (a, b), vals in cells.items():
            grid[a, b] = pick(vals)
        while np.isnan(grid).any():
            new = grid.copy()
            for a in range(12):
                for b in range(24):
                    if np.isnan(grid[a, b]):
                        near = [grid[aa, bb % 24] for aa in (a - 1, a, a + 1) if 0 <= aa < 12 for bb in (b - 1, b, b + 1)]
                        near = [v for v in near if not np.isnan(v)]
                        if near:
                            new[a, b] = np.mean(near)
            grid = new
        # (smoothed a little round the head)
        out = grid.copy()
        for a in range(12):
            for b in range(24):
                near = [grid[aa, bb % 24] for aa in (a - 1, a, a + 1) if 0 <= aa < 12 for bb in (b - 1, b, b + 1)]
                out[a, b] = 0.5 * grid[a, b] + 0.5 * np.mean(near)
        return out

    def smooth_depth(self, x, y):
        a = min(max((x - self.x0) / self.cell, 0), 60.999)
        b = min(max((y - self.y0) / self.cell, 0), 106.999)
        i, j = int(a), int(b)
        fa, fb = a - i, b - j
        g = self.base
        return (g[i, j] * (1 - fa) + g[i + 1, j] * fa) * (1 - fb) + (g[i, j + 1] * (1 - fa) + g[i + 1, j + 1] * fa) * fb

    def half_width(self, y):
        b = int(round(y / 0.02))
        return max(self.wide.get(b, 0.0), self.wide.get(b - 1, 0.0), self.wide.get(b + 1, 0.0), 0.05)


def parts(lv):
    """The parts a level is made of: sets of points that hang together by faces or lie at the same place."""
    n = len(lv["pts"])
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    same = {}
    for i, q in enumerate(lv["pts"]):
        k = tuple(np.round(q, 4))
        if k in same:
            parent[find(i)] = find(same[k])
        else:
            same[k] = i
    for vs, fl, tex, mat in lv["faces"]:
        for v in vs[1:]:
            parent[find(v[0])] = find(vs[0][0])
    out = {}
    for i in range(n):
        out.setdefault(find(i), []).append(i)
    return sorted(out.values(), key=len, reverse=True)


def hood_cap(lv, hood):
    """The points of the hood's cap: the biggest part of the level that is all hood."""
    whole = [ids for ids in parts(lv) if all(hood[i] > 0.5 for i in ids)]
    return set(whole[0]) if whole else set()


def in_bytes(w):
    """(B410) Bone weights as the model file can hold them (whole 255ths, H.p3d_skinned.weight_byte), adding up to
    exactly one. Rounded one by one they added up to one and a 255th off, and the game's pose put a point up to
    4.8 mm off where it was laid, the further from his middle the more: enough to fold the hood's 3 mm cord over."""
    units = [v * 255.0 for _, v in w]
    whole = [int(math.floor(u)) for u in units]
    for k in sorted(range(len(w)), key=lambda k: -(units[k] - whole[k]))[:255 - sum(whole)]:
        whole[k] += 1
    return [(bone, u / 255.0) for (bone, _), u in zip(w, whole) if u > 0]


def split_in_four(lv):
    """(B410) A level with each face split in four by the middles of its edges (and of a four-cornered face): still
    closed, every new point weighted as the mean of the two (four) it lies between. For the level that casts the
    shadow, which has no picture and whose edges are not marked."""
    pts = [tuple(p) for p in lv["pts"]]
    flags = list(lv["flags"])
    sel = {name: list(selection(lv, name)) for name, data in lv["tags"] if not name.startswith("#")}
    mids = {}

    def middle(ids):
        key = tuple(sorted(ids))
        if key not in mids:
            mids[key] = len(pts)
            pts.append(tuple(np.mean([lv["pts"][i] for i in ids], axis=0)))
            flags.append(flags[ids[0]])
            for w in sel.values():
                w.append(float(np.mean([w[i] for i in ids])))
        return mids[key]
    faces = []
    for vs, fl, tex, mat in lv["faces"]:
        ids = [v[0] for v in vs]
        nr = vs[0][1]
        m = [middle((ids[k], ids[(k + 1) % len(ids)])) for k in range(len(ids))]
        if len(ids) == 3:
            parts_ = [(ids[0], m[0], m[2]), (m[0], ids[1], m[1]), (m[2], m[1], ids[2]), (m[0], m[1], m[2])]
        else:
            c = middle(tuple(ids))
            parts_ = [(ids[0], m[0], c, m[3]), (m[0], ids[1], m[1], c), (c, m[1], ids[2], m[2]), (m[3], c, m[2], ids[3])]
        faces += [[[[i, nr, 0.0, 0.0] for i in f], fl, tex, mat] for f in parts_]
    n = len(pts)
    tags = []
    for name, data in lv["tags"]:
        if name in sel:
            blob = bytearray(H.p3d_skinned.weight_byte(w) for w in sel[name])
            blob += bytes(len(faces))
            tags.append((name, bytes(blob)))
        elif name == "#SharpEdges#":
            tags.append((name, b""))
        else:
            tags.append((name, data))
    return dict(head=lv.get("head"), pts=np.array(pts, float), flags=np.array(flags, lv["flags"].dtype),
                nrm=lv["nrm"], faces=faces, tags=tags, res=lv["res"])


def tube(lv, ids):
    """Whether a part of a level is closed: every edge of its faces between two of them."""
    members = set(ids)
    used = {}
    for vs, fl, tex, mat in lv["faces"]:
        if vs[0][0] in members:
            for a in range(len(vs)):
                e = tuple(sorted((vs[a][0], vs[(a + 1) % len(vs)][0])))
                used[e] = used.get(e, 0) + 1
    return bool(used) and all(c == 2 for c in used.values())


def along_tube(lv, ids, values, passes=40):
    """Values given to the points of a tube (in the order of ids), smoothed over it until each ring of it has one:
    each pass takes what differs round a ring of eight to 0.85 of itself, and hardly what differs along it."""
    members = set(ids)
    pos = {i: k for k, i in enumerate(ids)}
    near = [set() for _ in ids]
    for vs, fl, tex, mat in lv["faces"]:
        if vs[0][0] in members:
            for v in vs:
                near[pos[v[0]]].update(pos[w[0]] for w in vs if w[0] != v[0])
    nb = [np.array(sorted(b), int) for b in near]
    q = np.array(values, float)
    for _ in range(passes):
        q = q + 0.5 * (np.array([q[b].mean(axis=0) if len(b) else q[k] for k, b in enumerate(nb)]) - q)
    return q


def middle_line(lv, ids):
    """For every point of a tube its ring's middle (across, along, forward as drawn). (Fifteen passes: a ring of
    eight is taken in to a tenth of its size, the ends of a cord hardly. With forty the cord's middle line was a
    third shorter than the cord, and its ends, turned with it on so long a lever, folded over.)"""
    q = along_tube(lv, ids, np.stack([lv["pts"][ids, 0], lv["pts"][ids, 1], -lv["pts"][ids, 2]], axis=1), 15)
    return {i: q[k] for k, i in enumerate(ids)}


def nearest_on(p, a, b, c):
    """(B452) The point of each triangle (corners a, b, c: n by 3) that is nearest to p."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(axis=1), (ac * ap).sum(axis=1)
    bp = p - b
    d3, d4 = (ab * bp).sum(axis=1), (ac * bp).sum(axis=1)
    cp = p - c
    d5, d6 = (ab * cp).sum(axis=1), (ac * cp).sum(axis=1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    safe = lambda v: np.where(np.abs(v) < 1e-30, 1e-30, v)
    den = safe(va + vb + vc)
    out = a + ab * (vb / den)[:, None] + ac * (vc / den)[:, None]          # on the face
    for where, q in (                                                     # (the later ones overrule)
            ((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0), b + (c - b) * ((d4 - d3) / safe((d4 - d3) + (d5 - d6)))[:, None]),
            ((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + ac * (d2 / safe(d2 - d6))[:, None]),
            ((d6 >= 0) & (d5 <= d6), c),
            ((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + ab * (d1 / safe(d1 - d3))[:, None]),
            ((d3 >= 0) & (d4 <= d3), b),
            ((d1 <= 0) & (d2 <= 0), a)):
        out[where] = q[where]
    return out


def off_cloth(lv, target, tubes, points):
    """(B452) How far each of the points stands off the cloth (as laid; under it: less than nothing) and the
    cloth's normal there, pointing out. The cloth: every face that is not of the closed tubes."""
    members = {i for ids in tubes for i in ids}
    tris = np.array([(vs[0][0], vs[k][0], vs[k + 1][0]) for vs, fl, tex, mat in lv["faces"] if vs[0][0] not in members
                     for k in range(1, len(vs) - 1)], int).reshape(-1, 3)
    lo, hi = target[points].min(axis=0) - 0.05, target[points].max(axis=0) + 0.05
    q = target[tris]
    tris = tris[((q.min(axis=1) < hi) & (q.max(axis=1) > lo)).all(axis=1)]
    a, b, c = (target[tris[:, k]] for k in range(3))
    out = np.cross(b - a, c - a)
    size = np.linalg.norm(out, axis=1)
    a, b, c, out = a[size > 1e-12], b[size > 1e-12], c[size > 1e-12], out[size > 1e-12] / size[size > 1e-12][:, None]
    # which side of the cloth is out: away from his middle line
    away = (a + b + c) / 3 - np.array([0.0, 0.0, 0.09])
    away[:, 1] = 0.0
    out[(out * away).sum(axis=1) < 0] *= -1
    off, normal = np.zeros(len(points)), np.zeros((len(points), 3))
    if not len(a):
        return off + 1.0, normal
    for k, i in enumerate(points):
        on = nearest_on(target[i], a, b, c)
        dist = np.linalg.norm(on - target[i], axis=1)
        j = int(dist.argmin())
        off[k] = dist[j] if (target[i] - on[j]) @ out[j] >= 0 else -dist[j]
        normal[k] = out[j]
    return off, normal


def set_on_cloth(lv, target, tubes):
    """(B452) The closed tubes of the hood that lie on its cloth (all but the biggest, the ring round his face) are
    set on it, ON_CLOTH: a cord ring by ring, a toggle whole, and what a toggle holds with it. target is changed.
    Returns how many pieces were lifted and the most any was."""
    ring = max(tubes, key=len)
    lying = [list(ids) for ids in tubes if ids is not ring]
    if not lying:
        return 0, 0.0
    drawn = lv["pts"]
    pieces, stiff, links = [], [], []
    for ids in lying:
        q = drawn[ids]
        if np.linalg.norm(q.max(axis=0) - q.min(axis=0)) < 0.03:
            stiff.append(len(pieces))
            pieces.append(ids)
            continue
        # a cord: its rings, in order along it (the points whose ring has the same middle)
        mid = along_tube(lv, ids, q, 40)
        s = (mid - mid.mean(axis=0)) @ np.linalg.svd(mid - mid.mean(axis=0))[2][0]
        first, last = len(pieces), None
        for k in np.argsort(s):
            if last is None or s[k] - last > 0.0005:
                pieces.append([])
            pieces[-1].append(ids[k])
            last = s[k]
        links += [(k, k + 1) for k in range(first, len(pieces) - 1)]
    centre = np.array([drawn[ids].mean(axis=0) for ids in pieces])
    far = np.full((len(pieces), len(pieces)), np.inf)
    np.fill_diagonal(far, 0.0)
    for k, j in links:
        far[k, j] = far[j, k] = np.linalg.norm(centre[k] - centre[j])
    for k in stiff:
        # a toggle and the rings of cord that run through it go together
        reach = np.linalg.norm(drawn[pieces[k]].max(axis=0) - drawn[pieces[k]].min(axis=0)) / 2 + 0.004
        for j in range(len(pieces)):
            if j not in stiff and np.linalg.norm(centre[k] - centre[j]) < reach:
                far[k, j] = far[j, k] = 0.0
    for m in range(len(pieces)):
        far = np.minimum(far, far[:, m:m + 1] + far[m:m + 1, :])
    points = [i for ids in pieces for i in ids]
    of = np.array([k for k, ids in enumerate(pieces) for _ in ids])
    lifted = np.zeros(len(pieces))
    for _ in range(12):
        off, normal = off_cloth(lv, target, tubes, points)
        need = np.array([max(0.0, ON_CLOTH[0] - off[of == k].min()) for k in range(len(pieces))])
        if need.max() < 1e-5:
            break
        lift = np.maximum((need[None, :] - ON_CLOTH[1] * far).max(axis=1), 0.0)
        # the way a piece is lifted: the cloth's normal under it and under the pieces up to ON_CLOTH's third along
        # the cord from it, the nearer the more. (Each ring along the normal under itself: two rings on the two
        # sides of a crease were lifted 40 degrees apart, and the cord had a step sideways of its own width beside
        # the lock, seen in the preview.)
        own = np.array([normal[of == k].sum(axis=0) for k in range(len(pieces))])
        own /= np.maximum(np.linalg.norm(own, axis=1), 1e-9)[:, None]
        way = np.maximum(1.0 - far / ON_CLOTH[2], 0.0) @ own
        way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
        for k, ids in enumerate(pieces):
            if lift[k] > 0:
                target[ids] += lift[k] * way[k]
        lifted += lift
    return int((lifted > 1e-5).sum()), float(lifted.max())


class Opening:
    """(B452) The opening of the hood round his face, from the middle line of the ring round it (as laid): its
    middle, the way it faces (away from the middle of his head) and how far the line is from the middle, by angle."""

    def __init__(self, line, head):
        self.centre = line.mean(axis=0)
        across, down, self.faces = np.linalg.svd(line - self.centre)[2]
        if self.faces @ (self.centre - head) < 0:
            self.faces = -self.faces
        self.axes = (across, down)
        self.head = head
        at = np.arctan2((line - self.centre) @ down, (line - self.centre) @ across)
        order = np.argsort(at)
        self.at, self.out = at[order], np.hypot((line - self.centre) @ across, (line - self.centre) @ down)[order]

    def beside(self, places):
        """How far outside the ring's middle line places are (n by 3), seen from in front of the opening (inside
        it: less than nothing); not a number for a place that is not on the face's side of his head."""
        places = np.asarray(places, float).reshape(-1, 3)
        q = places - self.centre
        x, y = q @ self.axes[0], q @ self.axes[1]
        out = np.hypot(x, y) - np.interp(np.arctan2(y, x), self.at, self.out, period=2 * math.pi)
        out[(places - self.head) @ self.faces <= 0] = np.nan
        return out


def point_normals(lv):
    """For every point: how far its surface faces forward (out of the front of the bag), and the mean normal."""
    acc = np.zeros((len(lv["pts"]), 3))
    for vs, fl, tex, mat in lv["faces"]:
        for point, normal, u, v in vs:
            acc[point] -= lv["nrm"][normal]       # (the file keeps normals pointing inward)
    acc /= np.maximum(np.linalg.norm(acc, axis=1), 1e-9)[:, None]
    return np.stack([-acc[:, 2], acc[:, 0], acc[:, 1]], axis=1)


class Fit:
    def __init__(self):
        self.body = H.Body()
        self.skin = H.Skin(self.body)
        self.wide_line = Outline(self.body, CLEAR)
        self.sked_line = Outline(self.body, CLEAR, pads=False)
        self.line = self.wide_line
        self.in_sked = False
        self.source = read(SOURCE)
        # (B410) the level that casts the shadow, its faces split in four: fine enough to be brought inside the
        # rounded cloth on his shoulders (Fit.into_visual), which its drawn faces, 20 cm across, spanned
        self.source = [split_in_four(lv) if 9000 < lv["res"] < 20000 else lv for lv in self.source]
        self.opened = {}
        self.visual = None    # the finest level last laid (as laid, and its faces): for the shadow's (into_visual)
        self.opening = None   # (B452) the opening of the hood round his face in that level: for the shadow's (face_free)
        # (B452) the elastic ring round his face in the drawing: the biggest closed tube of the hood. (Looked for
        # in the drawing, not in the level being laid: the opened bag's hood ends in a hem under his chin, which
        # cuts three points off the ring, and what is left of it is no closed tube.)
        hood = np.clip(selection(self.source[0], "head") + selection(self.source[0], "neck1"), 0, 1)
        rings = [ids for ids in parts(self.source[0])[1:] if len(ids) < len(hood) // 4 and all(hood[i] > 0.5 for i in ids)
                 and tube(self.source[0], ids)]
        self.ring = max(rings, key=len) if rings else None
        self.why = None       # a place (across, along, up): level() says what the drawn points next to it are
        # The stored surface scan was captured with the original lying head transform.
        # Fit cloth in that measured frame; the skinning pass below binds it to today's resting pose.
        names, frames = H.poses.read_rtm(H.poses.SOURCE)
        original = {name.lower(): frame for name, frame in zip(names, frames[0])}
        self.scan_skin = H.Skin(self.body, H.poses.pose_side(original, flat=False))
        self.scan_head = self.scan_skin.M["head"]
        self.drawn = Drawn(self.source[0], self.body, self.skin, self.scan_head)
        # along him: the drawn model's rest position against how he lies
        along = lambda bone: float(self.from_tool(self.scan_skin.posed(bone, self.skin.piv[bone]))[1])
        self.marks = [(END_DRAWN, H.FIRST - FOOT_END), (SOLES_DRAWN, H.FIRST), (0.0, along("pelvis")),
                      (float(self.skin.piv["neck"][2]), along("neck"))]
        print("   along him, drawn -> as he lies:", " ".join("%.3f->%.3f" % m for m in self.marks))

    def inside_head(self, places):
        """(B452) How far inside his measured head places are (n by 3: as laid, scan axes; outside it: less than
        nothing)."""
        places = np.asarray(places, float).reshape(-1, 3)
        tool = ((places + np.array([0.0, 0.0, H.DECK]) - self.body.origin) @ self.body.axes) * np.array([-1.0, -1.0, 1.0])
        rest = (np.hstack([tool, np.ones((len(tool), 1))]) @ np.linalg.inv(self.scan_head).T)[:, :3]
        v = rest - self.drawn.middle
        return self.drawn.at_all(self.drawn.head, v) - np.linalg.norm(v, axis=1)

    def from_tool(self, t):
        own = np.array([-t[0], -t[1], t[2]])
        return self.body.axes @ own + self.body.origin - np.array([0.0, 0.0, H.DECK])

    def along(self, y):
        m = self.marks
        if y >= m[-1][0]:
            return m[-1][1] + (y - m[-1][0])
        for (a0, b0), (a1, b1) in zip(m, m[1:]):
            if y <= a1:
                return b0 + (b1 - b0) * (y - a0) / (a1 - a0)
        return m[-1][1]

    def relief(self, Y):
        """How much of a drawn crease's height is kept at this place along him."""
        if self.in_sked:
            kept = RELIEF_SKED
        else:
            near = min(max(lo - Y, Y - hi, 0.0) for lo, hi in STRAPS_ACROSS)
            kept = RELIEF_STRAP + (RELIEF - RELIEF_STRAP) * H.step(near / STRAP_EASE)
        # (B410) on his shoulders beside the hood (CORNER), no strap: more of it. (Not in a SKED: its chest strap
        # runs over his shoulders there, laid on the bag as it was: tools/build_sked_strap_hpmk.py.)
        if self.in_sked:
            return kept
        at = H.step((Y - CORNER_RELIEF[0][0]) / (CORNER_RELIEF[0][1] - CORNER_RELIEF[0][0]))
        return kept + (max(kept, CORNER_RELIEF[1]) - kept) * at

    def laid(self, x, y, d, facing, folded=None, press=1.0, sink=0.0, pocket=0.0, rounded=False):
        t = self.laid_flat(x, y, d, facing, folded, press, sink, pocket)
        if rounded and t[2] > 0.0 and not self.in_sked:
            # (B410, END_ROUND) toward the bag's end beside the hood the cloth comes down to what he lies on
            t[2] *= 1.0 - (1.0 - END_ROUND[1]) * H.step((y - END_ROUND[0][0]) / (END_ROUND[0][1] - END_ROUND[0][0]))
        return t

    def laid_flat(self, x, y, d, facing, folded=None, press=1.0, sink=0.0, pocket=0.0):
        """Where a point of the drawn bag (across, along, forward; how far its surface faces forward) comes to
        lie on him, in the scan's axes. press: the share of a crease's height it keeps; sink: how far it lies
        off the cloth's line besides (minus: closer to him); pocket: how much of it at least is bottom sheet
        (the pocket at the head end, POCKET), lying its drawn height over that."""
        Y = self.along(y)
        base = self.drawn.smooth_depth(x, y)
        u = x
        off = 0.0
        if folded is not None:
            u, y_f, off = folded
            Y = self.along(y_f)
        # Where the drawn bag is not wide enough to reach down to what he lies on (at his elbows: its edge ended a
        # hand over the ground and his elbow showed under it, seen in game on both litters and on the ground), the
        # top sheet is let out sideways just enough to reach it and turn under by 4 cm.
        side = 1 if u >= 0 else -1
        whole_s, flat_s = self.line.lengths(side, Y)
        if Y <= SHOULDERS[1]:
            u *= max(1.0, (whole_s - flat_s + 0.04) / self.drawn.half_width(y if folded is None else folded[1]))
        top, out = self.line.at(u, Y)
        if facing > 0.3:
            share, stands = 0.0, min(max((d - base) * self.relief(Y), LEAST - CLEAR), MOST)
        elif facing < -0.3:
            share, stands = 1.0, 0.0
        else:
            share, stands = min(1.0, max(0.0, (base - d) / max(base - BACK, 0.02))), 0.0
        share = max(share, pocket)
        top = top + out * (stands * press + off + sink)
        if share == 0.0:
            return top
        # The bottom sheet lies under him, from the middle outward to where his sides come down. Beyond his soles
        # it is tucked back under his heels (lying on flat there it stood out past the end of a litter's deck as a
        # dark board, seen in game).
        sign = 1 if x >= 0 else -1
        wide = self.drawn.half_width(y)
        whole, flat = self.line.lengths(sign, Y)
        reach = flat
        here, out_here = self.line.at(sign * (whole - reach * min(1.0, abs(x) / wide) * (1 - POCKET_NARROW * pocket)), Y)
        under = here - out_here * 0.006
        under[1] = max(Y, H.FIRST + 0.02)
        under[2] = max(under[2], H.BOTTOM - 0.003) if under[2] > H.BOTTOM + 0.004 else H.BOTTOM - 0.003
        if pocket > 0:
            under[2] += max(d - BACK, 0.0)
        return top + (under - top) * share

    def hood(self, rest, kept=CRUMPLE_KEPT, clear=HOOD_CLEAR):
        """A point of the drawn hood (rest position, the pose's working axes), drawn in to his head. kept: the
        share of the drawn crumples it keeps; clear: how far off his head its smooth shape is."""
        v = rest - self.drawn.middle
        r = np.linalg.norm(v) or 1e-9
        head, drawn = self.drawn.at(self.drawn.head, v), self.drawn.at(self.drawn.hood, v)
        # (never closer than HOOD_LEAST, and nothing of it, its string either, further off than MOST)
        new = min(max(head + clear + (r - drawn) * kept, head + min(HOOD_LEAST, clear)), head + clear + MOST * kept / CRUMPLE_KEPT)
        return self.drawn.middle + v * (new / r)

    def level(self, lv, opened=False, sked=False, detail=1, shadow_open=False):
        self.line = self.sked_line if sked else self.wide_line
        self.in_sked = sked
        kind = None
        if opened:
            # the cover is cut clean along the fold line (tools/hpmk_opened.py)
            hood0 = np.clip(selection(lv, "head") + selection(lv, "neck1"), 0, 1)
            kind0 = O.kinds(lv, parts, hood0)
            f0 = point_normals(lv)[:, 0]
            f0[kind0 > 0] = 1.0
            q0 = lv["pts"]
            top0 = [hood0[i] < 0.5 and (f0[i] > -0.3 or self.drawn.smooth_depth(q0[i, 0], q0[i, 1]) + q0[i, 2] < 0.015)
                    for i in range(len(q0))]
            # (Of the cover: everything but what faces backward and lies deeper than the cover's own smooth shape.
            # The walls of the drawn bag's opening round his neck, which face sideways half way down to the
            # bottom sheet, were taken for bottom sheet at first: they stayed when the cover was taken off and
            # stood over his chest and beside his throat in pieces, found by casting the camera's ray through them.)
            first = lv is self.source[0]
            lv, kind, counts = O.clipped(lv, kind0, top0)
            if sked not in self.opened:
                self.opened[sked] = O.Opened(self, sked)
            op = self.opened[sked]
            if first:
                print("   opened: %d faces of the cover taken off, %d cut at the fold; the cut comes down at %.3f (his left) and %.3f along him" % (
                    counts[0], counts[1], op.cut_l, op.cut_r))
        P = lv["pts"]
        x, y, d = P[:, 0], P[:, 1], -P[:, 2]
        facing = point_normals(lv)[:, 0]
        w_head, w_neck = selection(lv, "head"), selection(lv, "neck1")
        hood = np.clip(w_head + w_neck, 0, 1)
        n = len(P)
        # What is sewn or stuck on the bag (its label, the hood's cord and toggles) lies on the top sheet whole:
        # every point of it, whichever way its own surface faces. (Seen in game: the underside of the label's
        # rolled edge was taken for bottom sheet and lay at the ground beside his elbow, a white lump.)
        if kind is None:
            for ids in parts(lv)[1:]:
                facing[ids] = 1.0
        else:
            facing[kind > 0] = 1.0
        target = np.zeros((n, 3))
        folded = np.zeros(n, bool)
        if opened:
            # near the fold the cover lies down on the blanket, and under the flap its creases are pressed flat
            press, sink, dist = op.treat(x, y, facing, hood, kind, CLEAR)
        # the pocket the hood sits in is bottom sheet (POCKET), at its drawn height over that
        pocket = np.array([0.0 if hood[i] >= 0.5 or (kind is not None and kind[i] != 0) else
                           H.step((y[i] - POCKET[0][0]) / (POCKET[0][1] - POCKET[0][0]))
                           * H.step((POCKET[1][1] - abs(x[i])) / (POCKET[1][1] - POCKET[1][0]))
                           * H.step((POCKET[2][1] - d[i]) / (POCKET[2][1] - POCKET[2][0])) for i in range(n)])
        # Opened, the hood is a thing of its own: all of it goes with his head and is drawn in to it, down to
        # where it ends under his chin. (On the closed bag its lower part lies on the cover.)
        of_hood = (O.kinds(lv, parts, hood) == 2) if shadow_open else np.zeros(n, bool)
        # (The hood's part of the shadow's level is drawn as a box 80 cm wide. Half bound to his head it stood
        # 25 cm out on both sides of it, hidden under the closed bag's head end; with that gone it cast the
        # shadow of a sheet beside his head, seen in game. Opened, it is drawn in to his head whole.)
        own_hood = (kind == 2) if opened else (of_hood & (hood >= 0.5))
        folded = own_hood.copy()
        # The level that casts the shadow, for the opened bag: what is taken off (his chest's cover, the bag's
        # head end, what hangs from the hood) is drawn together into a point inside him, and the faces that lose
        # their size by it are left out below: the shape stays closed and ends at the fold. (Left as the closed
        # bag's it stood 3 cm over his chest: the blanket under it lay in its shadow but for the patches that
        # reached out of it, light blotches on a dark blanket, seen in game and taken for glare at first. Drawn
        # in by a share only, its head end cast a shadow of the bag's shape beside his head.)
        together = {}

        def place(i, xi, yi, di):
            """Where point i comes to lie (scan axes), were it drawn at (across xi, along yi, forward di)."""
            plain = hood[i] < 0.5 and not own_hood[i]
            if opened:
                t = self.laid(xi, yi, di, facing[i], None, press[i], sink[i], pocket=pocket[i], rounded=plain)
            else:
                t = self.laid(xi, yi, di, facing[i], pocket=pocket[i], rounded=plain)
            if hood[i] > 0 or own_hood[i]:
                rest = np.array([xi, -di, yi])
                with_head = 1.0 if own_hood[i] else H.step((yi - HOOD_FROM[0]) / (HOOD_FROM[1] - HOOD_FROM[0])) * hood[i]
                if with_head > 0:
                    if shadow_open:
                        drawn_in = self.hood(rest, 0.0, 0.004)
                    elif own_hood[i]:
                        # Its lower edge, under his chin, is an elastic hem: smooth and close. (With the crumples
                        # of the rest it hung there in points, over the padded strips: seen in game.)
                        e = H.step((yi - O.CHIN) / 0.06)
                        drawn_in = self.hood(rest, 0.12 + (CRUMPLE_KEPT - 0.12) * e, 0.014 + (HOOD_CLEAR - 0.014) * e)
                    else:
                        drawn_in = self.hood(rest)
                    posed = self.from_tool((self.scan_head @ np.append(drawn_in, 1.0))[:3])
                    # (The hood lies on what he lies on, not under it: sunk as the bag's bottom sheet is, its inside
                    # under his head was not there to see, and looking into the hood from above one saw the
                    # ground between his crown and its rim.)
                    posed[2] = max(posed[2], 0.005)
                    t = t + (posed - t) * with_head
            return t

        for i in range(n):
            if not opened and shadow_open and hood[i] < 0.5 and (of_hood[i] or (O.FOLD.dist(x[i], y[i]) > 0 and (facing[i] > -0.3 or y[i] >= O.SHADOW_BACK))):
                to = O.SHADOW_NECK if of_hood[i] else O.SHADOW_CHEST
                target[i] = (0.0, to[0], to[1])
                together.setdefault(to, []).append(i)
                hood[i] = 0.0
            else:
                target[i] = place(i, x[i], y[i], d[i])
        # (B410) The closed tubes of the hood (the elastic ring round his face, the cord and its toggles) are laid
        # whole: each ring of a tube goes where its middle line goes, turned as the cloth round it turns but not
        # squashed. (Point by point, the hood's pull toward his head and its least and most room off it pressed
        # their outer and inner sides together: the ring folded flat, its faces at up to 160 degrees, and the
        # cord's faces turned over.)
        shut_hood, hood_tubes = set(), []
        if not shadow_open and lv["res"] < 1000:
            for ids in parts(lv)[1:]:
                if len(ids) > len(P) // 4 or not all(hood[i] > 0.5 or own_hood[i] for i in ids):
                    continue
                if not tube(lv, ids):
                    continue
                shut_hood |= set(ids)
                hood_tubes.append(ids)
                # (one share of the hood for the whole of it: the cord's points went with his head by shares from
                # 0.7 to 1, and its rings were twisted apart)
                hood[ids] = hood[ids].mean()
                for i in ids:
                    target[i] = place(i, x[i], y[i], d[i])
                mid = middle_line(lv, ids)
                # turned as the cloth there turns: across and along as laid (over a centimetre, smoothed along
                # the tube: the cloth's line is drawn station by station a centimetre apart, and over 2 mm the cord
                # turned this way and that, its faces folded), forward square to both (how far forward it stands
                # is held between LEAST and MOST, which says nothing of a turn)
                at = np.array([place(i, *mid[i]) for i in ids])
                jx = np.array([place(i, *(mid[i] + (0.01, 0, 0))) for i in ids]) - at
                jy = np.array([place(i, *(mid[i] + (0, 0.01, 0))) for i in ids]) - at
                jx, jy = along_tube(lv, ids, jx, 10), along_tube(lv, ids, jy, 10)
                at = along_tube(lv, ids, at, 10)       # (its middle line likewise: laid station by station it kinked)
                whole = []
                for k, i in enumerate(ids):
                    ax = jx[k] / (np.linalg.norm(jx[k]) or 1.0)
                    ay = jy[k] - (jy[k] @ ax) * ax
                    ay = ay / (np.linalg.norm(ay) or 1.0)
                    turn = np.stack([ax, ay, np.cross(ax, ay)], axis=1)
                    whole.append(at[k] + turn @ (np.array([x[i], y[i], d[i]]) - mid[i]))
                whole = np.array(whole)
                # (and the whole of it where its points laid one by one would have it on the average: the cord lies
                # on the cloth as before, not sunk into it by its own thickness)
                target[ids] = whole + (target[ids] - whole).mean(axis=0)
        # (B410) The bag's head-end corners beside the hood come down to what he lies on toward the bag's end (a
        # rounded edge), not standing at the height of his shoulders to the end and dropping there in a wall: drawn
        # as a low flat shelf, they lay as boards left and right of the hood, seen in game.
        # (Done in laid(), so that the cloth's normals turn with it.)
        if sked:
            for i in range(n):
                target[i] = H.held_in_sked(H.in_sked(list(target[i]), self.body))
        # The top sheet's creases rounded (SMOOTH): every point of the bag's cover that is not of the hood, not of
        # the bottom sheet under him and not drawn together for the shadow, among neighbours that are so too.
        cover = (hood < 0.5) & ~own_hood & (facing > -0.3) & (pocket < 0.5)     # (B410: not the pocket's floor)
        for to, ids in together.items():
            cover[ids] = False
        near = [set() for _ in range(n)]
        for vs, fl, tex, mat in lv["faces"]:
            ids = [v[0] for v in vs]
            for a in ids:
                near[a].update(b for b in ids if b != a)
        inner = [i for i in range(n) if cover[i] and near[i] and all(cover[b] for b in near[i])]
        nb = [np.array(sorted(near[i])) for i in inner]
        inner = np.array(inner, int)
        passes, lam, mu = SMOOTH
        # (not the level that casts the shadow: coarse, smoothed on its own it stood out of the smoothed bag in
        # places and shaded it in dark patches, seen in game; it is drawn a little inside the bag instead, below)
        shadow_level = lv["res"] >= 1000
        if shadow_level:
            passes = 0
        unsmoothed = target.copy()
        for _ in range(passes):
            for f in (lam, mu):
                mean = np.array([target[b].mean(axis=0) for b in nb]) if len(inner) else np.zeros((0, 3))
                target[inner] = target[inner] + f * (mean - target[inner])
        # (B410) beside the hood, on his shoulders, the drawn crumples are kept in part (CORNER)
        if passes and len(inner) and not sked:
            keep = np.array([CORNER[1] * H.step((y[i] - CORNER[0][0]) / (CORNER[0][1] - CORNER[0][0])) for i in inner])
            target[inner] = target[inner] + keep[:, None] * (unsmoothed[inner] - target[inner])
        # (B410) The hood's cap is rounded the same way, its edges kept where they are, and nowhere nearer his
        # head than HOOD_LEAST: drawn in to his head its crumples met at ridges up to 170 degrees, sharpened by
        # 30 degrees and more at 430 edges ("really sharp and jagged edges, especially around the hood area",
        # 2026-11-28). Its points and those of its tubes are then lit as the rounded surface lies (below).
        soft, capset = set(), set()
        if not shadow_level:
            capset = hood_cap(lv, hood)
            ends = {}
            for vs, fl, tex, mat in lv["faces"]:
                if vs[0][0] in capset:
                    for a in range(len(vs)):
                        e = tuple(sorted((vs[a][0], vs[(a + 1) % len(vs)][0])))
                        ends[e] = ends.get(e, 0) + 1
            rim = {i for e, c in ends.items() if c == 1 for i in e}
            inner_h = np.array([i for i in sorted(capset) if i not in rim and near[i] and all(b in capset for b in near[i])], int)
            nb_h = [np.array(sorted(near[i])) for i in inner_h]
            for _ in range(HOOD_SMOOTH[0]):
                for f in HOOD_SMOOTH[1:]:
                    mean = np.array([target[b].mean(axis=0) for b in nb_h]) if len(inner_h) else np.zeros((0, 3))
                    target[inner_h] = target[inner_h] + f * (mean - target[inner_h])
            back_head = np.linalg.inv(self.scan_head)
            for i in inner_h:
                rest = (back_head @ np.append(self.skin.to_tool(target[i]), 1.0))[:3]
                v = rest - self.drawn.middle
                r = np.linalg.norm(v) or 1e-9
                least = self.drawn.at(self.drawn.head, v) + HOOD_LEAST
                if r < least and target[i][2] > 0.006:
                    target[i] = self.from_tool((self.scan_head @ np.append(self.drawn.middle + v * (least / r), 1.0))[:3])
            soft = capset | shut_hood
            if sked:
                for i in inner_h:
                    target[i] = H.held_in_sked(H.in_sked(list(target[i]), self.body))
        if sked:
            for i in inner:
                target[i] = H.held_in_sked(H.in_sked(list(target[i]), self.body))
        # (B452) The cloth lies as it will: the hood's cord, its lock and its toggles are set on it (ON_CLOTH).
        if len(hood_tubes) > 1:
            count, most = set_on_cloth(lv, target, hood_tubes)
            if count and lv["res"] == self.source[0]["res"]:
                print("   %d pieces of the hood's cord and toggles lifted onto the cloth, by up to %.1f mm" % (count, most * 1000))
        if lv["res"] == self.source[0]["res"]:
            # (the opening of the hood as it lies: the drawn points come first in an opened level too)
            self.opening = None if self.ring is None else Opening(
                along_tube(self.source[0], self.ring, target[self.ring], 40),
                self.from_tool((self.scan_head @ np.append(self.drawn.middle, 1.0))[:3]))
        # The smoothed points are lit as the smoothed surface lies: each one's normal is the mean of its faces' (as
        # laid, scan axes), with a little of the drawn one's turn kept for the cloth's texture (SMOOTH_DRAWN). (With
        # the drawn normals alone the flattened creases still shaded as sharp ones: dark blotches, seen in game.)
        smoothed = set(inner.tolist())
        geom = np.zeros((n, 3))
        for vs, fl, tex, mat in lv["faces"]:
            ids = [v[0] for v in vs]
            q = target[ids]
            for k in range(1, len(ids) - 1):
                c = np.cross(q[k] - q[0], q[k + 1] - q[0])
                for a in (ids[0], ids[k], ids[k + 1]):
                    geom[a] += c
        if shadow_level:
            # the shadow's cover SHADOW_IN inside the bag's: along its own normal, toward his middle
            for i in np.nonzero(cover)[0]:
                g = geom[i]
                if np.linalg.norm(g) < 1e-12:
                    continue
                g = g / np.linalg.norm(g)
                if g @ (target[i] - np.array([0.0, target[i][1], 0.08])) < 0:
                    g = -g
                target[i] = target[i] - g * SHADOW_IN
            smoothed = set()
            if self.visual is not None:
                self.into_visual(target, lv["faces"], {i for ids in together.values() for i in ids})
            if self.opening is not None:
                self.face_free(target, lv["faces"], {i for ids in together.values() for i in ids})
        # opened: the hood ends in a straight hem under his chin (hpmk_opened.HOOD_ENDS). Its faces that come to lie
        # wholly below that are left out; corners of the others that are below it are brought up to the hem.
        below = np.zeros(n, bool)
        if opened:
            below = own_hood & (target[:, 1] < O.HOOD_ENDS)
            if self.why is not None and lv["res"] == self.source[0]["res"]:
                used = {v[0] for vs, fl, tex, mat in lv["faces"] for v in vs}
                near = sorted(used, key=lambda i: np.linalg.norm(target[i] - self.why))[:6]
                for i in near:
                    print("   why: %.3f m off, lies at %s, drawn at across %.3f along %.3f forward %.3f, facing %.2f, head %.2f, kind %d, of the hood %s, below its hem %s" % (
                        np.linalg.norm(target[i] - self.why), np.round(target[i], 3), x[i], y[i], d[i], facing[i], hood[i], kind[i], own_hood[i], below[i]))
            target[below, 1] = O.HOOD_ENDS
        # opened: what is drawn new for it (the flap, the bottom sheet beside him, the blanket)
        n_drawn = n
        extra = []
        if opened:
            for name, mesh in op.meshes(detail):
                extra.append((name, len(target), mesh))
                target = np.vstack([target, np.array(mesh.pts)])
            n = len(target)
            own_hood = np.concatenate([own_hood, np.zeros(n - n_drawn, bool)])
            hood = np.concatenate([hood, np.zeros(n - n_drawn)])
            y = np.concatenate([y, np.zeros(n - n_drawn)])
        # bound to the bones under it, and carried back
        tool = np.array([self.skin.to_tool(p) for p in target])
        back, weights = [], {}
        new = np.zeros((n, 3))
        for i in range(n):
            w = self.scan_skin.weights(tool[i])
            with_head = 1.0 if own_hood[i] else H.step((y[i] - HOOD_FROM[0]) / (HOOD_FROM[1] - HOOD_FROM[0])) * hood[i]
            if with_head > 0.02:
                w = [(bone, v * (1 - with_head)) for bone, v in w if bone != "head"] + [("head", with_head + sum(v for bone, v in w if bone == "head") * (1 - with_head))]
                w = sorted(w, key=lambda bw: -bw[1])[:4]
                total = sum(v for _, v in w)
                w = [(bone, v / total) for bone, v in w if v / total >= 0.03]
                total = sum(v for _, v in w)
                w = [(bone, v / total) for bone, v in w]
            w = in_bytes(w)
            M_ = sum(v * self.skin.M[bone] for bone, v in w)
            if abs(np.linalg.det(M_[:3, :3])) < 0.3:
                w = [(max(w, key=lambda bw: bw[1])[0], 1.0)]      # (as Skin.back carries it back: so bound)
            inv = self.skin.back(w)
            back.append(inv)
            new[i] = H.to_file((inv @ np.append(tool[i], 1.0))[:3])
            for bone, v in w:
                weights.setdefault(bone, {})[i] = v
        # the normals: turned as the surface round each point was turned (from three points beside it)
        e = 0.004
        nrm = [tuple(v) for v in lv["nrm"]]
        turn = {}

        def turned(i):
            if i not in turn:
                if hood[i] > 0.5 or folded[i]:
                    turn[i] = None
                else:
                    o = self.laid(x[i], y[i], d[i], facing[i], pocket=pocket[i], rounded=True)
                    jx = (self.laid(x[i] + e, y[i], d[i], facing[i], pocket=pocket[i], rounded=True) - o) / e
                    jy = (self.laid(x[i], y[i] + e, d[i], facing[i], pocket=pocket[i], rounded=True) - o) / e
                    jd = np.cross(jx, jy)
                    jx, jy, jd = (v / (np.linalg.norm(v) or 1.0) for v in (jx, jy, jd))
                    # drawn (across, along, forward) -> scan axes -> the pose's -> back to rest -> the file's
                    scan = np.stack([jx, jy, jd], axis=1)
                    turn[i] = back[i][:3, :3] @ np.array([self.skin.turned(scan[:, c]) for c in range(3)]).T
            return turn[i]

        # The hood's cap is drawn inside out (nine faces in ten of it face his head: from outside one saw through
        # it, seen in game). Every face of it that faces the head's middle is turned round.
        cap = hood_cap(lv, hood)

        # The hood has an inside. (Drawn as one skin, and that turned to face outward: looking into it from
        # above his head one saw through its far side, "the inside of the hood must not be see through",
        # 2026-11-20.) Every face of its cloth gets a second one the other way round, of the same cloth: the
        # photographs show no blue at the hood, and with the lining's picture the turned-in hem round his face
        # was a bright blue ring (seen in game).
        lined = [0]
        # (B410) The parts of the level that are closed (every edge between two faces): the elastic ring round his
        # face is one. Given "an inside" as well, its second skin crossed the first wherever a four-cornered face
        # was not flat (the corners taken the other way round split it along its other diagonal) and showed as
        # slivers of the wrong side round the face.
        shut = set()
        for ids in parts(lv)[1:]:
            if len(ids) < len(lv["pts"]) // 4 and tube(lv, ids):
                shut |= set(ids)

        def turned_over(corners):
            """A face's corners the other way round, split along the same diagonal (the first corner kept)."""
            return [corners[0]] + corners[:0:-1]

        def inside_of(corners, tex, mat):
            if lv["res"] >= 1000 or not tex.lower().endswith(b"hpmk_out_co.paa"):
                return
            if not all(hood[v[0]] > 0.5 or own_hood[v[0]] for v in corners):
                return
            if all(v[0] in shut for v in corners):
                return                        # (B410) a closed tube, the ring round his face: it has no inside to see
            rev = []
            for point, normal, u, v in turned_over(corners):
                nrm.append(tuple(-c for c in nrm[normal]))
                rev.append([point, len(nrm) - 1, u, v])
            faces.append([rev, lv["faces"][0][1], tex, mat])
            lined[0] += 1
        middle = np.array(H.to_file(self.drawn.middle))
        turned_round = 0
        done = {}
        faces = []

        # (B410) The hood is lit as its rounded surface lies. The drawn hood is lit face by face (its normals at a
        # point 45 degrees apart on the average): drawn in to his head every crumple showed as a hard crease. A
        # corner's normal is the mean of the faces round it (as they lie in the pose, where they are seen, each
        # the way round it ends up) that turn less than HOOD_FOLD from its own face, so that a fold of the cloth
        # stays a fold, carried back to the rest position; a little of the drawn one's turn is kept (HOOD_DRAWN).
        # (The file keeps normals pointing in. Worked out in the rest position, faces the binding turns over there
        # were lit from behind in the pose: dark patches.)
        def final_turn(vs):
            q = P[[v[0] for v in vs]]
            return bool(cap) and all(v[0] in cap for v in vs) and np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(axis=0) - middle) > 0

        def face_normal(ids):
            # as the face lies in the pose (where it is seen), in the pose's working axes, pointing in
            q = tool[ids]
            return -sum(np.cross(q[k] - q[0], q[k + 1] - q[0]) for k in range(1, len(ids) - 1))

        fan = {}
        if soft:
            for vs, fl, tex, mat in lv["faces"]:
                ids = [v[0] for v in vs]
                if not all(i in soft for i in ids):
                    continue
                c = face_normal(ids) * (-1.0 if final_turn(vs) else 1.0)
                if np.linalg.norm(c) < 1e-12:
                    continue
                for i in ids:
                    fan.setdefault(i, []).append(c)
        fold_cos = math.cos(math.radians(HOOD_FOLD))

        def soft_normal(point, drawn_file, own):
            """A normal of the hood at a corner of a face (own: that face's corners, the way round it ends up)."""
            t = np.asarray(drawn_file, float)
            t = t / (np.linalg.norm(t) or 1.0)
            f = face_normal([v[0] for v in own])
            if point not in fan or np.linalg.norm(f) < 1e-12:
                return tuple(t)
            f = f / np.linalg.norm(f)
            g = sum(c for c in fan[point] if c @ f > fold_cos * np.linalg.norm(c))
            g = g / np.linalg.norm(g) if np.linalg.norm(g) > 1e-12 else f
            g = np.array(H.to_file(back[point][:3, :3] @ g))          # carried back to the rest position
            g = g / (np.linalg.norm(g) or 1.0)
            if t @ g < 0:
                t = -t
            t = g * (1 - HOOD_DRAWN) + t * HOOD_DRAWN
            return tuple(t / (np.linalg.norm(t) or 1.0))

        for vs, fl, tex, mat in lv["faces"]:
            if cap and all(v[0] in cap for v in vs):
                q = P[[v[0] for v in vs]]
                if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(axis=0) - middle) > 0:
                    fixed = []
                    for point, normal, u, v in turned_over(vs):
                        nrm.append(soft_normal(point, -np.asarray(lv["nrm"][normal]), turned_over(vs)))
                        fixed.append([point, len(nrm) - 1, u, v])
                    faces.append([fixed, fl, tex, mat])
                    inside_of(fixed, tex, mat)
                    turned_round += 1
                    continue
            if tex.lower().endswith(b"hpmk_in_co.paa") and all(hood[v[0]] > 0.5 for v in vs):
                continue                      # the blue disc where his face is
            if opened and all(below[v[0]] for v in vs):
                continue                      # of the hood, below its hem under his chin
            out = []
            for point, normal, u, v in vs:
                key = (point, normal)
                if point in soft and point in fan:
                    out.append([point, len(nrm), u, v])          # (a corner of its own: see soft_normal)
                    nrm.append(soft_normal(point, np.asarray(lv["nrm"][normal]), vs))
                    continue
                if key not in done:
                    m = turned(point)
                    if m is None:
                        done[key] = normal
                    else:
                        drawn_n = np.array([lv["nrm"][normal][0], lv["nrm"][normal][1], -lv["nrm"][normal][2]])
                        t = m @ drawn_n
                        t = t / (np.linalg.norm(t) or 1.0)
                        if point in smoothed and np.linalg.norm(geom[point]) > 1e-12:
                            g = back[point][:3, :3] @ self.skin.turned(geom[point] / np.linalg.norm(geom[point]))
                            g = g / (np.linalg.norm(g) or 1.0)
                            if g @ t < 0:
                                g = -g
                            t = g * (1 - SMOOTH_DRAWN) + t * SMOOTH_DRAWN
                            t = t / (np.linalg.norm(t) or 1.0)
                        done[key] = len(nrm)
                        nrm.append(tuple(H.to_file(t)))
                out.append([point, done[key], u, v])
            faces.append([out, fl, tex, mat])
            inside_of(out, tex, mat)
            if opened and all(kind[v[0]] == 0 and hood[v[0]] < 0.5 and facing[v[0]] > 0.3
                              and -0.12 < dist[v[0]] <= 1e-6 for v in vs):
                # beside its cut edges the cover shows its lining to who looks under it
                rev = []
                for point, m, u, v in out[::-1]:
                    nrm.append(tuple(-c for c in nrm[m]))
                    rev.append([point, len(nrm) - 1, u, v])
                faces.append([rev, fl, INSIDE[0], INSIDE[1]])
        for name, first_point, mesh in extra:
            out_of = mesh.normals()
            at = {}
            for i, v in enumerate(out_of):
                t = back[first_point + i][:3, :3] @ self.skin.turned(-v)      # (the file keeps normals pointing inward)
                at[i] = len(nrm)
                nrm.append(tuple(H.to_file(t / (np.linalg.norm(t) or 1.0))))
            for ids, uvs, tex in mesh.faces:
                # (where the flap goes under him, or a SKED's wall holds it, points come to lie in one place:
                # a face without a size is left out; the game's model compiler warns of each)
                q = target[[first_point + i for i in ids]]
                size = np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0]))
                if len(ids) == 4:
                    size = min(size, np.linalg.norm(np.cross(q[2] - q[0], q[3] - q[0])))
                short = min(np.linalg.norm(q[a] - q[(a + 1) % len(q)]) for a in range(len(q)))
                if size < 1e-6 or short < 0.0004:
                    continue
                faces.append([[[first_point + i, at[i], uv[0], uv[1]] for i, uv in zip(ids, uvs)], lv["faces"][0][1], tex[0], tex[1]])
        if lined[0] and lv["res"] == self.source[0]["res"]:
            print("   %d faces of the hood given an inside" % lined[0])
        if turned_round and lv is self.source[0]:
            print("   %d faces of the hood's cap turned round" % turned_round)
        flags = np.concatenate([lv["flags"], np.full(n - n_drawn, lv["flags"][0], lv["flags"].dtype)])
        nrm = np.array(nrm)
        # A corner the drawing gives no normal (ten of them in the level that casts the shadow: the game's model
        # compiler warns of each, "very small normal 0,0,0") gets its face's own.
        for vs, fl, tex, mat in faces:
            if any(np.linalg.norm(nrm[v[1]]) < 0.1 for v in vs):
                q = new[[v[0] for v in vs]]
                g = np.cross(q[1] - q[0], q[2] - q[0])
                g = g / (np.linalg.norm(g) or 1.0)
                for v in vs:
                    if np.linalg.norm(nrm[v[1]]) < 0.1:
                        nrm[v[1]] = g
        marked = {name: np.concatenate([np.frombuffer(data, "u1", n_drawn), np.zeros(n - n_drawn, "u1")])
                  for name, data in lv["tags"] if not name.startswith("#") and name not in ("pelvis", "head", "neck1")}
        edges = {name: np.frombuffer(data, "<u4").reshape(-1, 2) for name, data in lv["tags"] if name == "#SharpEdges#"}
        if soft:
            # (B410) no edge of the rounded hood is marked sharp (2232 of them were: every crumple a hard crease)
            keep_edge = lambda pairs: pairs[~np.array([a in soft and b in soft for a, b in pairs.tolist()], bool).reshape(-1)] if len(pairs) else pairs
            edges = {name: keep_edge(pairs) for name, pairs in edges.items()}
        if together:
            first = {i: ids[0] for ids in together.values() for i in ids}
            kept_faces = []
            for vs, fl, tex, mat in faces:
                for v in vs:
                    v[0] = first.get(v[0], v[0])
                if len({v[0] for v in vs}) == len(vs):
                    kept_faces.append([vs, fl, tex, mat])
            edges_used = {}
            for vs, fl, tex, mat in kept_faces:
                for a in range(len(vs)):
                    e = tuple(sorted((vs[a][0], vs[(a + 1) % len(vs)][0])))
                    edges_used[e] = edges_used.get(e, 0) + 1
            print("   shadow, opened: %d points drawn together, %d of %d faces left; edges not between two faces: %d" % (
                sum(len(ids) for ids in together.values()), len(kept_faces), len(faces), sum(1 for c in edges_used.values() if c != 2)))
            faces = kept_faces
        if opened or together:
            # What no face uses any more is left out: the points of the cover that was taken off (a quarter of
            # the drawing) and the normals of its faces went into the model as dead weight.
            used, used_n = np.zeros(n, bool), np.zeros(len(nrm), bool)
            for vs, fl, tex, mat in faces:
                for v in vs:
                    used[v[0]] = True
                    used_n[v[1]] = True
            to, to_n = np.cumsum(used) - 1, np.cumsum(used_n) - 1
            for vs, fl, tex, mat in faces:
                for v in vs:
                    v[0], v[1] = int(to[v[0]]), int(to_n[v[1]])
            weights = {bone: {int(to[point]): v for point, v in by_point.items() if used[point]} for bone, by_point in weights.items()}
            marked = {name: data[used] for name, data in marked.items()}
            edges = {name: to[pairs[used[np.minimum(pairs, n - 1)].all(axis=1) & (pairs < n).all(axis=1)]] for name, pairs in edges.items()}
            if lv["res"] == self.source[0]["res"]:
                print("   %d of %d points and %d of %d normals left out as unused" % (n - used.sum(), n, len(nrm) - used_n.sum(), len(nrm)))
            new, target, flags, nrm = new[used], target[used], flags[used], nrm[used_n]
            hood, own_hood = hood[used], own_hood[used]
            n = len(new)
        tags = []
        for bone, by_point in weights.items():
            if not by_point:
                continue
            blob = bytearray(n + len(faces))
            for point, v in by_point.items():
                blob[point] = H.p3d_skinned.weight_byte(v)
            for f, (vs, fl, tex, mat) in enumerate(faces):
                if all(blob[v[0]] for v in vs):
                    blob[n + f] = 1
            tags.append((bone, bytes(blob)))
        for name, data in lv["tags"]:
            if name in ("pelvis", "head", "neck1", "#UVSet#", "#EndOfFile#"):
                continue
            if name in marked:
                # (another selection of the drawing: its faces are no longer the same count)
                data = marked[name].tobytes() + bytes(len(faces))
            elif name in edges:
                data = edges[name].astype("<u4").tobytes()
            tags.append((name, data))
        tags.append(("#EndOfFile#", b""))
        if lv["res"] == self.source[0]["res"]:
            self.visual = (target.copy(), [[v[0] for v in vs] for vs, fl, tex, mat in faces], (hood < 0.5) & ~own_hood)
        return dict(pts=new, flags=flags, nrm=nrm, faces=faces, tags=tags, res=lv["res"]), target

    def face_free(self, target, faces, fixed):
        """(B452) The level that casts the shadow (target: as laid, scan axes) is brought inside his head where his
        face is, FACE_SHADOW, so that it comes out of his skin only under the hood. Its faces are kept, so it
        stays closed."""
        back_head = np.linalg.inv(self.scan_head)

        def sink(i):
            inside, beside = self.inside_head(target[i])[0], self.opening.beside(target[i])[0]
            if i in fixed or inside >= FACE_SHADOW[1] - 1e-9 or not beside < FACE_SHADOW[4]:
                return False
            v = (back_head @ np.append(self.skin.to_tool(target[i]), 1.0))[:3] - self.drawn.middle
            to = self.drawn.middle + v * ((np.linalg.norm(v) - (FACE_SHADOW[1] - inside)) / (np.linalg.norm(v) or 1e-9))
            target[i] = self.from_tool((self.scan_head @ np.append(to, 1.0))[:3])
            return True
        sunk = set()
        for i in np.nonzero(self.opening.beside(target) < FACE_SHADOW[0])[0]:
            if sink(i):
                sunk.add(int(i))
        # (its faces are up to 20 cm long, some of them right through his head from one side of the hood to the
        # other: looked at every 5 mm. On a grid of six a side the piece of such a face that rose through his
        # cheek beside the ring was not met.)
        grids, left = {}, 0
        for _ in range(8):
            more, left = set(), 0
            for vs, fl, tex, mat in faces:
                ids = [v[0] for v in vs]
                if np.isnan(self.opening.beside(target[ids])).all():
                    continue
                for k in range(1, len(ids) - 1):
                    a, b, c = target[ids[0]], target[ids[k]], target[ids[k + 1]]
                    steps = max(2, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / 0.005)))
                    if steps not in grids:
                        grids[steps] = np.array([(u / steps, w / steps) for u in range(steps + 1) for w in range(steps + 1 - u)])
                    places = a + np.outer(grids[steps][:, 0], b - a) + np.outer(grids[steps][:, 1], c - a)
                    places = places[self.opening.beside(places) < -FACE_SHADOW[2]]
                    if len(places) and (self.inside_head(places) < FACE_SHADOW[3]).any():
                        more.update(ids)
                        left += 1
            more = {i for i in more if sink(i)}
            if not more:
                break
            sunk |= more
        if sunk:
            print("   shadow: %d of its corners brought inside his head where his face is%s" % (
                len(sunk), "; %d of its faces are still near his skin there" % left if left else ""))

    def into_visual(self, target, faces, fixed):
        """(B410) The level that casts the shadow (target: as laid, scan axes) is brought inside the finest level's
        surface (self.visual, laid just before) at the head end, SHADOW_FIT: wherever a sample of its faces stands
        less than SHADOW_IN inside that surface, the corners of the face are moved in along the surface's normal.
        Its faces are kept, so it stays closed. (Laid on its own, its coarse faces stood up to 3.7 cm out of the
        rounded cloth on his shoulders beside the hood: crisp dark patches on the lit cloth, seen in game.)"""
        vt, vf, bag = self.visual
        seen = set()
        cloud, normals = [], []
        for ids in vf:
            if frozenset(ids) in seen:
                continue
            seen.add(frozenset(ids))
            if not all(bag[i] for i in ids):
                continue                      # (the bag's cloth: the hood is shaded as a whole round his head)
            q = vt[ids]
            for k in range(1, len(ids) - 1):
                c = np.cross(q[k] - q[0], q[k + 1] - q[0])          # (in these axes: pointing out)
                if np.linalg.norm(c) < 1e-12:
                    continue
                centre = (q[0] + q[k] + q[k + 1]) / 3
                if centre[1] < SHADOW_FIT[0][0] - 0.1:
                    continue
                cloud.append(centre)
                normals.append(c / np.linalg.norm(c))
        cloud, normals = np.array(cloud), np.array(normals)
        weight = np.array([H.step((p[1] - SHADOW_FIT[0][0]) / (SHADOW_FIT[0][1] - SHADOW_FIT[0][0])) for p in target])
        grid = [(u, w) for u in np.linspace(0, 1, 6) for w in np.linspace(0, 1 - u, max(2, int(round(6 * (1 - u)))))]
        moved = 0
        start = target.copy()
        for _ in range(SHADOW_FIT[2]):
            push = np.zeros(len(target))
            along = np.zeros((len(target), 3))
            for vs, fl, tex, mat in faces:
                ids = [v[0] for v in vs]
                if all(weight[i] == 0 for i in ids):
                    continue
                for k in range(1, len(ids) - 1):
                    t = (ids[0], ids[k], ids[k + 1])
                    a, b, c = target[t[0]], target[t[1]], target[t[2]]
                    for u, w in grid:
                        p = a + (b - a) * u + (c - a) * w
                        d = np.linalg.norm(cloud - p, axis=1)
                        near = np.argsort(d)[:4]
                        if d[near[0]] > SHADOW_FIT[1] or cloud[near[0]][2] < 0.03:
                            continue          # (under him, inside his head, on the ground: no lit cloth there)
                        n = normals[near].mean(axis=0)
                        n = n / (np.linalg.norm(n) or 1.0)
                        out = float(np.mean([(p - cloud[j]) @ normals[j] for j in near]))
                        need = out + SHADOW_IN
                        if need <= 0:
                            continue
                        for corner, share in zip(t, (1 - u - w, u, w)):
                            if share > 0.05 and need * share > push[corner]:
                                push[corner] = need * share
                                along[corner] = n
            go = np.nonzero((push > 0) & (weight > 0))[0]
            go = [i for i in go if i not in fixed]
            if not go:
                break
            for i in go:
                # (across and up only, and no further than SHADOW_FIT[4] in all: moved along the cloth's normals as
                # they are, corners of it crept along him, the shadow of his chest 35 cm down to his belly)
                n_ = np.array([along[i][0], 0.0, along[i][2]])
                n_ = n_ / (np.linalg.norm(n_) or 1.0)
                moved_to = target[i] - n_ * push[i] * weight[i] * SHADOW_FIT[3]
                off = moved_to - start[i]
                if np.linalg.norm(off) > SHADOW_FIT[4]:
                    moved_to = start[i] + off * (SHADOW_FIT[4] / np.linalg.norm(off))
                target[i] = moved_to
            moved += len(go)
        if moved:
            print("   shadow: %d moves of its corners into the cloth at the head end" % moved)


def preview(path, lv, target):
    """The shell as it lies on him (scan axes), with each face's picture, to look at outside the game."""
    with open(path, "w") as f:
        for p in target:
            f.write("v %.5f %.5f %.5f\n" % tuple(p))
        for vs, fl, tex, mat in lv["faces"]:
            f.write("usemtl %s\n" % tex.decode("latin1").replace("\\", "/").split("/")[-1])
            f.write("f " + " ".join(str(v[0] + 1) for v in vs) + "\n")
            # (for the pictures drawn outside the game: where each corner is in its picture)
            f.write("#uv " + " ".join("%.4f %.4f" % (v[2], v[3]) for v in vs) + "\n")


def main():
    fit = Fit()
    look = sys.argv[2:] if sys.argv[1:2] == ["--look"] else None
    if look and "--why" in look:
        fit.why = np.array([float(a) for a in look[look.index("--why") + 1].split(",")])
    for name, opened, sked in (("hpmk_worn", False, False), ("hpmk_worn_sked", False, True), ("hpmk_worn_open", True, False),
                               ("hpmk_worn_open_sked", True, True)):
        if look is not None and name not in look:
            continue
        levels = []
        for k, lv in enumerate(fit.source[:1] if look is not None else fit.source):
            if len(lv["pts"]) == 0:
                levels.append(dict(pts=lv["pts"], flags=lv["flags"], nrm=lv["nrm"], faces=lv["faces"], tags=lv["tags"], res=lv["res"]))
                continue
            # (what is drawn new for the opened bag is coarser in the lower levels of detail)
            new, target = fit.level(lv, opened and lv["res"] < 1000, sked, (1, 1, 2, 3, 4)[min(k, 4)], opened and lv["res"] >= 1000)
            levels.append(new)
            if lv is fit.source[0]:
                preview(Path(__file__).with_name("assets") / (name + "_preview.obj"), new, target)
                print("%s: %d points, %d faces (drawn %d); as laid: across %.3f..%.3f, along %.3f..%.3f, up %.3f..%.3f" % (
                    name, len(new["pts"]), len(new["faces"]), len(lv["faces"]), target[:, 0].min(), target[:, 0].max(),
                    target[:, 1].min(), target[:, 1].max(), target[:, 2].min(), target[:, 2].max()))
                if not opened and look is None:
                    np.save(OUTLINE.with_name("hpmk_shell_outline_sked.npy") if sked else OUTLINE, target)
        if look is None:
            write(OUT / (name + ".p3d"), levels)
            print("wrote", OUT / (name + ".p3d"))


if __name__ == "__main__":
    main()
