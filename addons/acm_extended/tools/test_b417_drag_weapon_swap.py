"""B417: a rescuer who drags one-handed may change weapons, and the hold never keeps the rifle in his hand.

The user, 2026-12-04: "fix the weapon swap when dragging one handed with the litter and sked because the animation
makes it so the rifle stays in our hands while we pull out the pistol".

The rifle hold (ACME_DragRifleGrip) is a gesture whose mask has the bone "Weapon": it places the rifle. The game
changes weapons in the body's states (rifle -> AmovPercMstpSrasWrflDnon_AmovPercMstpSrasWpstDnon -> ..._end ->
pistol), under any gesture, so the rifle hold has to be let go for as long as the body is not in a plain rifle
state. These are static checks of that rule and of where it is used; what the game shows is not certified here.
The state names are the game's own (CfgMovesMaleSdr, read from anims_f.pbo on 2026-12-04).
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
ADDON = ROOT / "addons/acme_sked_ace"
F = ADDON / "functions"
# Every file of the one-handed drag and carry that runs for the rescuer.
RESCUER = ("fn_dragLocal.sqf", "fn_dragStart.sqf", "fn_dragPace.sqf", "fn_dragStop.sqf", "fn_carryBand.sqf",
           "fn_carryBandEnd.sqf", "fn_carryRearLocal.sqf", "fn_carryRearStop.sqf", "fn_paceApply.sqf",
           "fn_updateDragGrip.sqf", "fn_dragGripPose.sqf", "fn_dragSrvBegin.sqf", "fn_dragSrvEnd.sqf")


def read(path):
    return (ROOT / path).read_text()


def code(source):
    """The source without its comments."""
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))


def rule(source):
    """The weapon rule as it is written in a source: (the token a state must have, the tokens it must not have)."""
    source = code(source)
    needed = re.search(r'\(_state find "(w\w+)"\) >= 0', source)[1]
    barred = re.search(r'\[((?:"w\w+",? ?)+)\] findIf \{\(_state find _x\) >= 0\}\) < 0', source)[1]
    return needed, re.findall(r'"(w\w+)"', barred)


def hold(source, weapon, state, primary="arifle_MX_F"):
    needed, barred = rule(source)
    state = state.lower()
    rifle = weapon != "" and weapon == primary and needed in state and not any(token in state for token in barred)
    return ("ACME_CollarGrip", "ACME_DragRifleGrip")[rifle]


def mask(name):
    return re.findall(r'"([^"]+)"', re.search(name + r"\[\] = \{([^}]+)", read(ADDON / "config.cpp"))[1])


def gesture(name):
    return re.search(r"class " + name + r"\b[^{]*\{(.*?)\n        \};", read(ADDON / "config.cpp"), re.S)[1]


RIFLE, PISTOL = "arifle_MX_F", "hgun_P07_F"


@pytest.mark.parametrize("weapon,state,expected", [
    # the rifle in hand, the body in a state of the rifle alone: the rifle hold
    (RIFLE, "AmovPercMwlkSrasWrflDf", "ACME_DragRifleGrip"),
    (RIFLE, "AmovPercMwlkSlowWrflDf", "ACME_DragRifleGrip"),
    (RIFLE, "AmovPercMtacSrasWrflDf", "ACME_DragRifleGrip"),
    (RIFLE, "AmovPercMrunSlowWrflDf", "ACME_DragRifleGrip"),
    (RIFLE, "AmovPercMstpSrasWrflDnon", "ACME_DragRifleGrip"),
    (RIFLE, "AidlPercMstpSrasWrflDnon_G0S", "ACME_DragRifleGrip"),
    (RIFLE, "AmovPknlMwlkSrasWrflDf", "ACME_DragRifleGrip"),
    (RIFLE, "AmovPercMstpSrasWrflDnon_AmovPknlMstpSrasWrflDnon", "ACME_DragRifleGrip"),
    (RIFLE, "AmovPercMstpSlowWrflDnon_AmovPercMstpSrasWrflDnon", "ACME_DragRifleGrip"),
    # rifle -> pistol, whether the weapon in hand changes with the key or with the end of the draw
    (RIFLE, "AmovPercMstpSrasWrflDnon_AmovPercMstpSrasWpstDnon", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMstpSrasWrflDnon_AmovPercMstpSrasWpstDnon", "ACME_CollarGrip"),
    (RIFLE, "AmovPercMstpSrasWrflDnon_AmovPercMstpSrasWpstDnon_end", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMstpSrasWrflDnon_AmovPercMstpSrasWpstDnon_end", "ACME_CollarGrip"),
    (RIFLE, "AmovPknlMstpSrasWrflDnon_AmovPknlMstpSrasWpstDnon", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMwlkSrasWrflDf", "ACME_CollarGrip"),
    # the pistol in hand
    (PISTOL, "AmovPercMstpSrasWpstDnon", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMwlkSrasWpstDf", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMwlkSlowWpstDf", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMtacSrasWpstDf", "ACME_CollarGrip"),
    # pistol -> rifle: not before the rifle is back in his hands
    (RIFLE, "AmovPercMwlkSrasWpstDf", "ACME_CollarGrip"),
    (RIFLE, "AmovPercMstpSrasWpstDnon_AmovPercMstpSrasWrflDnon", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMstpSrasWpstDnon_AmovPercMstpSrasWrflDnon", "ACME_CollarGrip"),
    (RIFLE, "AmovPercMstpSrasWpstDnon_AmovPercMstpSrasWrflDnon_end", "ACME_CollarGrip"),
    # no weapon in hand, and the ways to and from it
    ("", "AmovPercMstpSnonWnonDnon", "ACME_CollarGrip"),
    ("", "AmovPercMwlkSnonWnonDf", "ACME_CollarGrip"),
    ("", "AmovPercMstpSrasWrflDnon_AmovPercMstpSnonWnonDnon", "ACME_CollarGrip"),
    (RIFLE, "AmovPercMstpSrasWrflDnon_AmovPercMstpSnonWnonDnon", "ACME_CollarGrip"),
    (RIFLE, "AmovPercMstpSnonWnonDnon_AmovPercMstpSrasWrflDnon", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMstpSrasWpstDnon_AmovPercMstpSnonWnonDnon", "ACME_CollarGrip"),
    (PISTOL, "AmovPercMstpSnonWnonDnon_AmovPercMstpSrasWpstDnon", "ACME_CollarGrip"),
    # (a holster that the body has not followed: the weapon in hand decides, B395's locked test player)
    ("", "AmovPercMwlkSrasWrflDf", "ACME_CollarGrip"),
    # launcher and binoculars
    ("launch_NLAW_F", "AmovPercMstpSrasWlnrDnon", "ACME_CollarGrip"),
    (RIFLE, "AmovPercMstpSrasWrflDnon_AmovPercMstpSrasWlnrDnon", "ACME_CollarGrip"),
    ("Binocular", "AmovPercMstpSoptWbinDnon", "ACME_CollarGrip"),
    (RIFLE, "AmovPercMstpSrasWrflDnon_AwopPercMstpSoptWbinDnon", "ACME_CollarGrip"),
    # a state of the mod's own, which names no weapon
    (RIFLE, "ACM_GenericContinuous", "ACME_CollarGrip"),
])
def test_rifle_hold_only_with_the_rifle_in_hand_and_the_body_in_a_plain_rifle_state(weapon, state, expected):
    assert hold(read(F / "fn_dragGripPose.sqf"), weapon, state) == expected


def test_rule_reads_the_weapon_in_hand_and_the_state_of_the_body():
    source = code(read(F / "fn_dragGripPose.sqf"))
    assert 'params ["_unit", ["_holds", ["ACME_CollarGrip", "ACME_DragRifleGrip"]]];' in source
    assert "private _weapon = currentWeapon _unit;" in source
    assert "private _state = toLowerANSI animationState _unit;" in source
    assert '_weapon != "" && {_weapon == primaryWeapon _unit}' in source
    assert rule(source) == ("wrfl", ["wpst", "wnon", "wlnr", "wbin"])
    assert source.rstrip().endswith("_holds select _rifle")
    assert "class dragGripPose {};" in read(ADDON / "config.cpp")


def test_only_the_rifle_hold_places_the_rifle():
    rifle, collar = mask("ACME_DragRifleHand"), mask("ACME_CollarHand")
    assert "Weapon" in rifle and "Weapon" not in collar
    assert all(bone.startswith("Left") for bone in collar)
    assert all(bone.startswith("Left") for bone in rifle if bone != "Weapon")
    assert 'mask = "ACME_DragRifleHand";' in gesture("ACME_DragRifleGrip")
    assert 'mask = "ACME_CollarHand";' in gesture("ACME_CollarGrip")
    # the hand that is opened on release moves the left arm only: the weapon goes back to the game's own state
    assert 'mask = "ACME_CollarHand";' in gesture("ACME_DragHandOpen")
    # neither hold keeps him from changing or using his weapon
    held = gesture("ACME_CollarGrip")
    for line in ("disableWeapons = 0;", "disableWeaponsLong = 0;", "disableWeaponsShort = 0;", "canPullTrigger = 1;"):
        assert line in held
    assert "disableWeapons" not in gesture("ACME_DragRifleGrip")


def test_hold_is_checked_every_frame_and_follows_the_rule():
    source = code(read(F / "fn_updateDragGrip.sqf"))
    assert "private _want = [_unit] call acme_sked_fnc_dragGripPose;" in source
    # nothing waits before the look: the rifle hold is let go in the frame the change begins
    assert "nextGripCheck" not in source
    assert source.index("acme_sked_fnc_dragGripPose") < source.index("diag_tickTime")
    assert "currentWeapon" not in source and "primaryWeapon" not in source
    assert "if (_current == toLowerANSI _want) exitWith {};" in source
    # the same hold is not sent again within a fifth of a second; another hold is sent at once
    assert "if (_want == _sent && {diag_tickTime < _until}) exitWith {};" in source
    assert '_unit setVariable ["acme_drag_gripSent", [_want, diag_tickTime + 0.2]];' in source
    assert source.rstrip().endswith('["acme_drag_poseOnly",[_unit,_want]] call CBA_fnc_globalEvent;')
    # a reload and a throw are the game's own gestures and are left to finish
    assert '["reload","switchweapon","throw"] findIf {_current find _x >= 0}' in source


def test_every_one_handed_drag_and_carry_asks_every_frame():
    drag = code(read(F / "fn_dragLocal.sqf"))
    # a casualty by the collar, a SKED by its strap, a litter (Talon) by its handles
    # (not while he faces what he holds, the pivot hold: it is in front of him; B424's pushed carrier is gone)
    assert ('if (_pickupTime >= 1 && {_body isKindOf "CAManBase" || {_strapped} || {_lift > 0}} '
            '&& {!((_unit getVariable ["acme_litterAhead", [false]]) select 0)}) then '
            "{[_unit] call acme_sked_fnc_updateDragGrip;};") in " ".join(drag.split())
    frame = drag[drag.index("private _pfh = [{"):]
    assert "acme_sked_fnc_updateDragGrip" in frame
    assert re.search(r"\}, 0, \[_unit, _target, _body,", frame)
    rear = code(read(F / "fn_carryRearLocal.sqf"))
    assert "[_unit] call acme_sked_fnc_updateDragGrip;" in rear
    assert "}, 0, [_unit, _litter]] call CBA_fnc_addPerFrameHandler;" in rear


def test_receivers_show_the_hold_and_choose_it_by_the_same_rule():
    init = read(ADDON / "XEH_postInit.sqf")
    receiver = init[init.index('["acme_drag_poseOnly", {'):init.index('["acme_drag_grip", {')]
    assert '(toLowerANSI gestureState _unit) find "acme_towpickup" == 0' in receiver
    assert "_unit playActionNow _pose;" in receiver
    assert "_unit switchGesture [_pose,0,0.1,false];" in receiver
    grip = init[init.index('["acme_drag_grip", {'):]
    grip = grip[:grip.index("}] call CBA_fnc_addEventHandler;")]
    assert "private _pose = [_unit] call acme_sked_fnc_dragGripPose;" in grip
    assert "currentWeapon" not in grip
    assert '_unit switchGesture ["ACME_DragHandOpen",0,0.05,false];' in grip
    # nowhere in the addon is the rifle hold chosen by the weapon in hand alone
    for path in list(F.glob("*.sqf")) + [ADDON / "XEH_postInit.sqf", ADDON / "XEH_preInit.sqf"]:
        source = code(path.read_text())
        if "ACME_DragRifleGrip" in source:
            assert path.name == "fn_dragGripPose.sqf", path.name


@pytest.mark.parametrize("name", RESCUER)
def test_drag_never_sets_a_state_or_a_weapon_on_the_rescuer(name):
    source = code(read(F / name))
    # (the one move in the drag is the lying pose of ACE's clone of a dead casualty)
    source = source.replace('["ace_common_switchMove", [_body, _lying]] call CBA_fnc_globalEvent;', "")
    # Cancelling a ground pickup can restore the stance the pickup requested.
    if name == "fn_dragStop.sqf":
        assert '_pickup param [4,false]' in source
        source = source.replace('_unit playActionNow "PlayerStand";', "")
    # (B443c: the foot end rides on the drag's carrier, locked to his handle, and steps as he is carried; he stands
    # again when he lets go. The walk is the only move, and only while he rides.)
    if name == "fn_carryRearLocal.sqf":
        assert source.count("playMoveNow") == 2 and "_rode" in source
        source = source.replace("playMoveNow", "")
    if name == "fn_carryRearStop.sqf":
        assert source.count('_unit playMoveNow "AmovPercMstpSnonWnonDnon";') == 1 and '"acme_carry_step"' in source
        source = source.replace('_unit playMoveNow "AmovPercMstpSnonWnonDnon";', "")
    for word in ("switchMove", "playMove", "playMoveNow", "playAction", "playActionNow", "switchAction",
                 "selectWeapon", "SwitchWeapon", "removeWeapon", "addWeapon", "doAnimation", "disableWeapons"):
        assert word not in source, (name, word)
    assert "AnimChanged" not in source and "AnimStateChanged" not in source and "AnimDone" not in source


def test_changing_weapons_does_not_end_the_drag():
    drag = code(read(F / "fn_dragLocal.sqf"))
    start = drag.index("if (isNull _unit || {!alive _unit}")
    ends = drag[start:drag.index("[_unit, true] call acme_sked_fnc_dragStop;", start)]
    for word in ("currentWeapon", "primaryWeapon", "handgunWeapon", "animationState", "gestureState", "weaponLowered"):
        assert word not in ends, word
    rear = code(read(F / "fn_carryRearLocal.sqf"))
    ends = rear[rear.index("if (isNull _unit"):rear.index("[_unit, true] call acme_sked_fnc_carryRearStop;")]
    for word in ("currentWeapon", "primaryWeapon", "handgunWeapon", "animationState", "gestureState"):
        assert word not in ends, word


@pytest.mark.parametrize("name", ["fn_dragStop.sqf", "fn_carryRearStop.sqf", "fn_dragSrvEnd.sqf"])
def test_release_opens_the_hand_from_either_hold(name):
    source = code(read(F / name))
    if name == "fn_carryRearStop.sqf":
        assert 'toLowerANSI gestureState _unit in ["acme_collargrip","acme_dragriflegrip"]' in source
    else:
        # Told to every machine whatever this one shows (another one can still show the hold, and a dedicated server
        # shows none): on its own, behind no condition but, on the rescuer's machine, that he was dragging.
        assert "gestureState" not in source
        before = source[:re.search(r'(?m)^ *\["acme_drag_grip", \[_unit,false\]\] call CBA_fnc_globalEvent;', source).start()]
        depth = before.count("{") - before.count("}")
        assert depth == {"fn_dragStop.sqf": 1, "fn_dragSrvEnd.sqf": 0}[name]
        if depth:
            assert before.count("{") > 1 and "if (_state isNotEqualTo []) then {" in before
        # Each machine opens the hand from the hold it shows itself: either hold, or the pickup.
        init = code(read(ADDON / "XEH_postInit.sqf"))
        release = init[init.index('["acme_drag_grip", {'):]
        release = release[release.index("} else {"):release.index("}] call CBA_fnc_addEventHandler;")]
        flat = " ".join(release.split())
        assert ('if (toLowerANSI gestureState _unit in ["acme_collargrip","acme_dragriflegrip"]) then '
                '{ _unit switchGesture ["ACME_DragHandOpen",0,0.05,false]; };') in flat
        assert ('if ((toLowerANSI gestureState _unit) find "acme_towpickup" == 0) exitWith '
                '{ _unit switchGesture ["ACME_DragGripRelease",0,.12,false]; };') in flat
    assert re.search(r'\["acme_drag_grip", ?\[_unit,false\]\] call CBA_fnc_globalEvent;', source)


def test_oxygen_cylinder_carry_uses_the_same_rule():
    tick = read("addons/acm_extended/functions/fn_nrbVisualTick.sqf")
    carry = tick[tick.index("} forEach (missionNamespace getVariable [\"ACME_nrbCarriers\",[]]);"):]
    assert rule(carry) == rule(read(F / "fn_dragGripPose.sqf"))
    assert "private _state = toLowerANSI animationState _x;" in carry
    assert 'private _pose = ["ACME_O2Carry","ACME_O2CarryRifle"] select _rifle;' in carry
    assert 'mask = "ACME_DragRifleHand";' in gesture("ACME_O2CarryRifle")
