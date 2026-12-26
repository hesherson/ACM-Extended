"""B452: one entry evacuates everybody who lies at the evacuation point, on litters too.

The mod's own SQF runs in SQF-VM; casualties, litters and people are namespaces, the engine's answers are given by name.
"""
import re

import pytest

from test_b451_hands_free import code, null_checks
from test_menu_death_lifecycle import ROOT, adapt, execute

EVAC = ROOT / "addons/evacuation/functions"


def plain(name):
    text = null_checks(code(EVAC / f"fnc_{name}.sqf")).replace('#include "..\\script_component.hpp"', "")
    text = re.sub(r"QGVAR\((\w+)\)", r'"ACM_evacuation_\1"', text)
    text = re.sub(r"QACEGVAR\((\w+),(\w+)\)", r'"ace_\1_\2"', text)
    text = re.sub(r"L?LSTRING\((\w+)\)", r'"\1"', text)
    text = re.sub(r"\bFUNC\((\w+)\)", r"ACM_evacuation_fnc_\1", text)
    for old, new in (("allUnits", "_everybody"), ("alive _x", '(_x getVariable ["alive", true])'), ("IS_UNCONSCIOUS(_x)", '(_x getVariable ["out", true])'),
                     ("(objectParent _x)", '(_x getVariable ["seat", objNull])'), ("GET_SIDE(_number)", "_number"), ("sideEmpty", "9"),
                     ("_object modelToWorldVisual _position", "_position"), ("_x distance _centre", '_x getVariable ["far", 0]'),
                     ("attachedTo _thing", '_thing getVariable ["on", objNull]'), ('_thing isKindOf "AllVehicles"', '(_thing getVariable ["big", false])'),
                     ("isNull _thing", "(_thing isEqualTo objNull)"), ("isNull _object", "false"), ("!isServer", "false"),
                     ("deleteVehicle _x", "_gone pushBack _x"), ("isPlayer _x", '(_x getVariable ["player", false])')):
        text = text.replace(old, new)
    return f"ACM_evacuation_fnc_{name} = {{" + adapt(text) + "};\n"


SETUP = plain("pointCasualties") + plain("evacuatePoint") + """
    CBA_missionTime = 100;
    private _point = uiNamespace; _point setVariable ["ACM_evacuation_EvacuationSide", 1];
    private _a = _patient; private _litter = parsingNamespace; private _everybody = [_medic, _a];
    _a setVariable ["ACM_evacuation_casualtyTicketClaimed", true]; _a setVariable ["ACM_evacuation_CasualtySide", 1];
    private _gone = []; private _tickets = []; private _said = [];
    ACM_evacuation_fnc_setCasualtyTicket = {_tickets pushBack _this;}; CBA_fnc_targetEvent = {_said pushBack ((_this select 1) select 0);};
    private _lying = {[_point, [0,0,0], 10] call ACM_evacuation_fnc_pointCasualties};
"""


@pytest.mark.parametrize("state,lies", [
    ("", True), ('_a setVariable ["ACM_evacuation_casualtyTicketClaimed", false];', False), ('_a setVariable ["ACM_evacuation_CasualtySide", 0];', False),
    ('_a setVariable ["alive", false];', False), ('_a setVariable ["out", false];', False), ('_a setVariable ["far", 10.1];', False),
    ('_a setVariable ["seat", _litter];', False), ('_a setVariable ["on", _litter];', True),
    ('_a setVariable ["on", _litter]; _litter setVariable ["acme_drag_by", _medic];', False),
    ('_a setVariable ["on", _litter]; _litter setVariable ["acme_sked_lifted", true];', False),
    ('_a setVariable ["acme_drag_by", _medic];', False),
    # (carried by a medic, or on a litter that hangs in a vehicle or in somebody's arms)
    ('_a setVariable ["on", _medic]; _medic setVariable ["big", true];', False),
    ('_a setVariable ["on", _litter]; _litter setVariable ["on", _medic]; _medic setVariable ["big", true];', False),
    ('_point setVariable ["ACM_evacuation_EvacuationSide", 9];', False),
    # (a litter that is being lifted in front of a rescuer)
    ('_a setVariable ["on", _litter]; _litter setVariable ["acme_frontHolder", _medic];', False),
    # (just converted: his player is still in the body, or his machine still reads it)
    ('_a setVariable ["player", true];', False),
    ('_a setVariable ["ACM_evacuation_convertedAt", 96];', False), ('_a setVariable ["ACM_evacuation_convertedAt", 94];', True),
])
def test_who_lies_there(state, lies):
    execute(SETUP + state + f'private _found = call _lying; [_found isEqualTo {"[_a]" if lies else "[]"}, str _found] call _check;')


def test_everybody_goes_once_and_each_gives_back_one_ticket():
    execute(SETUP + """
        [_medic, _point, [0,0,0], 10] call ACM_evacuation_fnc_evacuatePoint;
        [_gone isEqualTo [_a] && {_tickets isEqualTo [[true, 1]]}, "one casualty, one ticket of his side"] call _check;
        [_said isEqualTo [["EvacuateCasualties_Success", 1]], str _said] call _check;
        // (the second medic's click comes before the engine has taken him away)
        [_medic, _point, [0,0,0], 10] call ACM_evacuation_fnc_evacuatePoint;
        [count _gone == 1 && {count _tickets == 1}, "evacuated twice"] call _check;
        [(_said select 1) isEqualTo "EvacuateCasualties_None", str _said] call _check;
    """)


def test_the_menu_asks_the_server_and_does_nothing_itself():
    text = code(EVAC / "fnc_defineEvacuationPoint.sqf").split('"ACM_Evacuation_EvacuateCasualties"', 1)[1]
    assert "CBA_fnc_serverEvent" in text and "deleteVehicle" not in text and "setCasualtyTicket" not in text
    assert "cachedCall" in text and "[_position, _distance max 10]" in text
    start = code(ROOT / "addons/evacuation/XEH_postInit.sqf")
    assert "[QGVAR(evacuateCasualties), {_this call FUNC(evacuatePoint)}] call CBA_fnc_addEventHandler;" in start.split("isMultiplayer", 1)[0]
    prep = (ROOT / "addons/evacuation/XEH_PREP.hpp").read_text()
    assert "PREP(evacuatePoint);" in prep and "PREP(pointCasualties);" in prep


def test_the_conversion_says_when_it_was_and_the_entry_is_no_second_node_on_a_menu():
    assert "_patient setVariable [QGVAR(convertedAt), CBA_missionTime, true];" in code(EVAC / "fnc_convertCasualty.sqf")
    text = code(EVAC / "fnc_defineEvacuationPoint.sqf")
    assert '[[], ["ACE_MainActions"]] select (_position isEqualTo [0,0,0] && {isClass (configOf _object >> "ACE_Actions" >> "ACE_MainActions")})' in text
    assert "[_object, 0, _own, _actions select 1] call ACEFUNC(interact_menu,addActionToObject);" in text
