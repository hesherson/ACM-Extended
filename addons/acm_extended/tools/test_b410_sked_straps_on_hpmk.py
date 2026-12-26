"""B410 (2026-11-28): "the HPMK in the skedco is also a mess. fix all the straps so they look natural and not
stretched". The SKED's straps over a casualty in the HPMK (sked_strap_*_hpmk.p3d, made by
tools/build_sked_strap_hpmk.py) are checked against the bag's outer surface baked by that tool
(tools/assets/sked_hpmk_strap_profiles.json, from the fitted shell tools/fit_hpmk_worn.py leaves as a preview):
every band of webbing 2 to 8 mm over the bag wherever it lies on it and nowhere in it, no segment of it stretched
more than 3 percent against the weave of the SKED's own strap, every buckle on its strap on the bag. How it looks
in the game was not seen here."""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_sked_strap_hpmk as H                               # noqa: E402
import build_talon_strap_arcs as talon                          # noqa: E402

SKED = ROOT / "addons/acme_sked"
BAKED = json.loads(H.PROFILES.read_text())
# the straps over the opened bag are the same models for pelvis, knee and feet (acmeStrapArcHpmkOpen[])
OPEN = ("sked_strap_pelvis_hpmk.p3d", "sked_strap_knee_hpmk.p3d", "sked_strap_feet_hpmk.p3d")
LOW, HIGH = 0.002, 0.008        # how far a strap lying on the bag is over it (along the surface's normal)
STRETCH = 0.03
ON_STRAP = 0.014                # over the X of the chest harness the strap across bridges the gaps between its arms
FOLD = 0.008                    # the opened bag higher than the closed one by this: its folded cover
STEEP = 2.0                     # a bag steeper than this (63 degrees) is its side: the height is no measure there
# tools/build_litter_webbing.py works on the baked models afterwards. The dark buckles of these bands are moulded
# clasps now, with new web threaded through them (the tan ones over chest, pelvis and shins stay as baked), and
# the outer ends of the two foot diagonals are gathered into the eyes of the foot cover, with a stopper knot each.
CLASPED = {"pelvis": [], "belly": [0], "chest": [2], "knee": [0], "feet": [0, 2, 3]}
GATHERED = {("feet", 2): -1, ("feet", 3): 1}        # band: the side its eye is on
EYE = (0.092, 0.330, -0.987)                        # where the web meets the eye
FOOT_STOCK = 0.160                                  # so much longer is the free end of a foot diagonal


def group(name):
    return name.split("_")[2]


class Bag:
    def __init__(self, entry, which):
        top = np.array([[np.nan if h is None else h / 10000.0 for h in row] for row in entry[which]])
        self.g = H.Grid(entry["x0"], entry["z0"], top.shape[0], top.shape[1], top)

    def at(self, x, z):
        # (only where the bag is under all four nodes round the place: at its very edge a height says nothing)
        fx, fz = (x - self.g.x0) / H.CELL, (z - self.g.z0) / H.CELL
        i, j = int(math.floor(fx)), int(math.floor(fz))
        if i < 0 or j < 0 or i + 1 >= self.g.nx or j + 1 >= self.g.nz or np.isnan(self.g.top[i:i + 2, j:j + 2]).any():
            return None
        return self.g.at(x, z)

    def slope(self, x, z, d=0.005):
        hs = [self.at(x + dx, z + dz) for dx, dz in ((d, 0), (-d, 0), (0, d), (0, -d))]
        if any(h is None for h in hs):
            return None
        return math.hypot((hs[0] - hs[1]) / (2 * d), (hs[2] - hs[3]) / (2 * d))


def model(name):
    pts, nrm, recs, sels = talon.read_lod0(SKED / name)
    return np.array([p[:3] for p in pts]), recs


def band_points(entry, P):
    """Each band's underside and top as the model has them: [row][station] (the builder writes them so)."""
    out = []
    for band in entry["bands"]:
        rows = np.array(band["rows"])
        n = rows.shape[0] * rows.shape[1]
        first = band["points"][0]
        lo = P[first:first + n].reshape(rows.shape)
        hi = P[first + n:first + 2 * n].reshape(rows.shape)
        out.append((band, lo, hi))
    return out


def gathered(name, k, n):
    """The stations of a band gathered into the eye of the foot cover, from the eye inward."""
    side = GATHERED.get((group(name), k))
    return [] if side is None else [0, 1, 2] if side > 0 else [n - 1, n - 2, n - 3]


def drawn_points(recs):
    return {v[0] for r in recs for v in r[0]}


def cut_stations(entry, recs):
    """Per band the stations whose web is taken out between the two keepers of a clasp (their points stay)."""
    drawn = drawn_points(recs)
    out = []
    for band in entry["bands"]:
        first, last = band["points"]
        ids = np.arange(first, last).reshape(2, H.ROWS, -1)
        out.append([s for s in range(ids.shape[2]) if not drawn.intersection(ids[:, :, s].ravel().tolist())])
    return out


def baked_points(entry):
    used = set()
    for band in entry["bands"]:
        used.update(range(*band["points"]))
    for piece in entry["pieces"]:
        used.update(piece["points"])
    for first, last, *_ in entry["anchors"]:
        used.update(range(first, last))
    for tail in entry["returns"]:
        used.update(range(*tail["points"]))
    return used


def clasps(name, entry, P, recs):
    """The moulded clasps: {band: its two pins, its parts, the web fed in from either cut end, its free end}, and
    the stopper knots. Every component that is not of the baked model has to be one of these."""
    baked, drawn = baked_points(entry), drawn_points(recs)
    cuts = cut_stations(entry, recs)
    moulded = {v[0] for r in recs if r[3].endswith(b"sked_clasp.rvmat") for v in r[0]}
    out, knots = {}, []
    for k in CLASPED[group(name)]:
        # (of the old buckle's two halves the pins the web goes round are kept)
        pins = [[i for i in p["points"] if i in moulded] for p in entry["pieces"] if p["band"] == k and len(p["points"]) > 200]
        assert [len(pin) for pin in pins] == [16, 16], (name, k)
        strips = P[slice(*entry["bands"][k]["points"])].reshape(2, H.ROWS, -1, 3)
        ends = [strips[:, [0, -1], s].reshape(4, 3) for s in (cuts[k][0] - 1, cuts[k][-1] + 1)]
        out[k] = {"pins": pins, "ends": ends, "parts": [], "feeds": [None, None], "tail": None}
    webs = []
    for faces in H.components(recs):
        ids = sorted({v[0] for f in faces for v in f[0]})
        if ids[0] in baked:
            assert baked.issuperset(ids), (name, "new and old in one piece", ids[0])
            continue
        assert not baked.intersection(ids)
        if faces[0][3].endswith(b"sked_clasp.rvmat"):
            c = P[ids].mean(0)
            k = min(out, key=lambda b: np.linalg.norm(P[sum(out[b]["pins"], [])].mean(0) - c))
            out[k]["parts"].append(ids)
        else:
            assert faces[0][2].endswith(b"sked_web_co.paa") and len(ids) % 4 == 0, (name, faces[0][2])
            webs.append((ids, faces))
    same = lambda ring, corners: max(np.linalg.norm(corners - p, axis=1).min() for p in ring) < 1e-5
    rest = []
    for ids, faces in webs:
        hit = [(c, e) for c in out.values() for e in (0, 1) if same(P[ids[:4]], c["ends"][e])]
        if hit:
            (c, e), = hit
            assert c["feeds"][e] is None
            c["feeds"][e] = (ids, faces)
        else:
            rest.append((ids, faces))
    for ids, faces in rest:
        hit = [c for c in out.values() for f in c["feeds"] if same(P[ids[:4]], P[f[0][-4:]])]
        if hit:
            c, = hit
            assert c["tail"] is None
            c["tail"] = (ids, faces)
        else:
            knots.append((ids, faces))
    return out, knots


def marks_cut_out(entry, P, fitted):
    """The points of the stitch marks sewn on the web between the two keepers of a moulded clasp. That web is taken
    out and the mark with it. The mouldings reach 62 mm from the middle of a clasp whose pins are 76.5 mm apart."""
    out = set()
    for k, c in fitted.items():
        a, b = (P[pin].mean(0) for pin in c["pins"])
        size = np.linalg.norm(b - a)
        for piece in entry["pieces"]:
            if piece["band"] == k and len(piece["points"]) == 4:
                if abs((P[piece["points"]].mean(0) - (a + b) / 2) @ (b - a)) / size < size * 62 / 76.5:
                    out.update(piece["points"])
    return out


def others_top(bands, skip):
    """The tops of the bands of a model laid before this one, on 5 mm cells (a strap that crosses another lies
    on it, and a strap's free end on the strap; the builder writes them in the order it lays them)."""
    laid = H.Laid()
    for k, (band, lo, hi) in enumerate(bands):
        if k >= skip:
            continue
        for r in range(hi.shape[0] - 1):
            for s in range(hi.shape[1] - 1):
                laid.add_face([hi[r, s], hi[r, s + 1], hi[r + 1, s + 1], hi[r + 1, s]])
    return laid


def near(laid, p, reach):
    """The highest top laid within reach of a place (in plan)."""
    i, j, n = int(math.floor(p[0] / H.CELL)), int(math.floor(p[2] / H.CELL)), int(math.ceil(reach / H.CELL))
    hs = [laid.cells[(i + a, j + b)] for a in range(-n, n + 1) for b in range(-n, n + 1) if (i + a, j + b) in laid.cells]
    return max(hs) if hs else None


def top_of(hi, q):
    """The height of a band's top right over a place (in plan), or None where it is not over it."""
    for r in range(hi.shape[0] - 1):
        for s in range(hi.shape[1] - 1):
            quad = [hi[r, s], hi[r, s + 1], hi[r + 1, s + 1], hi[r + 1, s]]
            for a, b, c in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
                d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
                if abs(d) < 1e-12:
                    continue
                u = ((q[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (q[2] - a[2])) / d
                v = ((b[0] - a[0]) * (q[2] - a[2]) - (q[0] - a[0]) * (b[2] - a[2])) / d
                if u >= 0 and v >= 0 and u + v <= 1:
                    return a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
    return None


def samples(lo):
    """The underside's corners and the insides of its faces (a face can go into the cloth between corners)."""
    for r in range(lo.shape[0] - 1):
        for s in range(lo.shape[1] - 1):
            q = [lo[r, s], lo[r, s + 1], lo[r + 1, s + 1], lo[r + 1, s]]
            for wa in (0.0, 0.5, 1.0):
                for wb in (0.0, 0.5, 1.0):
                    yield (r, s), (q[0] * (1 - wa) + q[1] * wa) * (1 - wb) + (q[3] * (1 - wa) + q[2] * wa) * wb


def test_the_profiles_are_of_the_bag_the_mod_ships():
    # (the straps have to be laid again whenever the bag under them changes: python tools/build_sked_strap_hpmk.py)
    for which, path in H.BAGS.items():
        V, T = H.read_obj(path)
        grid = H.Grid.of_mesh(V, T, -0.35, 0.35, -1.10, 1.00)
        for name, entry in BAKED["straps"].items():
            if which == "open" and name not in OPEN:
                continue
            baked = Bag(entry, which).g
            i0, j0 = int(round((baked.x0 - grid.x0) / H.CELL)), int(round((baked.z0 - grid.z0) / H.CELL))
            now = grid.top[i0:i0 + baked.nx, j0:j0 + baked.nz]
            # (under the straps: 2 cm round each of their points, in plan)
            under = np.zeros(baked.top.shape, bool)
            for band in entry["bands"]:
                for row in band["rows"]:
                    for x, y, z in row:
                        i, j = int(round((x - baked.x0) / H.CELL)), int(round((z - baked.z0) / H.CELL))
                        under[max(0, i - 4):i + 5, max(0, j - 4):j + 5] = True
            both = ~np.isnan(now) & ~np.isnan(baked.top) & under
            assert both.sum() > 100, (name, which)
            assert np.abs(now[both] - baked.top[both]).max() < 0.0005, (name, which, "the bag moved: lay the straps again")
            assert ((np.isnan(now) != np.isnan(baked.top)) & under).sum() <= 0.01 * both.sum(), (name, which)


def test_the_models_are_the_ones_the_sked_hangs_over_a_casualty_in_the_hpmk():
    cfg = (SKED / "config.cpp").read_text(encoding="utf-8")
    hpmk = re.search(r"acmeStrapArcHpmk\[\] = \{([^}]*)\};", cfg).group(1)
    opened = re.search(r"acmeStrapArcHpmkOpen\[\] = \{([^}]*)\};", cfg).group(1)
    names = [Path(m.replace("\\", "/")).name for m in re.findall(r'"([^"]+)"', hpmk)]
    # (the SKED's own straps over the shins and of the foot cover are laid in the model over the feet: in their
    # places in the list an empty model, so that the SKED takes its own out)
    assert names[5:] == ["empty.p3d", "empty.p3d"]
    assert 'acmeStrapArcSources[] = {"own_pelvis", "own_belly", "own_chest", "own_knee", "own_feet", "own_u", "own_footcover"};' in cfg
    names = [n for n in names if n != "empty.p3d"]
    assert sorted(names) == sorted(BAKED["straps"])
    for name in OPEN:
        assert name in opened
    for name, entry in BAKED["straps"].items():
        P, recs = model(name)
        for k, (band, lo, hi) in enumerate(band_points(entry, P)):
            rows, ends = np.array(band["rows"]), gathered(name, k, lo.shape[1])
            still = [s for s in range(lo.shape[1]) if s not in ends]
            assert len(still) == lo.shape[1] - (3 if (group(name), k) in GATHERED else 0)
            assert np.abs(lo - rows)[:, still].max() < 1e-4, name
            if not ends:
                continue
            # gathered from its full width to 10 mm at the eye, with the webbing it had from there on inward
            mid = (lo + hi) / 2
            assert np.linalg.norm(mid[:, ends[0]].mean(0) - np.multiply(EYE, [GATHERED[group(name), k], 1, 1])) < 1e-4
            for s, wide in zip(ends, (0.010, 0.016, 0.022)):
                assert abs(np.linalg.norm(lo[-1, s] - lo[0, s]) - wide) < 1e-4
                assert np.abs(hi[:, s] - lo[:, s] - [0, 0.0018, 0]).max() < 1e-4
            run = lambda q: np.linalg.norm(np.diff(q[:, ends + [ends[-1] + ends[1] - ends[0]]].mean(0), axis=0), axis=1).sum()
            assert abs(run(mid) - run(rows)) < 1e-4, (name, k, run(mid), run(rows))


def check_on_the_bag(name, which):
    entry = BAKED["straps"][name]
    bag = Bag(entry, which)
    closed = Bag(entry, "closed")
    P, recs = model(name)
    bands = band_points(entry, P)
    bad = []
    lying_gaps = []
    for k, (band, lo, hi) in enumerate(bands):
        # (a free end lies on its own strap: it is measured from that strap)
        other = others_top(bands, k) if "tail_of" not in band else others_top([bands[band["tail_of"]]], 1)
        on = np.array(band["on_bag"])
        for (r, s), p in samples(lo):
            h = bag.at(p[0], p[2])
            c = closed.at(p[0], p[2])
            if which == "open" and h is not None and (c is None or h > c + FOLD):
                # under the cover folded back off his chest, which lies over the strap ("the folded piece of the
                # blanket should go OVER the straps", the user, 2026-11-20): on the bag under it
                h = c
            o = other.at_cell(p[0], p[2]) if "tail_of" not in band else other.at(p[0], p[2])
            if o is not None and (h is None or o > h):
                # over another strap: on it, not in it (and where it lies on the bag, not standing off it; where
                # both are on their way to the shell, one crosses over the other in the air)
                spans = h is None or o - h > 0.012            # (the other on its way to the shell, off the bag)
                if p[1] - o < 0.0 or (on[r, s] and not spans and p[1] - o > ON_STRAP):
                    bad.append((k, "on the other strap", round(float(p[1] - o) * 1000, 1), p.round(3).tolist()))
                continue
            if h is None:
                continue
            if p[1] - h < LOW:
                bad.append((k, "in the bag", round(float(p[1] - h) * 1000, 1), p.round(3).tolist()))
            sl = bag.slope(p[0], p[2])
            if on[r, s] and on[min(r + 1, on.shape[0] - 1), min(s + 1, on.shape[1] - 1)] and sl is not None and sl < STEEP:
                gap = (p[1] - h) / math.sqrt(1 + sl * sl)
                # (next to a strap it crosses it rises to go over it: there it is measured from that strap)
                ramp = near(other, p, 0.015)
                if gap > HIGH and ramp is not None and p[1] - ramp <= HIGH:
                    continue
                lying_gaps.append(gap)
                if not (LOW <= gap <= HIGH):
                    bad.append((k, "off the bag", round(gap * 1000, 1), p.round(3).tolist()))
        # where it does not lie on the bag it is on its way, pulled tight, from where it leaves the bag to its
        # fixing on the shell or to the floor under the bag's edge: over the bag's edge and down, nowhere sagging
        # and rising again
        for r in range(lo.shape[0]):
            # A foot-cover diagonal bears on the toe, well away from
            # the index midpoint. Walk outward from each actual contact edge.
            contact = np.flatnonzero(on[r])
            assert len(contact) and np.all(np.diff(contact)==1), (name,k,r)
            for side in (range(contact[0]-1,-1,-1), range(contact[-1]+1,lo.shape[1])):
                ys = [lo[r, s][1] for s in side]          # from where it leaves the bag outward
                if not ys:
                    continue
                peak = int(np.argmax(ys))
                after = ys[peak:]
                assert all(b <= a + 0.002 for a, b in zip(after, after[1:])), (name, k, r, "a tail that sags", np.round(ys, 3))
                assert ys[peak] - ys[0] <= 0.010, (name, k, r, "a tail that stands up off the bag's edge", np.round(ys, 3))
    assert lying_gaps, name
    assert not bad, (name, which, len(bad), bad[:12])
    return np.array(lying_gaps)


def test_every_strap_lies_on_the_closed_bag():
    for name in BAKED["straps"]:
        gaps = check_on_the_bag(name, "closed")
        # (and flush: most of it within 2 to 6 mm)
        assert np.mean((gaps >= 0.002) & (gaps <= 0.006)) > 0.8, (name, np.percentile(gaps, [5, 50, 95]))


def test_the_straps_kept_over_the_opened_bag_lie_on_it_too():
    # over knees and feet the opened bag is the closed one
    for name in OPEN[1:]:
        check_on_the_bag(name, "open")
    # over the pelvis the cover folded back off his chest lies on the strap (tools/hpmk_opened.py): the strap
    # is under it, on the bag as it is closed
    entry = BAKED["straps"]["sked_strap_pelvis_hpmk.p3d"]
    opened, closed = Bag(entry, "open"), Bag(entry, "closed")
    P, recs = model("sked_strap_pelvis_hpmk.p3d")
    band, lo, hi = band_points(entry, P)[0]
    under = [opened.at(p[0], p[2]) - closed.at(p[0], p[2]) > FOLD for row, on in zip(lo, band["on_bag"]) for p, o in zip(row, on)
             if o and opened.at(p[0], p[2]) is not None and closed.at(p[0], p[2]) is not None]
    assert under and np.mean(under) > 0.9


def rest_density(selection):
    pts, nrm, recs, sels = talon.read_lod0(H.SOURCE)
    ids = sels[selection]
    faces = [f for f in recs if all(v[0] in ids for v in f[0]) and b"web" in f[2].lower()]
    rate = []
    for vs, *_ in faces:
        for j in range(len(vs)):
            p, q = vs[j], vs[(j + 1) % len(vs)]
            ln = math.dist(pts[p[0]][:3], pts[q[0]][:3])
            if 0.004 < ln < 0.03 and abs(q[3] - p[3]) > 1e-4 and abs(pts[p[0]][1] - pts[q[0]][1]) + abs(pts[p[0]][0] - pts[q[0]][0]) > 0.003:
                rate.append(abs(q[3] - p[3]) / ln)
    return float(np.median(rate))


def weave(recs):
    v_of = {}
    for vs, flags, tex, mat in recs:
        for pid, nid, u, v in vs:
            v_of.setdefault(pid, v)
    return v_of


def test_no_segment_of_webbing_is_stretched():
    for name, entry in BAKED["straps"].items():
        P, recs = model(name)
        dens = rest_density(entry["selection"])
        v_of = weave(recs)
        cuts = cut_stations(entry, recs)
        # (the web is open only between the keepers of a moulded clasp, in one piece)
        assert [k for k, cut in enumerate(cuts) if cut] == CLASPED[group(name)], name
        for k, (band, lo, hi) in enumerate(band_points(entry, P)):
            assert abs(band["dens"] - dens) / dens < 0.02, (name, band["dens"], dens)
            first = band["points"][0]
            n_rows, n_st = lo.shape[:2]
            cut, ends = cuts[k], gathered(name, k, n_st)
            assert cut == list(range(cut[0], cut[-1] + 1)) if cut else True, (name, k, cut)
            for r in range(n_rows):
                for s in range(n_st - 1):
                    if s in cut or s + 1 in cut or s in ends or s + 1 in ends:
                        continue        # (the gathered ends: the next test)
                    a, b = first + r * n_st + s, first + r * n_st + s + 1
                    rest = abs(v_of[b] - v_of[a]) / dens
                    real = np.linalg.norm(P[b] - P[a])
                    if real < 0.002:
                        continue
                    assert abs(real / rest - 1) <= STRETCH, (name, r, s, real, rest)
                    assert real <= H.STEP * 1.5, (name, r, s, real)       # short segments: bent, not faceted
        # the web threaded through a clasp has the same weave
        fitted, knots = clasps(name, entry, P, recs)
        for ids, faces in [w for c in fitted.values() for w in (*c["feeds"], c["tail"])] + knots:
            line = P[ids].reshape(-1, 4, 3).mean(1)
            real = np.linalg.norm(np.diff(line, axis=0), axis=1)
            rest = np.abs(np.diff([v_of[i] for i in ids[::4]])) / dens
            assert np.abs(real - rest).max() <= STRETCH * real.max() and abs(real.sum() / rest.sum() - 1) <= STRETCH, (name, ids[0])
        # a piece of webbing bent with its strap keeps its length; a buckle keeps its shape
        pts0 = [p[:3] for p in talon.read_lod0(H.SOURCE)[0]]
        for piece in entry["pieces"]:
            src = np.array([pts0[i] for i in piece["source"]])
            new = P[piece["points"]]
            if piece["band"] in fitted and len(src) > 200:
                # (only its pin is left, turned square to the moulded clasp, and on the feet a stitch mark on the web)
                pin, = [set(p) for p in fitted[piece["band"]]["pins"] if p[0] in piece["points"]]
                at = [np.array([i in ids for i in piece["points"]]) for ids in (pin, drawn_points(recs) - pin)]
                for part in at:
                    d0, d1 = (np.linalg.norm(q[part][:, None] - q[part][None], axis=2) for q in (src, new))
                    assert part.sum() in (0, 4, 16) and (not part.any() or np.abs(d0 - d1).max() < 0.0005), name
                continue
            if piece["kind"] == "kept":
                assert np.abs(src - new).max() < 1e-5
                continue
            pick = np.linspace(0, len(src) - 1, min(len(src), 40)).astype(int)
            d0 = np.linalg.norm(src[pick][:, None] - src[pick][None], axis=2)
            d1 = np.linalg.norm(new[pick][:, None] - new[pick][None], axis=2)
            if piece["kind"] == "rigid":
                assert np.abs(d0 - d1).max() < 0.0005, name
            else:
                close = (d0 > 0.005) & (d0 < 0.03)
                assert np.all(np.abs(d1[close] / d0[close] - 1) <= STRETCH), name


def test_the_ends_gathered_into_the_foot_cover_are_not_stretched():
    # (gathered, their edges are longer than their middle: the middle is measured)
    name = "sked_strap_feet_hpmk.p3d"
    entry = BAKED["straps"][name]
    P, recs = model(name)
    dens, v_of, bad = rest_density(entry["selection"]), weave(recs), []
    for k, (band, lo, hi) in enumerate(band_points(entry, P)):
        ends = gathered(name, k, lo.shape[1])
        if not ends:
            continue
        inward = ends[1] - ends[0]
        first = band["points"][0]
        for s in ends:
            real = np.linalg.norm((lo + hi)[:, s + inward].mean(0) / 2 - (lo + hi)[:, s].mean(0) / 2)
            rest = abs(v_of[first + s + inward] - v_of[first + s]) / dens
            assert real <= H.STEP * 1.5, (k, s, real)
            if abs(real / rest - 1) > STRETCH:
                bad.append((k, s, "%.1f mm of web drawn over %.1f mm" % (rest * 1000, real * 1000)))
    assert not bad, bad


def test_every_buckle_sits_on_its_strap_on_the_bag():
    in_the_bag = []
    for name, entry in BAKED["straps"].items():
        bag = Bag(entry, "closed")
        P, recs = model(name)
        bands = band_points(entry, P)
        drawn = drawn_points(recs)
        fitted, _ = clasps(name, entry, P, recs)
        cut_out = marks_cut_out(entry, P, fitted)
        assert not cut_out & drawn, (name, "a stitch mark left where the web is taken out")
        # (of a buckle that a moulded clasp took the place of only the pins are left: they are part of the clasp)
        buckles = [{"band": k, "points": sum(c["pins"] + c["parts"], [])} for k, c in fitted.items()]
        for piece in entry["pieces"]:
            if piece["kind"] == "rigid" and not (piece["band"] in fitted and len(piece["points"]) > 200) and not cut_out.issuperset(piece["points"]):
                assert drawn.issuperset(piece["points"]), (name, "a part of a buckle that is not drawn")
                buckles.append(piece)
        for piece in buckles:
            Q = P[piece["points"]]
            band, lo, hi = bands[piece["band"]]
            assert "tail_of" not in band
            # over its strap: its middle in plan on the band
            top = hi.reshape(-1, 3)
            mid = Q.mean(0)
            assert np.hypot(top[:, 0] - mid[0], top[:, 2] - mid[2]).min() < 0.02, (name, mid)
            # seated on it: the webbing runs through it, its underside touches the strap's top (where the bag
            # curves under a straight buckle, one end of it stands off its strap a little)
            rel = [q[1] - t for q in Q for t in [top_of(hi, q)] if t is not None]
            if not rel:
                # (a small piece at the band's edge, a bar or a label: from the top's nearest point)
                rel = [q[1] - top[np.argmin(np.hypot(top[:, 0] - q[0], top[:, 2] - q[2]))][1] for q in Q]
            # (a buckle's loose bar, a few points, stands where its half's frame holds it)
            assert rel and (-0.012 if len(Q) > 8 else -0.025) <= min(rel) <= (0.004 if len(Q) > 8 else 0.025), (name, "buckle off its strap", min(rel or [9]))
            # and nothing of it in the bag, nor standing off it (or off the strap its own lies on)
            under = others_top(bands, piece["band"])
            gaps = [q[1] - max(h, o if o is not None else h) for q in Q for h in [bag.at(q[0], q[2])] if h is not None
                    for o in [under.at(q[0], q[2])]]
            assert gaps
            if min(gaps) < 0.002:
                in_the_bag.append((name, piece["band"], "buckle", round(min(gaps) * 1000, 1), Q.mean(0).round(3).tolist()))
            # (on a strap that lies on the bag there; one on the stretch of its strap from the bag to the shell is
            # as far off the bag as the strap is)
            mid_row = lo[lo.shape[0] // 2]
            k = int(np.argmin(np.hypot(mid_row[:, 0] - mid[0], mid_row[:, 2] - mid[2])))
            hk = bag.at(mid_row[k][0], mid_row[k][2])
            if band["on_bag"][lo.shape[0] // 2][k] and hk is not None and mid_row[k][1] - hk <= HIGH:
                assert min(gaps) <= 0.015, (name, "buckle standing off the bag", min(gaps))
        # and the web threaded through a clasp is over the bag as the rest of the strap is
        for k, c in fitted.items():
            for part, (ids, faces) in zip(("web", "web", "free end"), (*c["feeds"], c["tail"])):
                gaps = [q[1] - h for q in P[ids] for h in [bag.at(q[0], q[2])] if h is not None]
                assert gaps
                if min(gaps) < LOW:
                    in_the_bag.append((name, k, part, round(min(gaps) * 1000, 1), P[ids].mean(0).round(3).tolist()))
    assert not in_the_bag, in_the_bag


def test_every_stitch_mark_lies_on_webbing_that_is_drawn():
    loose = []
    for name in BAKED["straps"]:
        P, recs = model(name)
        web = [[v[0] for v in r[0]] for r in recs if b"web" in r[2]]
        web = P[[t for f in web for t in ([f[:3]] if len(f) == 3 else [f[:3], [f[0], f[2], f[3]]])]]
        for faces in H.components(recs):
            if faces[0][2].endswith(b"seam_ca.paa"):
                mid = P[sorted({v[0] for f in faces for v in f[0]})].mean(0)
                gap = distance_to(mid, web)
                if gap > 0.0025:
                    loose.append((name, mid.round(3).tolist(), "%.1f mm off the web" % (gap * 1000)))
    assert not loose, loose


def distance_to(p, faces):
    """How far a place is from the nearest of some triangles."""
    a, b, c = faces[:, 0], faces[:, 1], faces[:, 2]
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1)
    a, b, c, n = (q[size > 1e-14] for q in (a, b, c, n / np.maximum(size, 1e-14)[:, None]))
    up = ((p - a) * n).sum(1)
    over = np.ones(len(a), bool)
    edge = np.full(len(a), np.inf)
    for s, e in ((a, b), (b, c), (c, a)):
        d = e - s
        t = np.clip(((p - s) * d).sum(1) / (d * d).sum(1), 0, 1)
        edge = np.minimum(edge, np.linalg.norm(p - s - d * t[:, None], axis=1))
        over &= (np.cross(d, p - s) * n).sum(1) >= 0
    return float(np.where(over, np.abs(up), edge).min())


def test_nothing_is_left_of_the_old_straps_and_nothing_floats_loose():
    for name, entry in BAKED["straps"].items():
        P, recs = model(name)
        used = set()
        for band in entry["bands"]:
            used.update(range(band["points"][0], band["points"][1]))
        for piece in entry["pieces"]:
            used.update(piece["points"])
        count = {"pelvis":2,"belly":1,"chest":3,"knee":1,"feet":4}
        assert len(entry["returns"])==count[name.split("_")[2]]
        for i,j,b,sign,route in entry["anchors"]:
            anchor=P[i:j].reshape(-1,2,H.ROWS if route.endswith("tab") else H.EYE_ROWS,3)
            eye=anchor[-1].mean((0,1))
            targets={"hip tab":(.276,.058,-.030),"upper tab":(.215,.009,.584),"lower tab":(.272,.053,.245),
                     "strap_chest":(.274,.030,.425),"strap_knee":(.233,.056,-.407),
                     "strap_belly":(.274,.030,.140),"ankle":(.207,.024,-.782),
                     "shin":(.233,.056,-.600),"boot":(.225,.044,-.715)}
            if route.endswith("tab"):
                assert np.linalg.norm(eye*[sign,1,1]-targets[route])<.004
            else:
                check_pleat(anchor, np.array(targets[route])*[sign,1,1])
            root=entry["bands"][b]["points"]
            seam=P[root[0]:root[1]].reshape(2,H.ROWS,-1,3)[:,:,0 if sign<0 else -1]
            if route == "upper tab":
                # The thickness axis must not turn inside out where the
                # shoulder leaves the main run, even at the outer selvage.
                if sign<0:
                    span=P[slice(*root)].reshape(2,H.ROWS,-1,3).mean(0)
                    assert np.all(np.diff(span[:,:8,1],axis=1)>0)
                path=np.concatenate((seam[None],anchor))
                mid=path.mean(1)
                normal=np.cross(np.diff(mid,axis=0),np.gradient(mid,axis=1)[:-1])
                normal/=np.linalg.norm(normal,axis=2,keepdims=True)
                orientation=(normal*(path[:-1,1]-path[:-1,0])).sum(2)
                assert np.all(-sign*orientation>0)
            if route == "lower tab":
                # The inside face of the lip sits at x = +/-284 mm here.
                # Check both edges of the web, including the last fitted row.
                assert max(np.abs(anchor[...,0]).max(), np.abs(seam[...,0]).max()) < .282
            assert np.linalg.norm(seam.mean((0,1))-anchor[0].mean((0,1)))<.018
            assert np.max(np.linalg.norm(np.diff(anchor.mean((1,2)),axis=0),axis=1))<.018
            used.update(range(i,j))
        for tail in entry["returns"]:
            i,j = tail["points"]
            rings = P[i:j].reshape(-1,4,3)
            anchor = P[tail["anchor"]]
            assert all(np.linalg.norm(anchor-p,axis=1).min()<1e-6 for p in rings[0])
            steps=np.linalg.norm(np.diff(rings.mean(1),axis=0),axis=1)
            assert .075 < sum(steps) < .205 and steps.min() > .0001 and steps.max()<.018
            assert all(np.linalg.norm(r[2]-r[1])>.022 for r in rings)
            used.update(range(i,j))
        # every point of the model is a band's or a piece's (a piece of the selection that is not on a band laid
        # here is the buckle of another strap of the SKED, left where the SKED has it: "kept"), or of a moulded clasp,
        # the web threaded through it and the knots at the foot cover
        assert used == baked_points(entry), name
        fitted, knots = clasps(name, entry, P, recs)
        drawn, cuts = drawn_points(recs), cut_stations(entry, recs)
        # the one stitch mark that was sewn between two keepers, on the diagonal over his right foot, and no other
        gone = marks_cut_out(entry, P, fitted)
        assert len(gone) == (4 if group(name) == "feet" else 0), name
        for k, c in fitted.items():
            # every part of it in its place round the two pins (62 mm to either end, 5.6 mm down and 10.4 mm up and
            # 43 mm to either side of a clasp whose pins are 76.5 mm apart)
            assert len(c["parts"]) == 47, (name, k)
            a, b = (P[pin].mean(0) for pin in c["pins"])
            size = np.linalg.norm(b - a) / 76.5
            x = (b - a) / np.linalg.norm(b - a)
            z = np.linalg.svd(P[c["pins"][0]] - a, full_matrices=False)[2][0]
            y = np.cross(z, x)
            clasp = (P[sum(c["parts"], [])] - (a + b) / 2) @ np.array([x, y * np.sign(y[1]), z]).T / size
            assert np.abs(clasp.max(0) - [62, 10.35, 43.1]).max() < 0.05 and np.abs(clasp.min(0) + [62, 5.6, 43.1]).max() < 0.05, (name, k)
            used.update(*c["parts"])
            # web from both cut ends, and the free end out of one of them: as long as the old one, and sealed
            assert None not in c["feeds"] and c["tail"], (name, k)
            old, = [t for t in entry["returns"] if t["band"] == k]
            span = lambda ids: np.linalg.norm(np.diff(P[ids].reshape(-1, 4, 3).mean(1), axis=0), axis=1).sum()
            more = FOOT_STOCK if (group(name), k) in GATHERED else 0
            assert abs(span(c["tail"][0]) - span(list(range(*old["points"]))) - more) < 0.0005, (name, k)
            assert any(f[3].endswith(b"seal.rvmat") for f in c["tail"][1])
            for ids, faces in (*c["feeds"], c["tail"]):
                assert all(max(np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1])) > 0.022 for r in P[ids].reshape(-1, 4, 3))
                used.update(ids)
            # and of the old: no buckle, no web between the keepers, no second free end
            for p in entry["pieces"]:
                if p["band"] == k and len(p["points"]) > 200:
                    stitch = set(p["points"]) & drawn - set(sum(c["pins"], []))
                    assert len(stitch) == (4 if (group(name), k) in GATHERED else 0)        # (on the web beside it)
                    gone.update(set(p["points"]) - set(sum(c["pins"], [])) - stitch)
            first, last = entry["bands"][k]["points"]
            gone.update(np.arange(first, last).reshape(2, H.ROWS, -1)[:, :, cuts[k]].ravel().tolist())
            gone.update(range(*old["points"]))
        assert len(knots) == (2 if group(name) == "feet" else 0), name
        for ids, faces in knots:
            start = P[ids[:4]].mean(0)
            assert np.linalg.norm(start - np.multiply(EYE, [np.sign(start[0]), 1, 1])) < 0.006
            used.update(ids)
        assert sorted(np.sign(P[ids[0], 0]) for ids, _ in knots) == ([-1, 1] if knots else [])
        assert used == set(range(len(P))), name
        assert set(range(len(P))) - drawn == gone, name
        for piece in entry["pieces"]:
            if piece["kind"] == "kept":
                assert piece["band"] is None


def test_exposed_sked_uses_one_fitted_assembly_per_restraint():
    cfg = (SKED / "config.cpp").read_text()
    entries = re.search(r"acmeStrapArcBare\[\] = \{([^}]+)", cfg)[1]
    paths = re.findall(r'"([^"]+)"', entries)
    groups = ["pelvis", "belly", "chest", "knee", "feet"]
    assert [p.split(chr(92))[-1] for p in paths] == [
        f"sked_strap_{group}_bare.p3d" for group in groups] + ["empty.p3d"] * 2
    for group in groups:
        points, faces = model(f"sked_strap_{group}_bare.p3d")
        assert np.isfinite(points).all()
        assert any(b"web" in f[2] for f in faces)
        assert any(b"web" not in f[2] for f in faces)
    _,_,_,selections=talon.read_lod0(SKED / "sked_wrapped.p3d",pattern=True)
    assert all(selections.get("strap_"+name) for name in groups)
    # Each thigh has two threaded lengths: one meets the native shell slot
    # beside the hand, the other descends between the legs to the litter.
    points, faces = model("sked_strap_pelvis_bare.p3d")
    runs = [points[sorted({v[0] for f in piece for v in f[0]})]
            for piece in H.components([f for f in faces if b"web" in f[2]])]
    assert len(runs) == 4
    for side in (-1, 1):
        thigh = [run for run in runs if side * run[:, 0].mean() > 0]
        assert len(thigh) == 2
        assert all(np.min(side * run[:, 0]) > 0 for run in thigh)
        outer, inner = sorted(thigh, key=lambda run: run[:, 1].min(), reverse=True)
        assert np.any((side * outer[:, 0] > .27) & (outer[:, 1] < .06) & (abs(outer[:, 2] + .03) < .024))
        assert np.any((side * inner[:, 0] < .01) & (inner[:, 1] < .035) & (inner[:, 2] < -.20))
        # The inner run travels back under the thigh and up to the same sewn tab.
        assert np.any((abs(inner[:, 0]) > .27) & (inner[:, 1] > .06) & (abs(inner[:, 2] + .03) < .024))
        for x in (.04, .08, .12, .16, .20):
            assert np.any((abs(side*inner[:, 0] - x) < .012) & (inner[:, 1] < .012))
        assert min(inner[:, 1].max(), outer[:, 1].max()) > .16
    fit = (ROOT / "addons/acme_sked_ace/functions/fn_strapFit.sqf").read_text(encoding="utf-8")
    # (any HPMK shell, also those whose TCCC card tape has a triage color: ACME_HPMK_Worn_T1 and so on; which set of
    # straps fits is decided in fn_strapProfile, for the straps being closed and for closed ones alike)
    assert "private _set = [_patient,_cfg] call acme_sked_fnc_strapProfile;" in fit
    stage = (ROOT / "addons/acme_sked_ace/functions/fn_strapStage.sqf").read_text(encoding="utf-8")
    assert "private _set = [_patient,configOf _litter] call acme_sked_fnc_strapProfile;" in stage
    profile = (ROOT / "addons/acme_sked_ace/functions/fn_strapProfile.sqf").read_text(encoding="utf-8")
    assert 'private _vest = vest _patient;' in profile and 'if (_vest find "ACME_HPMK_Worn" == 0) exitWith {' in profile
    # the builder of the HPMK straps writes only the five _hpmk models and its profiles
    src = (ROOT / "tools/build_sked_strap_hpmk.py").read_text(encoding="utf-8")
    assert "_bare" not in re.sub(r'""".*?"""', "", src, flags=re.S).replace("bare.", "")


def test_tow_webbing_is_rigidly_selected_across_all_visible_levels():
    import fit_hpmk_worn as mesh

    for name in ("sked_open.p3d", "sked_wrapped.p3d"):
        levels = [level for level in mesh.read(SKED / name) if level["res"] < 1000]
        assert levels
        for level in levels:
            points = len(level["pts"])
            selection = np.frombuffer(dict(level["tags"])["tow_strap"], dtype=np.uint8)
            assert selection[:points].any() and not selection[:points].all()
            for index, (vertices, *_material) in enumerate(level["faces"]):
                selected = selection[[vertex[0] for vertex in vertices]]
                assert np.all(selected == selection[points + index]), (name, level["res"], index)

def test_chest_lead_and_foot_cover_follow_tension():
    name = "sked_strap_chest_hpmk.p3d"
    P, _ = model(name)
    band, lo, _ = band_points(BAKED["straps"][name], P)[2]
    # A tight transverse strap cannot have an S-turn on the upper arm.
    for side in (-1, 1):
        line = lo[H.ROWS//2]
        line = line[side * line[:, 0] > 0][::side]
        assert np.maximum(0, np.diff(line[:, 2])).sum() < .004
        assert np.ptp(line[:, 2]) < .024

    name = "sked_strap_feet_hpmk.p3d"
    P, _ = model(name)
    bands = band_points(BAKED["straps"][name], P)
    for band, lo, _ in bands[2:]:
        # Both diagonals cross ABOVE the black transverse restraint.
        # The unsupported length should follow its chord to the instep.
        line = lo[H.ROWS//2]
        if line[0,2] < line[-1,2]:
            line = line[::-1]
        free = line[line[:,2] > -.836]
        arc = np.linalg.norm(np.diff(free,axis=0),axis=1).sum()
        assert arc > .18 and arc - np.linalg.norm(free[-1]-free[0]) < .004
        at_crossing = min(line,key=lambda p: abs(p[2]+.732))
        below = top_of(bands[0][2], at_crossing)
        assert below is not None and at_crossing[1] > below + .002


def test_no_square_turn_at_outer_rim():
    for name, entry in BAKED["straps"].items():
        P, _ = model(name)
        for first, stop, b, side, route in entry["anchors"]:
            if route.endswith("tab"):
                continue
            main = P[slice(*entry["bands"][b]["points"])].reshape(2,H.ROWS,-1,3)
            end = main.mean((0,1))[::side][-2:]
            path = P[first:stop].reshape(-1,2,H.EYE_ROWS,3).mean((1,2))
            steps = np.diff(np.vstack((end,path[1:16])),axis=0)
            tangents = steps / np.linalg.norm(steps,axis=1)[:,None]
            assert np.min(np.sum(tangents[1:]*tangents[:-1],axis=1)) > math.cos(math.radians(24)), (name,route,side)


def check_pleat(anchor, target):
    pts,_,faces,_ = H.talon.read_lod0(H.SOURCE,pattern=True)
    groups = H.components([f for f in faces if b"eyes." in f[-1]])
    eyes = [np.array(pts)[sorted({v[0] for f in g for v in f[0]}),:3]
            for g in groups if len(g)==144]
    eye=min(eyes,key=lambda q: np.linalg.norm(q.mean(0)-target))
    centre=eye.mean(0)
    axis=np.linalg.svd(eye-centre,full_matrices=False)[2][-1]
    if axis[0]*target[0]<0:
        axis=-axis
    def radii(cloud):
        delta=cloud-centre
        return np.linalg.norm(delta-np.outer(delta@axis,axis),axis=1)
    mid=anchor.mean(1)
    widths=np.linalg.norm(np.diff(mid,axis=1),axis=2).sum(1)
    # The first 11 mm blend out of the uneven blanket seam. Check
    # the existing fabric stretch limit there, then require constant
    # developed width across the roll and through the bore.
    travel=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(mid.mean(1),axis=0),axis=1))]
    assert np.max(abs(widths/widths[0]-1))<STRETCH
    assert np.ptp(widths[travel>.011])<.00001
    assert np.linalg.norm(mid[-1].mean(0)@axis-centre@axis+.009)<.0001
    assert min(mid[-1,[0,-1],1])-mid[-1,H.EYE_ROWS//2,1]>.005
    web=anchor.reshape(-1,3)
    throat=web[(abs((web-centre)@axis)<.0015) & (radii(web)<=max(radii(eye)))]
    assert len(throat)>0 and max(radii(throat))<min(radii(eye))
