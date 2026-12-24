"""v1.4.1.2: pain on another player, a full medic's returned syringe, and windows beside a litter fixed in a cabin.

ACE adds pain only on the machine a casualty is local to; a player who was cut or drilled by another medic felt nothing
and an error was written. A syringe that came back to a medic without room was gone. The stethoscope and both chest
windows closed at once for a medic seated beside a casualty whose litter is fixed in the aircraft (he sits in no seat).
"""
import re
from pathlib import Path

import pytest

from test_menu_death_lifecycle import adapt, execute, read

ROOT = Path(__file__).resolve().parents[3]


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


# ---- pain ---------------------------------------------------------------------------------------------------------

def pain_case():
    dispatch = read("ownerDispatch")
    body = dispatch.split('case "procedurePain": {', 1)[1].split('\n    };', 1)[0]
    body = body.replace("alive _patient", "_lives").replace("finite _pain", "(_pain isEqualType 0)")
    return adapt(body)


@pytest.mark.parametrize("args,lives,pain,cries", [
    ("[0.7, true]", True, [0.7], 1),
    ("[0.9]", True, [0.9], 0),
    ("[3, true]", True, [1], 1),
    ("[0, true]", True, [], 0),
    ("[]", True, [], 0),
    ("[0.7, true]", False, [], 0),
])
def test_the_casualty_s_own_machine_adds_the_pain(args, lives, pain, cries):
    execute(f"""
        private _patient = missionNamespace; private _lives = {str(lives).lower()}; private _args = {args};
        private _pains = []; private _cries = 0;
        ace_medical_fnc_adjustPainLevel = {{_pains pushBack (_this select 1);}};
        ace_medical_feedback_fnc_playInjuredSound = {{_cries = _cries + 1;}};
        call {{ {pain_case()} }};
        [_pains isEqualTo {pain}, "pain " + str _pains] call _check;
        [_cries == {cries}, "cries " + str _cries] call _check;
    """)


def test_the_dispatch_runs_it_where_the_casualty_is_local():
    dispatch = read("ownerDispatch")
    assert dispatch.index("if (!local _patient) exitWith {") < dispatch.index('case "procedurePain"')


@pytest.mark.parametrize("path", [
    "addons/airway/functions/fnc_SurgicalAirway_mousePress.sqf",
    "addons/acm_extended/functions/fn_thoraMouseUp.sqf",
    "addons/circulation/functions/fnc_setIV.sqf",
    "addons/circulation/functions/fnc_setIVComplication.sqf",
])
def test_what_runs_on_the_medic_s_machine_sends_the_pain(path):
    source = text(path)
    assert '"procedurePain"' in source
    assert "adjustPainLevel" not in source
    assert "playInjuredSound" not in source


# ---- a returned syringe -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("room,worn,to_inventory,to_container", [
    (True, 2, 1, 0),      # room: the ordinary way
    (False, 2, 0, 1),     # full: into what he wears, with its millilitres
    (False, 0, 1, 0),     # nothing worn: ACE's way puts it on the ground beside him
])
def test_a_returned_syringe_is_never_lost(room, worn, to_inventory, to_container):
    source = read("medicationRefund")
    block = source[source.index("{\n    _x params [\"_class\",\"_ammo\"];"):source.index("} forEach _mags;") + len("} forEach _mags;")]
    block = block.replace("[uniformContainer _medic, vestContainer _medic, backpackContainer _medic]", "_wears")
    block = block.replace("!isNull _x", "true").replace("_medic canAdd [_class,1,true]", "_room")
    block = re.sub(r"\(_worn select \(count _worn - 1\)\) addMagazineAmmoCargo", "_packed pushBack", block)
    execute(f"""
        private _medic = missionNamespace; private _room = {str(room).lower()}; private _wears = {list(range(worn))};
        private _mags = [["ACME_Syringe_5_Ketamine", 120]]; private _packed = []; private _given = [];
        ace_common_fnc_addToInventory = {{_given pushBack [_this select 1, _this select 3];}};
        {block}
        [count _given == {to_inventory} && {{count _packed == {to_container}}}, str [_given, _packed]] call _check;
        [(_given + (_packed apply {{[_x select 0, _x select 2]}})) isEqualTo _mags, "not the same syringe " + str [_given, _packed]] call _check;
    """)


# ---- a casualty on a litter in the cabin --------------------------------------------------------------------------

@pytest.mark.parametrize("same_seat_vehicle,contact,closes", [
    (True, True, False), (False, True, False), (False, False, True),
])
def test_the_stethoscope_stays_beside_a_litter_in_the_cabin(same_seat_vehicle, contact, closes):
    source = read("beginStethoscopeAction")
    rule = source[source.index("private _vehicleCondition"):source.index("private _enteredVehicle")]
    rule = rule.replace("objectParent _medic isNotEqualTo objectParent _patient", str(not same_seat_vehicle).lower())
    execute(f"""
        private _medic = missionNamespace; private _patient = parsingNamespace;
        ACME_fnc_patientInteractionContact = {{{str(contact).lower()}}};
        {rule}
        [_vehicleCondition isEqualTo {str(closes).lower()}, "closes: " + str _vehicleCondition] call _check;
    """)


def test_a_refused_long_push_says_so():
    source = read("hardcorePushStart")
    refusal = source.split("if (!_componentsValid || {abs (_componentMl-_drug) > 0.001}) exitWith {", 1)[1].split("};", 1)[0]
    assert "unsupported component or route" in refusal and refusal.rstrip().endswith("false")
