import re
import pytest
from test_b451_hands_free import ROOT, SKED, code, sked, vm
from test_menu_death_lifecycle import execute


def watch():
    text = code(SKED / "XEH_postInit.sqf")
    body = text.split("acme_sked_stowedList = [];", 1)[1].split("[{", 1)[1].split("}, 2] call CBA_fnc_addPerFrameHandler;", 1)[0]
    body = body.replace("isNull _patient", "(_patient isEqualTo objNull)").replace("objectParent _patient", "_parent")
    body = body.replace("!isNull _seat", "!(_seat isEqualTo objNull)").replace("alive _vehicle", "_vehicleAlive").replace("diag_tickTime", "_now")
    return "private _watch = {" + re.sub(r"_vehicle addItemCargoGlobal (\[.*\]);", r"_packed pushBack (\1 select 0);", body) + "};"


def base(state):
    return f"""
        private _parent = objNull; private _vehicleAlive = true; private _now = 0; private _packed = []; private _restored = 0;
        acme_sked_fnc_srvRestore = {{_restored = _restored + 1; (_this select 0) setVariable ["acme_sked_stowed", nil];}};
        _patient setVariable ["acme_sked_stowed", true];
        {state}
    """ + watch()


def test_out_of_the_vehicle_without_the_event_the_litter_comes_back_once():
    execute(base('acme_sked_stowedList = [[_patient, -1, _medic, "ACME_SKED_Open"]];') + """
        _parent = _medic; {_now = _x; call _watch;} forEach [0, 2, 4, 6, 8];
        [_restored == 0 && {count acme_sked_stowedList == 1}, "seated"] call _check;
        _parent = objNull; {_now = _x; call _watch;} forEach [10, 12];
        [_restored == 0, "too early: " + str _restored] call _check;
        {_now = _x; call _watch;} forEach [14, 16, 18];
        [_restored == 1 && {acme_sked_stowedList isEqualTo []} && {_packed isEqualTo []}, "restored " + str _restored] call _check;
    """)


def test_back_in_a_seat_the_time_starts_again():
    execute(base('acme_sked_stowedList = [[_patient, -1, _medic, "ACME_SKED_Open"]];') + """
        _now = 0; call _watch; _parent = _medic; _now = 2; call _watch; _parent = objNull; _now = 4; call _watch; _now = 6; call _watch;
        [_restored == 0, "counted the time before the seat"] call _check;
    """)


def test_the_ordinary_way_takes_him_off_the_list():
    execute(base('acme_sked_stowedList = [[_patient, -1, _medic, "ACME_SKED_Open"]]; _patient setVariable ["acme_sked_stowed", nil];') + """
        call _watch; [_restored == 0 && {acme_sked_stowedList isEqualTo []}, "still watched"] call _check;
    """)
    text = code(SKED / "functions/fn_srvRestore.sqf")
    assert "acme_sked_stowedList = acme_sked_stowedList select {(_x select 0) isNotEqualTo _patient};" in text


@pytest.mark.parametrize("cls,alive,item", [("ACME_SKED_Open", True, '["ACME_SKED_Item"]'), ("ACME_Talon_Open", True, '["ACME_TestZone_Talon"]'),
                                            ("ACME_SKED_Open", False, "[]")])
def test_deleted_in_his_seat_the_litter_stays_in_the_vehicle(cls, alive, item):
    execute(base(f'_vehicleAlive = {str(alive).lower()}; acme_sked_stowedList = [[objNull, -1, _medic, "{cls}"]];') + f"""
        call _watch; call _watch;
        [_packed isEqualTo {item} && {{acme_sked_stowedList isEqualTo []}} && {{_restored == 0}}, "packed " + str _packed] call _check;
    """)


@pytest.mark.parametrize("where,talon,expected", [
    ("vehicle", False, "ACME_SKED_Item"), ("vehicle", True, "ACME_TestZone_Talon"), ("hoist", False, "ACME_SKED_Item"),
    ("linked", False, "laid out"), ("ground", True, "laid out"), ("dead vehicle", False, "laid out")])
def test_the_litter_of_a_deleted_casualty(where, talon, expected):
    state = {"vehicle": '_litter setVariable ["acme_sked_inVehicle", _heli];', "dead vehicle": '_litter setVariable ["acme_sked_inVehicle", _heli]; _up = false;',
             "hoist": '_litter setVariable ["acme_hoistHook", _hook]; _litter setVariable ["acme_hoistRoot", _hook];',
             "linked": '_litter setVariable ["acme_hoistHook", _hook];', "ground": ""}[where]
    text = (SKED / "functions/fn_srvUnstrap.sqf").read_text(encoding="utf-8").replace("\r\n", "\n")
    text = re.sub(r"_vehicle addItemCargoGlobal (\[.*\]);", r"_did pushBack (\1 select 0);", text)
    text = text.replace("deleteVehicle _litter;", "_gone = _gone + 1;")
    text = text.replace("alive _vehicle", "(_vehicle isEqualTo _heli && {_up})").replace("isNull _vehicle", "(_vehicle isEqualTo objNull)")
    text = text.replace('_litter isKindOf "ACME_Talon_Occupied"', str(talon).lower())
    run = vm(text, engine={"!isServer": "false", "_litter modelToWorld ": "",
                           "getDir _litter": "0", 'getText (configOf _litter >> "acmeLitterOpen")': '"x"', "isNull _open": "false"})
    execute(f"""
        private _litter = missionNamespace; private _heli = parsingNamespace; private _hook = profileNamespace; private _up = true;
        private _did = []; private _gone = 0; private _released = 0;
        _hook setVariable ["vtx_uh60_hoist_heli", _heli];
        {{_litter setVariable [_x, objNull];}} forEach ["acme_sked_inVehicle", "acme_hoistHook", "acme_hoistRoot"];
        acme_sked_fnc_isFieldCot = {{false}}; acme_sked_fnc_carrierParked = {{false}}; acme_sked_fnc_talonPole = {{}};
        acme_sked_fnc_place = {{_did pushBack "laid out"; _medic}}; acme_sked_fnc_srvRelease = {{_released = _released + 1;}};
        {state}
        [_litter] call {{{run}}};
        [_did isEqualTo ["{expected}"], str _did] call _check;
        [_gone == 1 && {{_released == 1}}, "not released once and removed once"] call _check;
    """)


@pytest.mark.parametrize("target,opened", [("objNull", True), ("_patient", True), ("_medic", False)])
def test_the_straps_open_again_when_he_is_gone(target, opened):
    run = vm((SKED / "functions/fn_srvStrapAbort.sqf").read_text(encoding="utf-8").replace("\r\n", "\n").replace("isNull _target", "(_target isEqualTo objNull)"),
             engine={"!isServer": "false"})
    execute(f"""
        private _litter = missionNamespace; private _arcs = 0; private _sent = [];
        _litter setVariable ["acme_sked_placer", [_medic, 5]]; _patient setVariable ["acme_sked_placing", _litter]; _medic setVariable ["acme_sked_placing", objNull];
        acme_sked_fnc_sendLocal = {{_sent pushBack _this;}}; acme_sked_fnc_strapArcs = {{_arcs = _arcs + 1;}};
        [_medic, {target}, _litter] call {{{run}}};
        [(_arcs == 1) isEqualTo {str(opened).lower()}, "straps " + str _arcs] call _check;
        [isNil {{_litter getVariable "acme_sked_placer"}}, "still held"] call _check;
    """)


def test_the_server_hears_the_abort_without_a_casualty():
    line = code(SKED / "functions/fn_request.sqf").split('if (_action == "strapAbort") exitWith {', 1)[1].split("};", 1)[0]
    assert "isNull _target" not in line


def test_left_over_marks():
    assert "acme_sked_stowedList pushBack [_patient, -1, objectParent _patient" in code(SKED / "functions/fn_srvRelease.sqf")
    mount = code(SKED / "functions/fn_carrierMount.sqf").split('addEventHandler ["Deleted",{', 1)[1].split("}];", 1)[0]
    assert '["ace_cargo_canLoad",nil,true]' in mount and '["ace_dragging_canCarry",true,true]' in mount
    quit_ = code(SKED / "functions/fn_glide.sqf").split("if (_quit && {_phase < 3}) exitWith {", 1)[1].split("switch (_phase)", 1)[0]
    assert re.search(r'if \(_done isNotEqualTo \{\}\) then \{_object setVariable \["acme_talon_busy", nil, true\];\};', quit_)


@pytest.mark.parametrize("end,goes", [("attach", True), ("attach other", False), ("world", False)])
def test_a_mount_that_is_broken_off_leaves_the_carrier_empty(end, goes):
    quit_ = code(SKED / "functions/fn_glide.sqf").split("if (_quit && {_phase < 3}) exitWith {", 1)[1]
    part = "if ((_end select 0) ==" + quit_.split("if ((_end select 0) ==", 1)[1].split("        };\n        if (!isNull _helper", 1)[0]
    execute(f"""
        private _cart = missionNamespace; private _object = _patient;
        _cart setVariable ["acme_cartLitter", {"_medic" if "other" in end else "_object"}];
        private _end = ["{end.split()[0]}", _cart];
        {vm(part)}
        [(isNil {{_cart getVariable "acme_cartLitter"}}) isEqualTo {str(goes).lower()}, "carrier"] call _check;
    """)


def test_nobody_carries_off_a_talon_that_is_being_mounted():
    carry = code(ROOT / "addons/core/overrides/fnc_canCarry.sqf").split('if (_target isKindOf "ACME_SKED_Base" && {', 1)[1].split("}) exitWith {false};", 1)[0]
    assert '{_target getVariable ["acme_talon_busy", false]}' in carry
