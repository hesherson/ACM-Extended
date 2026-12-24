"""B410 (2026-11-28): "the HPMK still has these really sharp and jagged edges, especially around the hood area." (two
pictures of a wrapped casualty: from above the face the rim of the hood and the folds round it in sawteeth and
slivers; from behind the head dark see-through holes in the creases and one on the right flank.)

Measured on the worn shells as the wrapped pose (acme_litter_side) shows them, against the model as drawn
(tools/assets/hpmk_worn_source.p3d): what tools/fit_hpmk_worn.py made of the hood. Before B410 (B409's models):
the elastic ring round the face folded flat (36 of its edges at more than 120 degrees, drawn 0) and doubled with a
second skin that crossed the first; the hood's cap sharpened by 30 degrees and more at 432 edges and lit face by
face; the drawn bag's pocket under the hood laid over him beside his head (82 faces turned over there, its hem's
edges stretched up to 33 times). How it looks was not judged in game here."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_hpmk_shell as H                                    # noqa: E402
import fit_hpmk_worn as F                                       # noqa: E402

MODELS = ("hpmk_worn", "hpmk_worn_sked")


def _angles(q):
    """The three angles (degrees) of triangles q (n, 3, 3)."""
    out = []
    for j in range(3):
        u, w = q[:, (j + 1) % 3] - q[:, j], q[:, (j + 2) % 3] - q[:, j]
        c = (u * w).sum(1) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(w, axis=1), 1e-12)
        out.append(np.degrees(np.arccos(np.clip(c, -1, 1))))
    return np.stack(out, 1)


@pytest.fixture(scope="module")
def drawn():
    src = F.read(F.SOURCE)[0]
    parts = F.parts(src)
    hood = np.clip(F.selection(src, "head") + F.selection(src, "neck1"), 0, 1)
    tubes = [ids for ids in parts[1:] if all(hood[i] > 0.5 for i in ids) and F.tube(src, ids)]
    return dict(lv=src, cap=set(parts[1]), tubes=tubes, hood=hood)


@pytest.fixture(scope="module")
def skin():
    return H.Skin(H.Body())


@pytest.fixture(scope="module", params=MODELS)
def worn(request, skin):
    """The finest level of a worn shell, posed as the wrapped pose shows it (the pose's working axes)."""
    lv = F.read(F.OUT / (request.param + ".p3d"))[0]
    # (B443: the TCCC card, tools/hpmk_tccc_card.py, comes after the drawn points: measured here is the drawn shell)
    n = len(F.read(F.SOURCE)[0]["pts"])
    lv = dict(lv, pts=lv["pts"][:n], faces=[f for f in lv["faces"] if all(v[0] < n for v in f[0])],
              tags=[(t, d if t.startswith("#") else d[:n]) for t, d in lv["tags"]])
    blend = np.zeros((n, 4, 4))
    weights = {}
    for name, data in lv["tags"]:
        if not name.startswith("#") and name in skin.M:
            weights[name] = F.selection(lv, name)
            blend += weights[name][:, None, None] * skin.M[name][None]
    rest = np.hstack([lv["pts"][:, [0, 2, 1]], np.ones((n, 1))])
    posed = np.einsum("nij,nj->ni", blend, rest)[:, :3]
    tris = []          # (three points, the face it is of)
    for f, (vs, fl, tex, mat) in enumerate(lv["faces"]):
        for k in range(1, len(vs) - 1):
            tris.append((vs[0][0], vs[k][0], vs[k + 1][0], f))
    tris = np.array(tris)
    head = weights["head"]
    return dict(name=request.param, lv=lv, posed=posed, turn=blend[:, :3, :3], tris=tris,
                hood=(head > 0.02)[tris[:, :3]].any(axis=1))


def test_the_closed_bag_keeps_the_drawn_points(worn, drawn):
    # (what follows compares point for point with the drawing)
    assert len(worn["lv"]["pts"]) == len(drawn["lv"]["pts"])


def test_no_edge_round_the_hood_is_stretched_into_a_sliver(worn, drawn):
    edges = set()
    for a, b, c, f in worn["tris"][worn["hood"]]:
        edges |= {tuple(sorted(e)) for e in ((a, b), (b, c), (c, a))}
    e = np.array(sorted(edges))
    was = np.linalg.norm(drawn["lv"]["pts"][e[:, 0]] - drawn["lv"]["pts"][e[:, 1]], axis=1)
    now = np.linalg.norm(worn["posed"][e[:, 0]] - worn["posed"][e[:, 1]], axis=1)
    stretch = now[was > 1e-4] / was[was > 1e-4]
    # B409: up to 32.9 times (the pocket's hem, 0.8 mm drawn, 2.7 cm laid), 1290 edges over twice; B410: 8.8 and 8.2
    assert stretch.max() < 10.0, stretch.max()
    assert np.percentile(stretch, 99) < 6.0


def test_the_fit_makes_few_needle_triangles_round_the_hood(worn, drawn):
    t = worn["tris"][worn["hood"]][:, :3]
    now = _angles(worn["posed"][t]).min(axis=1)
    was = _angles(drawn["lv"]["pts"][t]).min(axis=1)
    made = (now < 2.0) & (was >= 5.0)            # under 2 degrees as laid, drawn at 5 or more
    of_hood = (drawn["hood"][t] >= 0.5).all(axis=1)
    # the hood itself: B409 8, B410 none
    assert (made & of_hood).sum() == 0
    # the rest are of the pocket under his head (its hem drawn in 1 mm strips): B409 866 and 907 (in a SKED), laid
    # over him beside his head; B410 488 and 531, lying under it
    assert (made & ~of_hood).sum() <= 560, (made & ~of_hood).sum()


def test_the_ring_round_the_face_the_cord_and_its_toggles_are_whole_tubes(worn, drawn):
    lv, P = worn["lv"], worn["posed"]
    count = {}
    for vs, fl, tex, mat in lv["faces"]:
        key = frozenset(v[0] for v in vs)
        count[key] = count.get(key, 0) + 1
    assert len(drawn["tubes"]) == 6                 # the ring, the cord's two ends, three toggles
    for ids in drawn["tubes"]:
        members = set(ids)
        faces = [vs for vs, fl, tex, mat in lv["faces"] if vs[0][0] in members]
        # one skin: a closed tube is given no inside (its second skin crossed the first: slivers of its back)
        assert all(count[frozenset(v[0] for v in vs)] == 1 for vs in faces)
        # no face of it turned over against its neighbour (B409: the cord's at up to 180 degrees)
        creases = _dihedrals(lv["faces"], P, members)
        assert (creases > 150).sum() == 0, (len(ids), (creases > 150).sum())


def test_the_wrapped_pose_puts_every_point_where_it_was_laid(worn, skin):
    """Each point's weights add up to one in the file's own 255ths. (B409 rounded each weight by itself: off by up
    to a 255th, the pose put points up to 4.8 mm off where they were laid, 2.9 mm on the hood: enough to fold the
    hood's 3 mm cord.) Against the preview the generator writes of the shell as laid (scan axes)."""
    lv = worn["lv"]
    total = np.zeros(len(lv["pts"]))
    for name, data in lv["tags"]:
        if not name.startswith("#"):
            total += F.selection(lv, name)
    assert np.abs(total - 1).max() < 1e-6, np.abs(total - 1).max()
    laid = np.array([[float(t) for t in line.split()[1:4]]
                     for line in (ROOT / "tools/assets" / (worn["name"] + "_preview.obj")).read_text().splitlines()
                     if line.startswith("v ")])
    tool = np.array([skin.to_tool(p) for p in laid])
    assert np.linalg.norm(worn["posed"] - tool, axis=1).max() < 1e-4


def test_the_ring_round_the_face_keeps_its_drawn_roundness(worn, drawn):
    ring = max(drawn["tubes"], key=len)
    creases = _dihedrals(worn["lv"]["faces"], worn["posed"], set(ring))
    drawn_creases = _dihedrals(drawn["lv"]["faces"], drawn["lv"]["pts"], set(ring))
    # drawn as an eight-sided tube (45 degrees at most); B409 folded flat: 36 edges over 120, 191 over 60
    assert drawn_creases.max() < 50
    assert (creases > 120).sum() == 0 and (creases > 60).sum() <= 12, ((creases > 120).sum(), (creases > 60).sum())


def test_the_hood_s_crumples_are_soft(worn, drawn):
    creases = _dihedrals(worn["lv"]["faces"], worn["posed"], drawn["cap"])
    drawn_creases = _dihedrals(drawn["lv"]["faces"], drawn["lv"]["pts"], drawn["cap"])
    # drawn: 278 edges over 60 degrees, 44 over 120. B409 as worn: 437 and 80. B410: 81 and 34 (83 and 39 in a SKED)
    assert (creases > 60).sum() <= 100, (creases > 60).sum()
    assert (creases > 120).sum() <= (drawn_creases > 120).sum(), (creases > 120).sum()


def test_the_hood_is_lit_as_its_surface_lies(worn, drawn):
    lv, P, R = worn["lv"], worn["posed"], worn["turn"]
    soft = drawn["cap"] | set().union(*map(set, drawn["tubes"]))
    nrm = lv["nrm"][:, [0, 2, 1]]
    against = 0
    corners = 0
    for vs, fl, tex, mat in lv["faces"]:
        if not all(v[0] in soft for v in vs):
            continue
        q = P[[v[0] for v in vs]]
        face = np.cross(q[1] - q[0], q[2] - q[0])
        for v in vs:
            # (the file keeps normals pointing in: posed and turned round they point out, as the face does here)
            n = -(R[v[0]] @ nrm[v[1]])
            corners += 1
            against += n @ face <= 0
    # B409: the drawn normals kept, the hood lit face by face (45 degrees apart at a point on the average)
    assert corners > 3000 and against == 0, against
    sharp = [np.frombuffer(data, "<u4").reshape(-1, 2) for name, data in lv["tags"] if name == "#SharpEdges#"][0]
    assert not any(a in soft and b in soft for a, b in sharp.tolist())


def test_the_pocket_under_the_hood_lies_under_his_head(worn, drawn):
    """The drawn bag's pocket the hood sits in (its floor faces forward though it lies at the back) is bottom
    sheet: B409 laid it over him beside his head."""
    src = drawn["lv"]["pts"]
    d = -src[:, 2]
    facing = F.point_normals(drawn["lv"])[:, 0]
    floor = (drawn["hood"] < 0.5) & (src[:, 1] > 0.70) & (np.abs(src[:, 0]) < 0.12) & (d < -0.135) & (facing > 0.3)
    assert floor.sum() > 300
    # no higher than 6 cm over the lowest of the hood (which lies on what he lies on); B409: 10 cm over it
    low = worn["posed"][drawn["hood"] > 0.5][:, 2].min()
    assert worn["posed"][floor][:, 2].max() < low + 0.06, worn["posed"][floor][:, 2].max() - low


def _dihedrals(faces, pts, members):
    """The angles (degrees) between neighbouring triangles of a set of points' faces (each face once)."""
    seen, by_edge = set(), {}
    for vs, fl, tex, mat in faces:
        ids = [v[0] for v in vs]
        if not all(i in members for i in ids) or frozenset(ids) in seen:
            continue
        seen.add(frozenset(ids))
        for k in range(1, len(ids) - 1):
            t = (ids[0], ids[k], ids[k + 1])
            n = np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]])
            if np.linalg.norm(n) < 1e-12:
                continue
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                by_edge.setdefault((min(a, b), max(a, b)), []).append((n / np.linalg.norm(n), (a, b)))
    out = []
    for pair in by_edge.values():
        if len(pair) == 2:
            (n1, e1), (n2, e2) = pair
            out.append(np.degrees(np.arccos(np.clip(n1 @ n2 * (1.0 if e1 != e2 else -1.0), -1, 1))))
    return np.array(out)


def test_the_generator_reads_the_head_smoothly_and_lays_tubes_whole():
    text = (ROOT / "tools/fit_hpmk_worn.py").read_text(encoding="utf-8")
    hood = text[text.index("    def hood(self, rest"):text.index("    def level(self")]
    assert "self.drawn.at(self.drawn.head, v)" in hood and ".bin(" not in hood
    assert "POCKET = ((0.57, 0.62), (0.16, 0.30), (-0.13, -0.05))" in text
    assert "HOOD_SMOOTH = (4, 0.5, -0.53)" in text
    assert "for point, normal, u, v in turned_over(corners):" in text           # an inside on the drawn diagonal
    assert "target[ids] = whole + (target[ids] - whole).mean(axis=0)" in text      # a tube laid whole
    assert "w = in_bytes(w)" in text                                                  # weights in whole 255ths
    # (in game, 2026-11-28, after the first B410 build) the shoulders' corners rounded down, crumples kept there,
    # and the level that casts the shadow brought inside the cloth at the head end
    assert "CORNER = ((0.55, 0.62), 0.6)" in text and "END_ROUND = ((0.58, 0.74), 0.1)" in text
    assert "self.into_visual(target, lv[\"faces\"]" in text


def _along(worn, skin, P):
    """How far along him from his pelvis toward his head (m), pose axes."""
    return -(P[:, 1] - skin.posed("pelvis", skin.piv["pelvis"])[1])


def test_the_shoulders_corners_come_down_to_what_he_lies_on(worn, drawn, skin):
    """Seen in game after the first B410 build: the bag's head-end corners lay as flat boards left and right of the
    hood, their front edge a straight wall 5 cm high. Now the cloth comes down toward the bag's end. (Not in a
    SKED: its chest strap runs over his shoulders there and was laid on the bag as it is.)"""
    if worn["name"] == "hpmk_worn_sked":
        pytest.skip("in a SKED the corners are left as the strap over them was laid")
    src = drawn["lv"]["pts"]
    end = (drawn["hood"] < 0.5) & (src[:, 1] > 0.68) & (np.abs(src[:, 0]) > 0.18)
    assert end.sum() > 50
    low = worn["posed"][drawn["hood"] > 0.5][:, 2].min()          # (what he lies on, about)
    # the first B410 build: up to 6.7 cm over it there
    assert worn["posed"][end][:, 2].max() - low < 0.035, worn["posed"][end][:, 2].max() - low


def test_the_lit_cloth_at_the_head_end_is_not_inside_the_shadow(worn, skin):
    """What lies inside the shape that casts the shadow is drawn shadowed: where that shape stood out of the
    rounded cloth on his shoulders beside the hood, the cloth showed crisp dark patches (in game, after the first
    B410 build). Every face of the bag's cloth that faces up at the head end (0.45 to 0.85 m along him, not the
    hood, not on the ground) is tested: is a point just over it inside the shadow's closed shape (rays upward)?"""
    lv = worn["lv"]
    shadow = [level for level in F.read(F.OUT / (worn["name"] + ".p3d")) if 9000 < level["res"] < 20000][0]
    n = len(shadow["pts"])
    blend = np.zeros((n, 4, 4))
    for name, data in shadow["tags"]:
        if not name.startswith("#") and name in skin.M:
            blend += F.selection(shadow, name)[:, None, None] * skin.M[name][None]
    S = np.einsum("nij,nj->ni", blend, np.hstack([shadow["pts"][:, [0, 2, 1]], np.ones((n, 1))]))[:, :3]
    tri = np.array([(vs[0][0], vs[k][0], vs[k + 1][0]) for vs, fl, tex, mat in shadow["faces"] for k in range(1, len(vs) - 1)])
    a, b, c = S[tri[:, 0]], S[tri[:, 1]], S[tri[:, 2]]
    P, head = worn["posed"], F.selection(lv, "head")
    tested, inside, seen = 0, 0, set()
    for vs, fl, tex, mat in lv["faces"]:
        ids = [v[0] for v in vs]
        if frozenset(ids) in seen or head[ids].max() >= 0.5:
            continue
        seen.add(frozenset(ids))
        q = P[ids]
        nrm = np.cross(q[1] - q[0], q[2] - q[0])           # (pointing out, in these axes)
        if np.linalg.norm(nrm) < 1e-12 or nrm[2] < 0.3 * np.linalg.norm(nrm):
            continue
        p = q.mean(axis=0) + nrm / np.linalg.norm(nrm) * 0.001
        if p[2] < 0.03 or not 0.45 < _along(worn, skin, p[None])[0] < 0.85:
            continue
        tested += 1
        v0, v1, v2 = a[:, :2] - p[:2], b[:, :2] - p[:2], c[:, :2] - p[:2]
        d1 = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
        d2 = v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0]
        d3 = v2[:, 0] * v0[:, 1] - v2[:, 1] * v0[:, 0]
        over = (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))) & (np.abs(d1 + d2 + d3) > 1e-14)
        t = d1[over] + d2[over] + d3[over]
        z = (d2[over] * a[over, 2] + d3[over] * b[over, 2] + d1[over] * c[over, 2]) / t
        inside += int((z > p[2]).sum()) % 2
    # B409 232, the first B410 build 220 (191 in a SKED), most on his shoulders; now 22 and 25
    assert tested > 1000 and inside <= 40, (tested, inside)
