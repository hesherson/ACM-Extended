"""B452, picture fault 3: "the HPMK hood and cord" (seen in the pictures taken for the SOCM handbook, 03a: a casualty
in the HPMK with an i-gel).

1. The draw cord of the hood was in loose pieces: both cords ran under the cloth for 3 to 4 cm between the ring
   round the face and the cord's lock (44 and 31 of their points, up to 4.6 mm under it), and the lock stood alone
   (14 of its points under the cloth). The cord is laid by its smoothed middle line, the cloth has creases. Now
   every ring of the cord and every toggle is set on the cloth (tools/fit_hpmk_worn.py, ON_CLOTH).
2. "Bits of the hood cut through the forehead": a dark sharp-edged piece on the skin beside the ring, in every view.
   It was no cloth: the level that casts the shadow came out of his skin short of the ring (180 places of it up to
   26 mm inside the ring's middle line within 2 cm of his measured head's surface, the nearest 2 mm), and the skin
   from there to the ring lay in the hood's shadow in full sun. Now that level lies inside his head where his face
   is and comes out of it under the ring and the hood (FACE_SHADOW).

Measured here on the four worn shells as the wrapped pose (acme_litter_side) shows them. The two shells for the
SKED are not built whole by the fit today (tools/hpmk_take_points.py says why): they took the changed points over.
How it looks was not judged in game here."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_hpmk_shell as H                                    # noqa: E402
import fit_hpmk_worn as F                                       # noqa: E402
import hpmk_take_points as T                                    # noqa: E402

CLOSED = ("hpmk_worn", "hpmk_worn_sked")
ALL = CLOSED + ("hpmk_worn_open", "hpmk_worn_open_sked")


@pytest.fixture(scope="module")
def fit():
    return F.Fit()


@pytest.fixture(scope="module")
def models():
    return {name: F.read(F.OUT / (name + ".p3d")) for name in ALL}


def laid(fit, lv):
    """A level of a worn shell as the wrapped pose shows it, in the scan's axes (across, along, up)."""
    n = len(lv["pts"])
    blend = np.zeros((n, 4, 4))
    for name, data in lv["tags"]:
        if not name.startswith("#") and name in fit.skin.M:
            blend += F.selection(lv, name)[:, None, None] * fit.skin.M[name][None]
    posed = np.einsum("nij,nj->ni", blend, np.hstack([lv["pts"][:, [0, 2, 1]], np.ones((n, 1))]))[:, :3]
    return (posed * np.array([-1.0, -1.0, 1.0])) @ fit.body.axes.T + fit.body.origin - np.array([0.0, 0.0, H.DECK])


def hood_tubes(lv):
    """The closed tubes of the hood in a level: the ring round the face, the cord's two ends, its lock and toggles.
    (The shell has no other closed tube.)"""
    return [ids for ids in F.parts(lv)[1:] if len(ids) < len(lv["pts"]) // 4 and F.tube(lv, ids)]


@pytest.mark.parametrize("name", CLOSED)
@pytest.mark.parametrize("level", (0, 1))
def test_the_cord_and_its_toggles_lie_on_the_cloth(fit, models, name, level):
    lv = models[name][level]
    tubes = hood_tubes(lv)
    # two toggles, the lock, two cords, and the ring round his face (half as many points in the second level)
    assert sorted(len(ids) for ids in tubes) == [18, 18, 40, 114, 114, 384 if level == 0 else 192]
    ring = max(tubes, key=len)
    points = [i for ids in tubes if ids is not ring for i in ids]
    off, _ = F.off_cloth(lv, laid(fit, lv), tubes, points)
    # (set 0.5 mm off it; the file's bone weights are whole 255ths, which moves a point a tenth of a millimetre)
    assert off.min() > 0.0002, "%d points of the cord under the cloth, the deepest %.1f mm" % ((off < 0).sum(), -off.min() * 1000)
    # and it was not thrown off it (before: 11 to 16 mm at the most, where the cloth has a crease under the lock)
    assert off.max() < 0.018, off.max()


@pytest.mark.parametrize("name", CLOSED)
def test_the_cord_keeps_its_line(fit, models, name):
    """Lifted ring by ring with a slope of one in four at most beside a lifted place: no kink."""
    lv = models[name][0]
    at = laid(fit, lv)
    cords = [ids for ids in hood_tubes(lv) if len(ids) == 114]
    assert len(cords) == 2
    for ids in cords:
        mid = F.along_tube(lv, ids, at[ids], 40)
        s = (mid - mid.mean(axis=0)) @ np.linalg.svd(mid - mid.mean(axis=0))[2][0]
        line, last = [], None
        for k in np.argsort(s):
            if last is None or s[k] - last > 0.0005:
                line.append([])
            line[-1].append(mid[k])
            last = s[k]
        line = np.array([np.mean(ring, axis=0) for ring in line])
        assert len(line) == 19
        steps = np.diff(line, axis=0)
        steps = steps / np.linalg.norm(steps, axis=1)[:, None]
        turn = np.degrees(np.arccos(np.clip((steps[1:] * steps[:-1]).sum(axis=1), -1, 1)))
        assert turn.max() < 30, turn.max()


def opening_of(fit, models, name):
    """The opening of the hood round his face as it lies, from the ring round it, and the ring's points. In an
    opened shell the hood ends in a hem under his chin, which cuts four points off the ring: what is left of it is
    no closed tube and is found by its count."""
    lv = models[name][0]
    at = laid(fit, lv)
    if "_open" in name:
        ring, = [ids for ids in F.parts(lv)[1:] if 370 <= len(ids) < 384]
    else:
        ring = max(hood_tubes(lv), key=len)
        assert len(ring) == 384
    return F.Opening(F.along_tube(lv, ring, at[ring], 40), fit.from_tool((fit.scan_head @ np.append(fit.drawn.middle, 1.0))[:3])), at[ring]


def places_over_the_face(fit, models, name):
    """Places of the level that casts the shadow (every 5 mm of its faces) inside the middle line of the ring round
    his face, seen from in front of the opening: how far inside the line each is, and how far inside his measured
    head."""
    opening, _ = opening_of(fit, models, name)
    shadow = [lv for lv in models[name] if 9000 < lv["res"] < 20000][0]
    at = laid(fit, shadow)
    beside, inside, grids = [], [], {}
    for vs, fl, tex, mat in shadow["faces"]:
        ids = [v[0] for v in vs]
        if np.isnan(opening.beside(at[ids])).all():
            continue
        for k in range(1, len(ids) - 1):
            a, b, c = at[ids[0]], at[ids[k]], at[ids[k + 1]]
            steps = max(2, int(np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / 0.005)))
            if steps not in grids:
                grids[steps] = np.array([(u / steps, w / steps) for u in range(steps + 1) for w in range(steps + 1 - u)])
            places = a + np.outer(grids[steps][:, 0], b - a) + np.outer(grids[steps][:, 1], c - a)
            far = opening.beside(places)
            places, far = places[far < 0], far[far < 0]
            if len(places):
                beside.append(-far)
                inside.append(fit.inside_head(places))
    return np.concatenate(beside), np.concatenate(inside)


@pytest.mark.parametrize("name", ("hpmk_worn_open", "hpmk_worn_open_sked"))
def test_the_ring_of_an_opened_shell_is_the_one_round_his_face(fit, models, name):
    opening, ring = opening_of(fit, models, name)
    closed, shut = opening_of(fit, models, name.replace("_open", ""))
    # (it lies some millimetres from the closed shell's: the opened hood is laid with the cover off his chest)
    assert np.median([np.linalg.norm(shut - p, axis=1).min() for p in ring]) < 0.006
    assert np.linalg.norm(opening.centre - closed.centre) < 0.008 and opening.faces @ closed.faces > 0.99


@pytest.mark.parametrize("name", ALL)
def test_the_shadow_comes_out_of_his_skin_under_the_ring_not_on_his_face(fit, models, name):
    beside, inside = places_over_the_face(fit, models, name)
    assert len(inside) > 2000, len(inside)
    # Each row: further inside the ring's middle line than the first, no place nearer his measured head's surface
    # than the second, inside. (That head is coarse: his skin showed through a hood 1.2 cm off it.)
    #   2 cm: the open skin of his face. As committed before: 13 to 17 mm, 56 to 201 places within 2 cm.
    #   12 mm: where the ring does not cover him (it is a tube 25 mm thick). Before: 6 to 11 mm, 688 to 976 places.
    #   FACE_SHADOW's third, from where the fit looks, under the ring's inner half. Before: 4 to 6 mm.
    # (What is left between the last two is under the ring at his chin, where its faces go on to his chest.)
    for further, least in ((0.020, 0.020), (0.012, 0.014), (F.FACE_SHADOW[2], 0.010)):
        near = (beside > further) & (inside < least - 0.0005)
        assert (beside > further).sum() > 1500
        assert not near.any(), "%d places further inside the ring's line than %d mm are within %d mm of his head's surface, the nearest %.1f mm" % (
            near.sum(), further * 1000, least * 1000, inside[near].min() * 1000)


@pytest.mark.parametrize("name", ALL)
def test_the_shape_that_casts_the_shadow_is_still_closed(models, name):
    shadow = [lv for lv in models[name] if 9000 < lv["res"] < 20000][0]
    edges = {}
    for vs, fl, tex, mat in shadow["faces"]:
        for k in range(len(vs)):
            e = tuple(sorted((vs[k][0], vs[(k + 1) % len(vs)][0])))
            edges[e] = edges.get(e, 0) + 1
    assert all(count == 2 for count in edges.values())


def test_the_fit_sets_the_cord_on_the_cloth_and_keeps_the_shadow_off_his_face():
    src = (ROOT / "tools/fit_hpmk_worn.py").read_text()
    assert "set_on_cloth(lv, target, hood_tubes)" in src and "self.face_free(target, lv[\"faces\"]" in src
    assert 0 < F.ON_CLOTH[0] <= 0.001 and 0 < F.ON_CLOTH[1] <= 0.5
    first, deep, under_ring, least, reach = F.FACE_SHADOW
    assert deep > least >= 0.02 and 0 < under_ring < 0.012 <= first < reach
    assert "self.ring = max(rings, key=len)" in src                  # (the ring is looked for in the drawing: the opened shells)


def test_a_point_on_a_triangle_is_found():
    a, b, c = (np.array([p], float) for p in ((0, 0, 0), (1, 0, 0), (0, 1, 0)))
    for p, on in (((0.2, 0.2, 0.5), (0.2, 0.2, 0)), ((-1, -1, 0.3), (0, 0, 0)), ((2, -1, 0), (1, 0, 0)), ((-1, 3, 0), (0, 1, 0)),
                  ((0.5, -2, 1), (0.5, 0, 0)), ((-2, 0.5, 1), (0, 0.5, 0)), ((1, 1, 2), (0.5, 0.5, 0))):
        assert np.allclose(F.nearest_on(np.array(p, float), a, b, c)[0], on), p


def _level(points, weights):
    n = len(points)
    faces = [[[[0, 0, 0.0, 0.0], [1, 1, 0.0, 0.0], [2, 2, 0.0, 0.0]], 0, b"t", b"m"], [[[1, 1, 0.0, 0.0], [2, 2, 0.0, 0.0], [3, 0, 0.0, 0.0]], 0, b"t", b"m"]]
    blob = bytearray(weights) + bytearray(len(faces))
    for f, (vs, fl, tex, mat) in enumerate(faces):
        blob[n + f] = 1 if all(blob[v[0]] for v in vs) else 0
    return dict(pts=np.array(points, float), nrm=np.eye(3), faces=faces, tags=[("head", bytes(blob)), ("#EndOfFile#", b"")], res=1.0, flags=np.zeros(n, "u4"))


def test_only_what_a_change_moved_is_taken_over():
    before = _level([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)], [1, 1, 1, 0])
    after = _level([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0.5)], [1, 1, 1, 1])
    after["nrm"] = np.array([(1, 0, 0), (0, 1, 0), (0, 0.6, 0.8)], float)
    mine = _level([(0, 0, 9), (1, 0, 0), (0, 1, 0), (1, 1, 0)], [1, 1, 1, 0])           # (its first point is elsewhere)
    new, points, normals = T.taken(before, after, mine)
    assert (points, normals) == (1, 1)
    assert new["pts"].tolist() == [[0, 0, 9], [1, 0, 0], [0, 1, 0], [1, 1, 0.5]]         # only the moved point
    assert new["nrm"][2].tolist() == [0, 0.6, 0.8] and new["nrm"][0].tolist() == [1, 0, 0]
    assert dict(new["tags"])["head"] == bytes([1, 1, 1, 1, 1, 1])                        # bound, and its face with it
    # a point to take over that is not where the build before the change has it: nothing is written
    elsewhere = _level([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0.2)], [1, 1, 1, 0])
    with pytest.raises(SystemExit):
        T.taken(before, after, elsewhere)
    # a level the change does not touch is kept, however it is laid out
    other = _level([(5, 5, 5)] * 4 + [(6, 6, 6)], [1, 1, 1, 0, 0])
    assert T.taken(before, before, other)[0] is other
