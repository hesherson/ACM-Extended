"""Model-space contact checks. Set ACME_ACE_IV_MODELS to the directory containing
source{volume}.p3d (ACE MLOD) and iv{volume}.p3d (the corresponding ODOL v75).
The review workspace already has these fixtures in _review/iv-endpoints.
"""
import ast
import math
import os
from pathlib import Path
import re
import struct

import numpy as np
import pytest

from build_ventway_o2 import read


ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons/acm_extended"
MODELS = ADDON / "models"
ACE = Path(os.getenv("ACME_ACE_IV_MODELS", ROOT.parent.parent / "iv-endpoints"))
INIT = (ADDON / "functions/fn_ivRigInit.sqf").read_text()
BAG = (ADDON / "functions/fn_ivRigBag.sqf").read_text()


def vector(text, pattern):
    return np.array(ast.literal_eval(re.search(pattern, text)[1]))


CLIP = vector(INIT, r"ACME_ivRigClipOffset = (\[[^\]]+\]);")
PIVOT = vector(BAG, r"_pivot = ACME_ivRigClipOffset vectorAdd (\[[^\]]+\]);")


def triangles(model, center=(0, 0, 0)):
    lod = read(model)[0]
    points = np.asarray(lod["pts"])[:, :3] - center
    indices = []
    for count, corners, *_ in lod["faces"]:
        for i in range(1, count - 1):
            indices.append([corners[j][0] for j in (0, i, i + 1)])
    return points[indices]


def intersections(mesh, axes, location, depth_axis):
    """Ray through the visual triangles, with barycentric depth interpolation."""
    a, b = axes
    base, b1, b2 = mesh.transpose(1, 0, 2)
    e1, e2 = b1 - base, b2 - base
    det = e1[:, a] * e2[:, b] - e1[:, b] * e2[:, a]
    det[np.abs(det) < 1e-14] = np.nan
    dx, dy = (location - base[:, axes]).T
    s = (dx * e2[:, b] - dy * e2[:, a]) / det
    t = (dy * e1[:, a] - dx * e1[:, b]) / det
    inside = (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8)
    depths = (base[:, depth_axis] + s * e1[:, depth_axis] + t * e2[:, depth_axis])
    return np.unique(depths[inside].round(8))


def test_visible_cord_contacts_inner_crown():
    steel = triangles(MODELS / "iv_carabiner.p3d")
    cord = triangles(MODELS / "acme_cord_link.p3d")
    radius = np.max(np.linalg.norm(cord[:, :, [0, 2]], axis=2))
    assert "[_anchor,_clip,ACME_ivRigClipOffset,[0,0,1],true] call ACME_ivRigSeat" in INIT
    for x in (-0.001, 0, 0.001):
        lower_out, lower_in, upper_in, upper_out = intersections(
            steel, (0, 2), [x, -CLIP[1]], 1) + CLIP[2]
        assert lower_out < lower_in < -radius
        assert abs(upper_in - radius) < 0.0001 < upper_out - upper_in


@pytest.mark.parametrize("volume,scale", [(250, 2/3), (500, 1), (1000, 4/3)])
def test_lower_steel_passes_through_sealed_film_at_full_swing(volume, scale):
    if not ACE.is_dir():
        pytest.skip("supply the ACE reference models with ACME_ACE_IV_MODELS")
    odol = (ACE / f"iv{volume}.p3d").read_bytes()
    assert odol[:8] == b"ODOLK\0\0\0"
    center = struct.unpack_from("<3f", odol, 145)
    film = triangles(ACE / f"source{volume}.p3d", center)
    for bound, offset in ((np.min, 89), (np.max, 101)):
        assert np.allclose(bound(film, axis=(0, 1)), struct.unpack_from("<3f", odol, offset), atol=1e-6)
    steel = triangles(MODELS / "iv_carabiner.p3d")
    midpoint, half_bar = map(float, re.search(r"_radius = ([\d.]+) \* _scale \+ ([\d.]+);", BAG).groups())
    radius = midpoint * scale + half_bar
    # Probe across the lower bar and the front, centre and back of the film.
    # A further millimetre on either side must still be thin sealed film.
    for forward in (-0.001129 * scale, 0, 0.001129 * scale):
        for x in (-0.003, 0, 0.003):
            floor, bearing, *_ = intersections(steel, (0, 2), [x, PIVOT[1] + forward], 1)
            if x == forward == 0:
                assert abs(bearing - PIVOT[2]) < 0.00001
            for angle in (-8, 0, 8):
                sine, cosine = math.sin(math.radians(angle)), math.cos(math.radians(angle))
                for z in (floor - 0.001, bearing + 0.001):
                    dz = z - PIVOT[2]
                    # Inverse of attachTo + setVectorDirAndUp in the slot frame.
                    bag_x = -cosine * x - sine * dz
                    bag_up = sine * x - cosine * dz - radius
                    front, back = intersections(film, (0, 1), [bag_x, bag_up], 2)
                    assert front < 0 < back
                    assert abs((back - front) - 0.002258 * scale) < 0.00002


def test_staged_and_connected_bags_use_the_same_hardware():
    for name in ("ivStandStagedVisual", "ivStandVisual"):
        source = (ADDON / f"functions/fn_{name}.sqf").read_text()
        assert "[_stand,_bag,_model] call ACME_fnc_ivRigBag" in source
        assert "ACME_ivBagHanger" not in source
    assert "createSimpleObject" not in BAG
    assert not (MODELS / "iv_bag_hanger.p3d").exists()


@pytest.mark.parametrize("suffix", ["", "_blood", "_plasma", "_propofol"])
def test_winding_covers_whole_flexible_link(suffix):
    for lod in read(MODELS / f"qtts_link{suffix}.p3d")[:2]:
        faces = [face for face in lod["faces"] if face[3].endswith(b"qtts_winding_ca.paa")]
        corners = [v for count, vertices, *_ in faces for v in vertices[:count]]
        heights = [lod["pts"][v[0]][1] for v in corners]
        repeats = [v[3] for v in corners]
        assert [min(heights), max(heights)] == pytest.approx([0, .05])
        assert max(repeats) - min(repeats) == pytest.approx(5)


@pytest.mark.parametrize("name", ["qtts_clip_warmed", "qtts_clip_pair_warmed", "qtts_clip_warmed_idle",
                                  "qtts_warmed_bottle", "qtts_pair_warmed_500"])
def test_quantum_inlet_and_card_orientation(name):
    # The edge card stands off the cartridge across the line and enters the
    # pocket under the controller, behind its printed face. Ten gold fingers
    # on each face of the card, one face toward the bags and one away.
    from build_qtts_set import RIB
    for lod in read(MODELS / (name + ".p3d"))[:2]:
        points = np.array(lod["pts"])[:,:3]
        def corners(face):
            return points[[v[0] for v in face[1][:face[0]]]]
        label = np.concatenate([corners(f) for f in lod["faces"] if f[3].endswith(b"qtts_controller_co.paa")])
        pads = [corners(f) for f in lod["faces"] if f[3] == RIB.encode() and f[0] == 4]
        assert len(pads) == 20
        assert len({round(float(pad[0,1]), 6) for pad in pads}) == 2
        for pad in pads:
            assert np.ptp(pad[:,1]) < 1e-7
            assert np.ptp(pad[:,2]) > 7 * np.ptp(pad[:,0])
            assert min(label[:,2]) < max(pad[:,2]) < max(label[:,2])
            assert min(label[:,0]) < min(pad[:,0]) < max(label[:,0])


def test_knot_starts_on_cord_and_reaches_the_wall():
    lod = read(MODELS / "acme_cord_pin.p3d")[0]
    points = np.asarray(lod["pts"])[:, :3]
    # File-space Z points out of the clicked surface. The model origin is the
    # standing end, 45 mm out from the wall, so the bight must reach behind it.
    assert np.allclose(points[:8].mean(axis=0), 0, atol=1e-6)
    assert np.allclose(np.linalg.norm(points[:8], axis=1), .002, atol=1e-6)
    assert -.050 < points[:, 2].min() < -.045
    cord_face = read(MODELS / "acme_cord_link.p3d")[0]["faces"][0]
    assert all(face[3:] == cord_face[3:] for face in lod["faces"])


def test_y_spike_and_roller_at_model_scale():
    for lod in read(MODELS / "qtts_spike.p3d")[:2]:
        mm = np.asarray(lod["pts"])[:, :3] * 1000
        assert mm[:, 1].min() == pytest.approx(-28)
        neck = mm[np.isclose(mm[:, 1], -4)]
        assert np.linalg.norm(neck[:, [0, 2]], axis=1) == pytest.approx(2.8)
    for lod in read(MODELS / "qtts_clamp.p3d")[:2]:
        mm = np.asarray(lod["pts"])[:, :3] * 1000
        assert mm[:, 1].min() == pytest.approx(0)
        assert mm[:, 1].max() == pytest.approx(42)
        assert np.ptp(mm[:, 0]) == pytest.approx(11.4)


def test_battery_case_has_taper_and_recess_inside_catalog_envelope():
    from build_qtts_set import TAN, CLIP_CASE, SOCKET
    levels = read(MODELS / "qtts_clip_battery.p3d")
    lod = levels[0]
    ids = {vertex[0] for face in lod["faces"] if face[3] == TAN.encode()
           for vertex in face[1][:face[0]]}
    mm = np.asarray(lod["pts"])[list(ids), :3] * 1000 - CLIP_CASE
    assert np.ptp(mm[:, 0]) == pytest.approx(82.55)
    assert np.ptp(mm[:, 1]) == pytest.approx(114.3)
    assert np.ptp(mm[:, 2]) == pytest.approx(31.75)
    assert np.max(np.abs(mm[mm[:, 1] < -54, 0])) < 31
    # The socket end is recessed 3 mm between its corners, and the lead's
    # plug meets the mouth of the socket that stands in that recess.
    assert mm[np.abs(mm[:, 0]) < 6, 1].max() <= 54.151
    names = [name for name, _ in levels[-1]["tags"]]
    mouth = np.asarray(levels[-1]["pts"])[names.index(b"power_out"), :3] * 1000 - CLIP_CASE
    assert mouth == pytest.approx(SOCKET, abs=.001)
    assert 54.15 < mouth[1] < 114.3 / 2 + 3.001


@pytest.mark.parametrize("lit,idle", [("qtts_hanging_pack", "qtts_hanging_pack_idle"),
                                      ("qtts_clip_warmed", "qtts_clip_warmed_idle"),
                                      ("qtts_clip_pair_warmed", "qtts_clip_pair_warmed_idle")])
def test_green_lamps_glow_only_on_a_running_warmer(lit, idle):
    # The lamps are self-lit, so they show at night. A staged set keeps the
    # same shape and sockets with its lamps dark.
    running, staged = read(MODELS / (lit + ".p3d")), read(MODELS / (idle + ".p3d"))
    for on, off in zip(running[:2], staged[:2]):
        for material in (b"qtts_indicator.rvmat", b"qtts_glow.rvmat"):
            assert any(face[4].endswith(material) for face in on["faces"])
            assert not any(face[4].endswith(material) for face in off["faces"])
    assert running[-1] == staged[-1]
    for script, model in (("fn_ivSetHardware.sqf", '"_idle",""] select _running'),
                          ("fn_ivRigWarmer.sqf", '"_idle",""] select _lit')):
        assert model in (ADDON / "functions" / script).read_text()


def lamp_components(lod, suffix):
    components = []
    for count, corners, _, texture, material in lod["faces"]:
        if not material.endswith(suffix):
            continue
        if suffix == b"qtts_glow.rvmat":
            assert texture.endswith(b"qtts_glow_ca.paa")
        vertices = {corner[0] for corner in corners[:count]}
        for component in components.copy():
            if vertices & component:
                vertices.update(component)
                components.remove(component)
        components.append(vertices)
    return components


@pytest.mark.parametrize("name", ["qtts_clip_battery", "qtts_hanging_pack",
                                  "qtts_clip_warmed", "qtts_clip_pair_warmed"] + [
    "qtts_" + part + size for part in ("held_battery_", "warmed_", "pair_warmed_")
    for size in ("250", "500", "1000", "bottle")])
def test_quantum_glow_follows_each_active_light(name):
    # Both detail levels must have the same continuous light patches.
    for lod in read(MODELS / (name + ".p3d"))[:2]:
        lenses = lamp_components(lod, b"qtts_indicator.rvmat")
        patches = lamp_components(lod, b"qtts_glow.rvmat")
        assert len(lenses) == len(patches) > 0
        points = np.asarray(lod["pts"])[:, :3] * 1000
        # The two controller bars have transparent extensions past their
        # ends. Compare the curved strip itself, excluding those UV edges.
        strip = {idx for count, corners, _, _, mat in lod["faces"]
                 if mat.endswith(b"qtts_glow.rvmat")
                 for idx, _, _, v in corners[:count] if 0 < v < 1}
        centres = [points[sorted((p & strip) or p)].mean(axis=0) for p in patches]
        for lens in lenses:
            centre = points[sorted(lens)].mean(axis=0)
            assert np.min(np.linalg.norm(centres - centre, axis=1)) < .25


@pytest.mark.parametrize("name,x_mm,chamber_mm", [
    ("qtts_clip_pair_warmed", 50, 335), ("qtts_pair_warmed_500", 50, 335),
    ("qtts_cold_tail", 50, 335), ("qtts_clip_warmed", 0, 135),
    ("qtts_warmed_bottle", 0, 135),
])
def test_wrapped_line_runs_plumb_through_fluid_connector(name, x_mm, chamber_mm):
    for lod in read(MODELS / (name + ".p3d"))[:2]:
        rings = {v[0] for f in lod["faces"] if f[3].endswith(b"qtts_winding_ca.paa")
                 for v in f[1][:f[0]]}
        mm = np.asarray(lod["pts"])[sorted(rings), :3] * 1000
        levels = np.unique(mm[:, 1].round(3))
        assert [min(levels), max(levels)] == pytest.approx([chamber_mm, 503])
        for height in levels:
            ring = mm[np.isclose(mm[:, 1], height, atol=.001)]
            assert ring[:, [0, 2]].mean(axis=0) == pytest.approx([x_mm, 0], abs=.001)



def test_shared_chamber_hides_only_the_single_bag_spike_and_vent():
    for lod in read(MODELS / "iv_drip_chamber.p3d")[:2]:
        points = np.asarray(lod["pts"])[:, :3]
        tags = dict(lod["tags"])

        def selected(name):
            return np.frombuffer(tags[name], dtype=np.uint8, count=len(points)) != 0

        head = selected(b"singleHead")
        assert points[head, 1].min() == pytest.approx(-.018)
        assert points[head, 1].max() == pytest.approx(.015)
        assert points[~head, 1].min() >= .0139
        for name in (b"fluid", b"drop", b"jet", b"clampBody"):
            assert selected(name).any()
            assert not (head & selected(name)).any()


@pytest.mark.parametrize("volume", [250, 500, 1000])
def test_bag_chamber_pin_follows_port_through_all_piercing_rings(volume):
    visual, memory = read(MODELS / f"IVBag_{volume}ml.p3d")
    points = np.asarray(visual["pts"])[:, :3]
    rim = (points[:,0] > 0) & (points[:,1] > points[:,1].max() - .002)
    mouth = points[rim].mean(0)
    # Measure the stem axis between the two rings joined by its side faces.
    base = set()
    for count, corners, *_ in visual["faces"]:
        ids = [corner[0] for corner in corners[:count]]
        if rim[ids].any():
            base.update(i for i in ids if not rim[i])
    assert len(base) == 6
    axis = mouth - points[sorted(base)].mean(0)
    axis /= np.linalg.norm(axis)
    seat = np.asarray(memory["pts"][0][:3])
    straight = read(MODELS / "iv_drip_chamber.p3d")
    fitted = read(MODELS / "iv_drip_chamber_bag.p3d")
    assert fitted[-1] == straight[-1]  # all memory sockets and drop travel
    for old, new in zip(straight[:2], fitted[:2]):
        original = np.asarray(old["pts"])[:, :3]
        actual = np.asarray(new["pts"])[:, :3]
        assert new["faces"] == old["faces"]
        assert new["tags"] == old["tags"]
        piercing = original[:,1] <= -.001
        np.testing.assert_array_equal(actual[~piercing], original[~piercing])
        for height in np.unique(original[piercing,1]):
            # The straight bottle pin supplies the vertex IDs of each ring.
            # Check both concentricity and plane normal of the rebuilt bag pin.
            ring = original[:,1] == height
            np.testing.assert_allclose(original[ring].mean(0), [0,height,0], atol=1e-8)
            np.testing.assert_allclose(actual[ring].mean(0), height*axis, atol=1e-7)
            np.testing.assert_allclose(actual[ring] @ axis, height, atol=1e-7)
        tip = seat + actual[original[:,1].argmin()]
        assert (mouth-tip) @ axis == pytest.approx(.0192, abs=1e-7)

@pytest.mark.parametrize("model_name", ["qtts_clip_warmed", "qtts_clip_pair_warmed"])
def test_controller_indicators_wrap_from_crown_to_face(model_name):
    for lod in read(MODELS / (model_name + ".p3d"))[:2]:
        points = np.asarray(lod["pts"])[:, :3] * 1000
        components = lamp_components(lod, b"qtts_indicator.rvmat")
        assert len(components) == 2
        left, right = sorted((points[sorted(c)] for c in components), key=lambda c: c[:, 0].mean())
        assert left[:, 0].max() < right[:, 0].min()
        assert left[:, 1:] == pytest.approx(right[:, 1:])
        for window in (left, right):
            assert np.ptp(window[:, 2]) > 10  # round the cable end, underside to printed face
            assert np.ptp(window[:, 1]) > 5   # visible from the front and from below


@pytest.mark.parametrize("volume", [250,500,1000])
def test_visible_port_and_staged_coil_clearance(volume):
    bag = MODELS / f"IVBag_{volume}ml.p3d"
    mesh = triangles(bag)
    levels = read(bag)
    socket = np.array(levels[-1]["pts"][0][:3])
    assert b"iv_port" in dict(levels[-1]["tags"])
    rim = mesh.reshape((-1,3))
    rim = np.unique(rim[(rim[:,0] > 0) & (rim[:,1] > rim[:,1].max()-.002)],axis=0)
    assert len(rim) == 7
    assert rim.mean(axis=0) - socket == pytest.approx([.000105,.001195,0],abs=.00001)
    for prefix in ("iv_staged_tube_", "qtts_coil_", "qtts_coil_single_"):
        for level in read(MODELS / f"{prefix}{volume}.p3d")[:2]:
            pts = np.array(level["pts"])[:,:3]
            # Full tube circumference in the area occupied by the filled bag.
            # Probe vertices inside the bag's silhouette against both faces.
            for pt in pts[::4]:
                hits = intersections(mesh,(0,1),pt[:2],2)
                if len(hits) > 1:
                    assert pt[2] >= max(hits)-.0001


def test_cable_is_one_connected_surface_between_plug_and_controller():
    from build_qtts_set import CABLE
    for lod in read(MODELS / "qtts_power_cable.p3d")[:2]:
        edges = {}
        fitted = set()
        for count, corners, _, texture, _ in lod["faces"]:
            ids = [c[0] for c in corners[:count]]
            if texture != CABLE.encode():
                # the plug, its dust cap and lanyard: rigid with the battery end
                fitted.update(ids)
                continue
            for a,b in zip(ids,ids[1:]+ids[:1]):
                edges.setdefault(a,set()).add(b)
                edges.setdefault(b,set()).add(a)
        seen = {0}
        queue = [0]
        while queue:
            new = edges[queue.pop()] - seen
            queue.extend(new)
            seen.update(new)
        assert seen == set(edges) and fitted and not (seen & fitted)
        assert len(seen) + len(fitted) == len(lod["pts"])
        tags = dict(lod["tags"])
        assert {b"socket",b"battery"} <= tags.keys()
        weights = np.frombuffer(tags[b"battery"], dtype=np.uint8, count=len(lod["pts"]))
        assert (weights[sorted(fitted)] == 1).all()

def test_luer_tip_is_hollow_and_extends_past_the_locking_collar():
    model = MODELS / "iv_luer_lock.p3d"
    levels = read(model)
    assert {b"catheter_tip", b"tube_in"} <= dict(levels[-1]["tags"]).keys()
    for lod in levels[:2]:
        points = np.asarray(lod["pts"])[:, :3]
        tip = points[np.isclose(points[:, 1], .018)]
        radii = np.linalg.norm(tip[:, (0, 2)], axis=1)
        assert radii.min() == pytest.approx(.00105)
        assert radii.max() == pytest.approx(.00187)
        collar = points[np.isclose(points[:, 1], .0154)]
        assert np.linalg.norm(collar[:, (0, 2)], axis=1).min() == pytest.approx(.00352)
    mesh = triangles(model)
    assert len(intersections(mesh, (0, 2), (.0002, .0001), 1)) == 0
