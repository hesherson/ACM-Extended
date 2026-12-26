"""B409 (2026-11-28): "replace the ventilator's model and both the normal models for the tanks ... i want you to make an
NRB model and ensure it does not clip with the airway models we have so far". The models, what names them and where
they are put; how they look was judged in game."""
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_nrb_mask as N                                      # noqa: E402
import build_o2_tanks as G                                      # noqa: E402
import build_ventway_o2 as V                                    # noqa: E402

MODELS = ROOT / "addons/acm_extended/models"
VENT = ROOT / "addons/acme_ventway"
FUN = ROOT / "addons/acm_extended/functions"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def points_of(lod, name):
    data = dict(lod["tags"])[name.encode()]
    return [lod["pts"][i][:3] for i, v in enumerate(data[:len(lod["pts"])]) if v]


# ---- the NRB ---------------------------------------------------------------------------------------------------------
def test_the_nrb_models_are_there_with_their_points():
    mask = V.read(MODELS / "acme_nrb_mask.p3d")
    assert [round(lv["res"]) for lv in mask[:2]] == [1, 3] and len(mask) == 3
    hi, inlet, bag_at, axis = N.build_mask(1.0)
    for name, want in (("o2_inlet", inlet), ("bag", bag_at), ("bag_axis", bag_at + axis * 0.05)):
        (p,) = points_of(mask[2], name)
        assert np.allclose(p, want, atol=1e-5), name
    # the oxygen nipple is on his right (+x), the bag hangs in front of and below his chin
    assert inlet[0] > 0.02 and bag_at[1] < -0.055 and bag_at[2] > 0.06
    for name in ("acme_nrb_bag.p3d", "acme_nrb_bag_limp.p3d"):
        bag = V.read(MODELS / name)
        pts = np.array([p[:3] for p in bag[0]["pts"]])
        # from its neck at the origin along +z, flat: 27 cm long, 15 cm wide and a welded border
        assert abs(pts[:, 2].min()) < 1e-6 and abs(pts[:, 2].max() - N.BAG_LEN - N.BAG_SEAM) < 0.001
        neck = pts[pts[:, 2] <= N.BAG_SHOULDER[0]]
        assert np.linalg.norm(neck[:, :2], axis=1).max() < 0.0098
        assert N.BAG_AT - N.H_COLLAR[1] > N.BAG_NECK_R
        assert abs(pts[:, 0].max() - N.BAG_HALF_W - N.BAG_SEAM) < 0.001
        assert (points_of(bag[2], "neck")[0], points_of(bag[2], "end")[0][2]) == ((0.0, 0.0, 0.0), np.float32(N.BAG_LEN))
    full = np.array([p[:3] for p in V.read(MODELS / "acme_nrb_bag.p3d")[0]["pts"]])
    limp = np.array([p[:3] for p in V.read(MODELS / "acme_nrb_bag_limp.p3d")[0]["pts"]])
    assert 0.030 < np.ptp(full[:, 1]) < 0.045 and np.ptp(limp[:, 1]) < 0.026      # (the neck stays round: 22 mm)


def test_the_shell_stands_clear_of_the_airways_under_it():
    # In the mask's axes (x his right, y to the top of his head, z out of his face; the mask lies where the Pocket
    # BVM's does, 0.032 out and 0.072 down from his eye point): the NPA's flange at his right nostril reaches 25 mm
    # over the origin's plane, the OPA's on his lips 22 mm (ACME_fnc_casualtyVisualTick's places, the models' sizes)
    grid = [(ph, t) for ph in np.linspace(0, 2 * np.pi, 361) for t in np.linspace(0.05, 1.0, 96)]
    P = np.array([N.shell_point(ph, t) for ph, t in grid])

    def over(x, y):
        k = np.argmin((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2)
        return P[k][2] - N.WALL

    for name, x, y, top in (("npa", 0.007, 0.0093, 0.025), ("opa", 0.0, -0.016, 0.022)):
        for dx in (-0.012, 0.0, 0.012):
            for dy in (-0.012, 0.0, 0.012):
                assert over(x + dx, y + dy) > top + 0.005, (name, dx, dy)
    # nothing of the mask is under the face's plane but its strap and the rolled rim at the cheeks
    assert N.RIM_UP > N.RIM_R
    tick = read("addons/acm_extended/functions/fn_casualtyVisualTick.sqf")
    assert 'case "npa": {["pilot", [0.017, 0.0507, -0.0627], [0, 1, 0], [0, 0, 1]]};' in tick
    assert 'case "opa": {["pilot", [0.010, 0.049, -0.088], [0, 1, 0], [0, 0, 1]]};' in tick


def test_the_nrb_is_drawn_on_who_wears_it():
    cfg = read("addons/acm_extended/CfgVehicles_pbvm.hpp")
    for cls, model in (("ACME_NRB_Mask_Visual", "acme_nrb_mask"), ("ACME_NRB_Bag_Visual", "acme_nrb_bag"), ("ACME_NRB_BagLimp_Visual", "acme_nrb_bag_limp")):
        assert "class %s: ACME_PBVM_Visual_Base {\n    model = \"\\acm_extended\\models\\%s.p3d\";\n};" % (cls, model) in cfg
        assert "class %s: Default {};" % model in read("addons/acm_extended/models/model.cfg")
    assert "class nrbVisualTick {};" in read("addons/acm_extended/config.cpp")
    assert "call ACME_fnc_casualtyVisualTick; call ACME_fnc_nrbVisualTick;}, 0.5, []] call CBA_fnc_addPerFrameHandler;" in read(
        "addons/acm_extended/functions/fn_registerCasualtyVisualRuntime.sqf")
    assert "ACME_fnc_nrbVisualTick" not in read("addons/acm_extended/functions/fn_postInit.sqf")
    tick = read("addons/acm_extended/functions/fn_nrbVisualTick.sqf")
    # from his public state, on this machine only
    assert 'if !(_unit getVariable ["ACME_nrb_on", false]) then {continue;};' in tick
    assert "createVehicleLocal" in tick and "createVehicle [" not in tick and "CBA_fnc_globalEvent" not in tick
    # not in a vehicle, not under the Pocket BVM's mask
    assert "if (!isNull objectParent _unit) then {continue;};" in tick
    assert '[_provider,_unit] call ACM_breathing_fnc_bvmSessionValid' in tick
    # where the Pocket BVM's mask lies
    assert '_mask attachTo [_unit, missionNamespace getVariable ["ACME_nrbMaskAt", [0.010, 0.032, -0.072]], "pilot", true];' in tick
    assert '[0.010, 0.032, -0.072]' in read("addons/acm_extended/functions/fn_bvmVisualTick.sqf")
    # the bag: full with oxygen, flat without; it falls until something is under it, and a vest counts
    assert '(["ACME_NRB_BagLimp_Visual", "ACME_NRB_Bag_Visual"] select _oxygen) createVehicleLocal [0, 0, 0];' in tick
    moving = read("addons/acm_extended/functions/fn_nrbMovingTube.sqf")
    assert 'lineIntersectsSurfaces [_a, _b, objNull, objNull, true, 4, "FIRE", "GEOM"]' in moving
    assert '+ ([0, 0.04] select ((vest _unit) != ""))' in moving
    assert 'select (([_source] call ACME_fnc_oxygenTankCarried) == "M9")' in tick
    hose = read("addons/acm_extended/functions/fn_bvmTubeDraw.sqf")
    assert '[_cylinder,"o2_barb"' in hose and '[_inlet,"o2_inlet"' in hose
    assert "call ACME_fnc_bvmTubeDraw" in tick


# ---- the ventilator's tank -------------------------------------------------------------------------------------------
def test_the_ventilator_lies_beside_the_tanks_own_model():
    for name, tank in (("ventway_o2", "d"), ("ventway_o2_circuit", "d"), ("ventway_o2_m9", "m9"), ("ventway_o2_m9_circuit", "m9")):
        lods = V.read(VENT / (name + ".p3d"))
        base = V.read(VENT / (name.replace("_m9", "").replace("o2", "mixer") + ".p3d"))
        assert [lv["res"] for lv in lods] == [lv["res"] for lv in base] and len(lods) == 10
        first = lods[0]
        names = {(f[3].decode(), f[4].decode()) for f in first["faces"]}
        assert ("acm_extended\\data\\o2\\o2_%s_co.paa" % tank, "acm_extended\\data\\o2\\o2_%s.rvmat" % tank) in names
        assert ("acm_extended\\data\\o2\\o2_hw_co.paa", "acm_extended\\data\\o2\\o2_hw.rvmat") in names
        # the cylinder of its own that was part of the model is gone
        assert not any("ventway_cyl" in t for t, _ in names)
        # the tank's skin: its real size, along x, lying on what the ventilator stands on, clear of the ventilator
        skin = np.array([first["pts"][v[0]][:3] for f in first["faces"] if b"o2_%s_co" % tank.encode() in f[3] for v in f[1][:f[0]]])
        length = G.TANKS[tank]["length"]
        assert abs(np.ptp(skin[:, 0]) - length) < 0.001 and abs(skin[:, 0].min() - V.VALVE_X) < 0.001
        assert abs(skin[:, 1].min() - V.GROUND) < 0.0006 and abs(np.ptp(skin[:, 2]) - 2 * G.CYL_R) < 0.0006
        assert skin[:, 2].min() > 0.27
        # every level's tags still fit its points and faces
        for lv in lods:
            for tag, data in lv["tags"]:
                if tag == b"#UVSet#":
                    assert len(data) == 4 + 8 * sum(f[0] for f in lv["faces"])
                elif tag == b"#Mass#":
                    assert len(data) == 4 * len(lv["pts"])
                elif not tag.startswith(b"#"):
                    assert len(data) == len(lv["pts"]) + len(lv["faces"]), (name, tag)
        geometry = lods[5]
        parts = sorted(t.decode() for t, _ in geometry["tags"] if t.startswith(b"component"))
        assert parts == ["component01", "component02", "component03", "component04"]
        mass = np.frombuffer(dict(geometry["tags"])[b"#Mass#"], "<f4")
        assert abs(mass[32:].sum() - sum(V.MASS[tank])) < 0.01
        (valve,) = points_of(lods[7], "o2_cylinder_valve")
        assert np.allclose(valve, (V.VALVE_X, V.GROUND + G.CYL_R, V.AXIS_Z), atol=1e-5)


def test_the_hose_keeps_clear_of_the_cylinder_and_ends_on_the_mixer():
    barb = V.place(G.build("d", 0.25, "x\\")[1], "d")
    line = np.array(V.hose_points(barb, 8))
    assert np.allclose(line[-1], V.MIXER_INLET + (0, 0, -0.004)) and abs(line[0][0] - (barb[0] - 0.012)) < 1e-6
    assert line[:, 1].min() >= V.GROUND + V.HOSE_R - 1e-6                         # on the ground, not in it
    for tank in ("d", "m9"):
        c = V.centre(tank)
        half = G.TANKS[tank]["length"] / 2
        beside = line[(line[:, 0] > c[0] - half + G.DOME_H) & (line[:, 0] < c[0] + half)]
        gap = np.hypot(beside[:, 1] - (V.GROUND + G.CYL_R), beside[:, 2] - V.AXIS_Z) - G.CYL_R - V.HOSE_R
        assert gap.min() > 0.0015, (tank, gap.min())


def test_the_ventilator_shows_the_tank_its_oxygen_is_drawn_from():
    cfg = read("addons/acme_ventway/config.cpp")
    assert 'class ACME_VentwaySparrow_O2Circuit_M9: ACME_VentwaySparrow_O2Circuit {' in cfg
    assert 'model = "\\acme_ventway\\ventway_o2_m9_circuit.p3d";' in cfg and 'model = "\\acme_ventway\\ventway_o2_m9.p3d";' in cfg
    assert '"ACME_VentwaySparrow_O2_M9", "ACME_VentwaySparrow_O2Circuit_M9"};' in cfg
    model_cfg = read("addons/acme_ventway/model.cfg")
    assert "class ventway_o2_m9: acme_ventway_base {};" in model_cfg and "class ventway_o2_m9_circuit: acme_ventway_base {};" in model_cfg
    vent = read("addons/acme_equipment/functions/fn_equipmentVent.sqf")
    assert 'private _m9=_oxygen && {(_patient getVariable ["ACME_vent_o2Tank",""])=="M9"};' in vent
    assert '["ACME_VentwaySparrow_O2Circuit","ACME_VentwaySparrow_O2Circuit_M9"] select _m9] select _oxygen;' in vent
    assert '_o setVariable ["ACME_eq_tankM9",_m9,true];' in vent
    tick = read("addons/acme_equipment/functions/fn_equipmentTick.sqf")
    assert '((_patient getVariable ["ACME_vent_o2Tank",""])=="M9") isNotEqualTo (_o getVariable ["ACME_eq_tankM9",false])' in tick
    ack = read("addons/acm_extended/functions/fn_ventOxygenAck.sqf")
    sent = ack[ack.index("{[_patient,_x select 0,_x select 1] call ACME_fnc_setVarNet;} forEach ["):]
    assert '["ACME_vent_o2Tank",_tankName]' in sent[:sent.index("];")]


# ---- the empty tanks put down ----------------------------------------------------------------------------------------
def test_an_empty_tank_put_down_is_the_tank():
    weapons = read("addons/breathing/CfgWeapons.hpp")
    d = weapons[weapons.index("class ACME_OxygenTank_425_Empty"):weapons.index("class ACME_OxygenTank_255_Empty")]
    m9 = weapons[weapons.index("class ACME_OxygenTank_255_Empty"):]
    assert 'model = "\\acm_extended\\models\\acme_o2_dcyl_item.p3d";' in d and 'model = "\\acm_extended\\models\\acme_o2_m9_item.p3d";' in m9
    model_cfg = read("addons/acm_extended/models/model.cfg")
    for tank in ("d", "m9"):
        name = G.ITEM_FILES[tank]
        assert "class %s: Default {};" % name[:-4] in model_cfg
        lods = V.read(MODELS / name)
        pts = np.array([p[:3] for p in lods[0]["pts"]])
        # an item of this kind lies with its model's z up: the cylinder along x, on the plane z = 0
        length = G.TANKS[tank]["length"]
        assert abs(pts[:, 0].min() + length / 2) < 0.0006 and pts[:, 0].max() > length / 2 + 0.07
        assert -0.0006 < pts[:, 2].min() < 0.0006
        names = {f[3].decode() for f in lods[0]["faces"]}
        assert "acm_extended\\data\\o2\\o2_%s_co.paa" % tank in names
    # the full ones keep the tank's own model (CfgMagazines lays that right)
    mags = read("addons/breathing/CfgMagazines.hpp")
    assert 'model = "\\acm_extended\\models\\acme_o2_dcyl.p3d";' in mags and 'model = "\\acm_extended\\models\\acme_o2_m9.p3d";' in mags


# ---- the hand on the Pocket BVM's mask -------------------------------------------------------------------------------
def test_the_hand_that_holds_the_mask_from_beside_him_makes_a_c_round_the_connector():
    # "double check the C grip on the mask makes sense" (2026-11-28): from beside him the thumb and all four fingers
    # lay down the dome's walls; now thumb and index finger close round the 22 mm connector, the rest go down the wall
    poses = read("tools/build_bvm_poses.py")
    across = poses[poses.index("    if across:"):poses.index("        # From the head (the user's photos, 2026-11-24)")]
    assert "r = 0.0111 + G.PAD" in across and "c = face.port - cdir * 0.011" in across
    assert '"index": (G.Arc(c, cdir, -hs + 0.5 * nose, r, 0.7, -0.006, 0.006), 2.0)' in across
    assert "ta = G.Arc(c, cdir, hs + 0.5 * nose, r, 0.7, -0.006, 0.006)" in across
    assert "thumb = (ta.nearest(c + (hs + 0.5 * nose) * r), 2.0, ta)" in across
    for finger in ('"middle": (G.Point(P(-0.041 * s, -0.012)), 1.5)', '"ring": (G.Point(P(-0.038 * s, -0.032)), 1.5)',
                   '"pinky": (G.Point(P(-0.026 * s, -0.050)), 1.0)'):
        assert finger in across
    # from the head it stays the E-C clamp of the user's photos: thumb and index on the rim, three fingers to the jaw
    head = poses[poses.index("        # From the head (the user's photos, 2026-11-24)"):poses.index("def solve_conn_hand(")]
    assert 'targets["index"] = (G.Line(' in head and "jaw_targets(face, s)" in poses
