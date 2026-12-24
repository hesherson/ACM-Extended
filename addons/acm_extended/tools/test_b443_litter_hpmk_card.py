"""B443 (2026-12-13), mavis: "the tempus also clips through the HPMK. the patient on the litter also glitches out
rhythmically every 4-5 seconds. they just stutter and jut forward for 1 frame. also this TCCC card on the front needs to
be a REAL TCCC card ... i also want the only option on the litter + litter carrier ace option to just be the dragging
option. the release litter option can be in the middle of the litter not on the handles list" and "the Collect Medical
Litter collects oxygen tanks that the patient is using".

What is checked here is what the files say; how it looks and moves was judged in game (the B443 probe, stills)."""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / "addons/acm_extended"
SKED = ROOT / "addons/acme_sked_ace"
HPMK = ROOT / "addons/acme_hpmk"
sys.path.insert(0, str(ROOT / "tools"))


def read(path):
    return Path(path).read_text(encoding="utf-8")


def code(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def flat(text):
    return " ".join(code(text).split())


# ---- 1: a monitor (and the suction off its shelf) stands on the wrapped HPMK, not in it -----------------------------

def _blanket_tops():
    """The highest point of the four laid shells (their previews, litter axes) within 10 cm of the middle, every 5 cm
    from 1.05 m toward the feet: what fn_litterEquipmentSlot.sqf keeps as a list."""
    tops = np.zeros(26)
    for name in ("hpmk_worn", "hpmk_worn_sked", "hpmk_worn_open", "hpmk_worn_open_sked"):
        pts = np.array([[float(t) for t in line.split()[1:4]]
                        for line in read(ROOT / "tools/assets" / (name + "_preview.obj")).splitlines() if line.startswith("v ")])
        for i in range(26):
            y = -1.05 + 0.05 * i
            m = (np.abs(pts[:, 0]) < 0.1) & (pts[:, 1] >= y - 0.025) & (pts[:, 1] < y + 0.025)
            if m.any():
                tops[i] = max(tops[i], pts[m, 2].max())
    return tops


def test_monitors_stand_on_the_blanket_of_a_wrapped_casualty():
    slot = flat(read(EXT / "functions/fn_litterEquipmentSlot.sqf"))
    rule = slot[slot.index('if ((_kind in ["pro","ls"] || {_kind == "accu" && {!_shelf}})'):slot.rindex("switch (_kind) do")]
    # only over a casualty wrapped in it (closed or opened), the litter's own casualty
    assert '(_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]' in rule
    assert '_litter getVariable ["acme_sked_patient", objNull]' in rule
    # the list is the shells' own tops (to the millimetre), and the floor goes up to a centimetre over the highest
    # under the monitor's whole length
    listed = np.array([float(v) for v in re.search(r"private _top = \[([^\]]*)\];", rule).group(1).split(",")])
    assert len(listed) == 26
    assert np.abs(listed - _blanket_tops()).max() < 0.0015
    assert "_floor = _floor max (_bed + _high + .01 - (_lo#2));" in rule
    # the monitors and the suction take that floor; the oxygen and the ventilator keep theirs
    tail = slot[slot.rindex("switch (_kind) do"):]
    assert 'case "ls": {[-(_mid#1),-.635+_footShift+(_mid#0),_floor]};' in tail
    assert 'case "pro": {[-(_mid#1),-.375+_footShift+(_mid#0),_floor]};' in tail
    assert 'case "accu": {[0,-.49+_footShift,_floor+([0,.238] select _shelf)]};' in tail


def test_a_monitor_on_the_litter_moves_up_when_he_is_wrapped_and_down_when_unwrapped():
    tick = flat(read(ROOT / "addons/acme_equipment/functions/fn_equipmentTick.sqf"))
    assert 'private _wrap = !isNull _litter && {(_patient getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"]};' in tick
    assert '|| {!isNull _litter && {_wrap isNotEqualTo (_o getVariable ["ACME_eq_litterWrap",false])}}' in tick
    # (the server's own note of it: nothing sent over the network)
    assert '_o setVariable ["ACME_eq_litterWrap",_wrap];' in tick


def test_a_device_whose_litter_is_gone_never_uses_the_null_litter():
    # wrapped, strapped, then unstrapped or loaded: both litters are null, and the monitor went to the map's corner
    tick = flat(read(ROOT / "addons/acme_equipment/functions/fn_equipmentTick.sqf"))
    assert 'private _stranded = isNull _litter && {_o getVariable ["ACME_eq_onLitter",false]};' in tick
    assert 'if (isNull _old) then {getPosWorld _o} else {_old modelToWorldWorld' in tick
    assert 'vectorDir ([_old,_o] select (isNull _old))' in tick


# ---- 2: the stutter -------------------------------------------------------------------------------------------------

def test_a_wrapped_casualty_has_one_pose_on_every_litter():
    pose = flat(read(SKED / "functions/fn_patientPose.sqf"))
    wrapped = ('if (((_patient getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"]) && {isClass (_states >> "ACME_Litter_Side")}) '
               'exitWith {"ACME_Litter_Side"};')
    # before the litter or the setting is asked
    assert wrapped in pose
    assert pose.index(wrapped) < pose.index('private _pose = missionNamespace getVariable ["acme_sked_patientAnim"')
    # and it is the one ACME_fnc_hpmkPose holds him in
    held = flat(read(EXT / "functions/fn_hpmkPose.sqf"))
    assert 'private _pose = "acme_litter_side";' in held


def test_the_pose_guard_backs_off_while_something_keeps_taking_him_out_of_his_pose():
    guard = flat(read(SKED / "functions/fn_poseGuard.sqf"))
    assert ('if ((toLowerANSI animationState _patient) isEqualTo (toLowerANSI _anim)) exitWith { '
            '_patient setVariable ["acme_sked_poseMiss", 0]; _patient setVariable ["acme_sked_poseTries", 0]; };') in guard
    assert "(4 * 2 ^ (_tries min 2))" in guard
    assert '_patient setVariable ["acme_sked_poseTries", _tries + 1];' in guard


def test_putting_him_back_where_he_lies_neither_moves_him_nor_sends_a_place():
    align = flat(read(SKED / "functions/fn_align.sqf"))
    keep = align.index('(_litter getVariable ["acme_sked_attach", []]) params [["_was", []]')
    send = align.index('_litter setVariable ["acme_sked_attach", [_off, _dir, [0, 0, 1]], true];')
    assert keep < send
    assert "(_was distance _off) < 0.01" in align and "(_wasDir vectorDotProduct _dir) > 0.9997" in align
    again = flat(read(SKED / "functions/fn_reattach.sqf"))
    rule = again[again.index("if ((_root isEqualTo _litter ||"):]
    rule = rule[:rule.index("exitWith")]
    # on the litter, or on what the litter is on (the wheeled carrier), but never in a vehicle or on a hoist
    assert '!(_root isEqualTo (_litter getVariable ["acme_sked_inVehicle",objNull]))' in rule
    assert "{isNull _hoistRoot}" in rule and "{(attachedTo _patient) isEqualTo _root}" in rule
    assert "distance _off) < 0.02}" in rule
    assert "((_litter vectorWorldToModel (vectorDirVisual _patient)) vectorDotProduct _dir) > 0.998" in rule


# ---- 3: the docked Talon's handles offer the wheeling; lifting it off is in its middle ------------------------------

def test_lift_off_is_in_the_middle_and_the_handles_keep_the_wheeling():
    talon = read(SKED / "Talon.hpp")
    for cls in ("ACME_Talon_Open", "ACME_Talon_Occupied"):
        start = talon.index("class %s:" % cls)
        body = talon[start:talon.index("\n    class ", start + 10)]
        handles = body[body.index("class acme_talon_carrier: acme_talon_head {"):body.index("class ACE_MainActions: ACE_MainActions {")]
        middle = body[body.index("class ACE_MainActions: ACE_MainActions {"):]
        assert "class acme_talon_cartPull {" in handles and "class acme_talon_cartPark: acme_talon_cartPull {" in handles
        assert "cartLift" not in code(handles)
        assert "class acme_talon_cartLift {" in middle
        assert "[_player,'cartLift',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan" in middle
    # (the 3 m reach: by the same rule as before)
    can = code(read(SKED / "functions/fn_carrierCan.sqf"))
    assert "_action == \"cartLift\" && {!isNull _litter} && {([_actor, _litter] call acme_sked_fnc_reach) <= 3}" in can


# ---- 4: collecting medical litter leaves what a casualty is using ---------------------------------------------------

def test_collecting_litter_skips_what_is_in_use():
    srv = flat(read(EXT / "functions/fn_medicalLitterServer.sqf"))
    use = srv[srv.index("private _inUse = {"):srv.index("private _usable =")]
    assert "!isNull attachedTo _object" in use
    assert '!isNull (_object getVariable ["ACME_eq_patient", objNull])' in use
    assert '"acme_o2_dcyl.p3d", "acme_o2_m9.p3d"' in use
    # both when it is offered and when it is taken
    assert srv.count("{!([_object] call _inUse)}") == 2
    # (and the blood cooler and Y tubing are not this task's)
    assert "bloodcooler" not in srv.lower() and "ylead" not in srv.lower()


# ---- 5: the TCCC card on the worn shell -----------------------------------------------------------------------------

@pytest.fixture(scope="module")
def card_levels():
    import fit_hpmk_worn as F
    out = {}
    for name in ("hpmk_worn", "hpmk_worn_sked", "hpmk_worn_open", "hpmk_worn_open_sked"):
        out[name] = F.read(HPMK / (name + ".p3d"))
    return out


def test_the_drawn_label_is_gone_and_the_real_card_is_there(card_levels):
    tex, mat = rb"acme_hpmk\data\hpmk_tccc_co.paa", rb"acme_hpmk\data\hpmk_tccc.rvmat"
    for name, levels in card_levels.items():
        for lv in levels[:2]:
            drawn = [f for f in lv["faces"] if b"hpmk_co" in f[2]
                     and np.mean([v[2] for v in f[0]]) >= 0.75 and np.mean([v[3] for v in f[0]]) >= 0.5]
            assert drawn == [], name
            card = [f for f in lv["faces"] if f[2] == tex]
            if "open" in name:
                # (opened, the card's flap is turned back: under the fold, out of sight)
                assert card == []
            else:
                # front and back 8 x 12 each, and its edge
                assert len(card) == 2 * 8 * 12 + 2 * (8 + 12), (name, len(card))
                assert all(f[3] == mat for f in card)
    assert (HPMK / "data/hpmk_tccc_co.paa").is_file() and (HPMK / "data/hpmk_tccc.rvmat").is_file()


def test_the_card_is_the_real_size_and_rides_one_bone(card_levels):
    import fit_hpmk_worn as F
    lv = card_levels["hpmk_worn"][0]
    ids = sorted({v[0] for f in lv["faces"] if f[2] == rb"acme_hpmk\data\hpmk_tccc_co.paa" for v in f[0]})
    pts = lv["pts"][ids]
    # DD Form 1380: 115 x 163 mm (in the file's axes it lies on his chest, whichever way: its two long sides)
    span = np.sort(np.ptp(pts, axis=0))
    assert 0.16 < span[-1] < 0.20 and 0.10 < span[-2] < 0.13
    # all of it in one bone, wholly (a card does not stretch)
    bones = [t for t, d in lv["tags"] if not t.startswith("#")]
    whole = [b for b in bones if (F.selection(lv, b)[ids] == 1).all()]
    assert len(whole) == 1
    assert all((F.selection(lv, b)[ids] == 0).all() for b in bones if b not in whole)
