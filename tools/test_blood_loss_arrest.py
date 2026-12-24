"""Blood-loss arrest configuration and owner-local episode regression tests."""
import os
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest


ADDONS = Path(__file__).resolve().parents[1] / "addons"
CIRC = ADDONS / "circulation"
VITALS = (ADDONS / "core/overrides/fnc_handleUnitVitals.sqf").read_text()


def test_server_settings():
    settings = (CIRC / "XEH_preInit.sqf").read_text()
    labels = ET.parse(CIRC / "stringtable.xml")
    for name, limits in (("bloodLossArrestChance", "[0, 1, 1, 2, true]"),
                         ("bloodLossArrestThreshold", "[0.30, 0.50, 0.40, 2, true]")):
        block = settings.split(f"QGVAR({name}),")[1].split("] call CBA_fnc_addSetting;")[0]
        assert '["ACME: Circulation", "Cardiac arrest & CPR"]' in block
        assert block.strip().endswith(limits + ",\n    true")
        for suffix in ("", "_Desc"):
            key = "STR_ACM_Circulation_SETTING_" + name[0].upper() + name[1:] + suffix
            assert labels.findtext(f".//Key[@ID='{key}']/English")


def test_episode_ownership_and_priority():
    assert VITALS.index("!local _unit") < VITALS.index("bloodLossArrestRoll")
    trigger = VITALS.index("EFUNC(circulation,bloodLossArrest)")
    assert VITALS.index("medical,Bleedout") < VITALS.index("recentAEDShock") < trigger
    assert trigger < VITALS.index("_heartRate < 40")
    assert 'QGVAR(bloodLossArrestRoll), nil, true' in (CIRC / "functions/fnc_resetVariables.sqf").read_text()
    assert '["ACM_circulation_bloodLossArrestRoll", "", true, true]' in (
        ADDONS / "acm_extended/functions/fn_clinicalFields.sqf").read_text()


def test_owner_roll_and_pressure(tmp_path):
    vm = os.environ.get("SQFVM") or shutil.which("sqfvm")
    if not vm:
        pytest.skip("SQF-VM required")
    risk = (CIRC / "functions/fnc_bloodLossArrest.sqf").read_text().split("\n", 1)[1]
    pressure = (CIRC / "functions/fnc_arrestMAP.sqf").read_text().split("\n", 1)[1]
    reset = VITALS[VITALS.index("if (_bloodVolume >= BLOOD_VOLUME_CLASS_3_HEMORRHAGE"):VITALS.index("private _woundBloodLoss")]
    # Use the real branches, substituting the CBA macros and engine network writes.
    case = "private _check = {" + risk + "}; private _pressure = {" + pressure + "}; private _reset = {" + reset + "};"
    for key, value in {
        "ACM_CUSTOM_BLOOD_LOSS_ARREST": "(round (_chanceSetting * 100) != 100 || {round (_thresholdSetting * 100) != 40})",
        "ACM_BLOOD_LOSS_CHANCE": "_chanceSetting",
        "ACM_BLOOD_LOSS_THRESHOLD": "_thresholdSetting",
        "BLOOD_VOLUME_CLASS_4_HEMORRHAGE": "3.6", "BLOOD_VOLUME_CLASS_3_HEMORRHAGE": "4.2",
        "DEFAULT_BLOOD_VOLUME": "6", "BLOOD_VOLUME_FATAL": "3",
        "QGVAR(bloodLossArrestRoll)": '"roll"', "QEGVAR(circulation,bloodLossArrestRoll)": '"roll"',
        "GET_MAP(_sys,_dia)": "(_dia + (_sys - _dia)/3)",
        "GET_BLOOD_VOLUME(_patient)": "_bloodVolume",
        ",_roll,true]": ",_roll]", ",nil,true]": ",nil]",
    }.items():
        case = case.replace(key, value)
    case += r"""
        private _unit = "Man" createVehicle [0,0,0];
        private _chanceSetting = 1;
        private _thresholdSetting = .40;
        private _bloodVolume = 3.5;
        ACME_fnc_bpCompute = {if (_this select 4) then {[80,120]} else {[0,0]}};
        if ([_unit,3.6] call _check || {!([_unit,3.599] call _check)}) then {throw "default"};
        if (([_unit,14] call _pressure) != 14) then {throw "default MAP"};
        _thresholdSetting = .3;
        if !([_unit,4.19] call _check) then {throw "early"};
        _thresholdSetting = .45;
        if ([_unit,3.4] call _check || {!([_unit,3.29] call _check)}) then {throw "late"};
        _thresholdSetting = .4;
        _chanceSetting = 0;
        if ([_unit,2.9] call _check) then {throw "disabled"};
        if (([_unit,14] call _pressure) != 55) then {throw "volume alone"};
        ACME_fnc_bpCompute = {[15,30]};
        if (([_unit,14] call _pressure) != 20) then {throw "independent shock"};
        _chanceSetting = .35;
        [_unit,3.59] call _check;
        private _first = _unit getVariable ["roll",-1];
        if (_first < 0) then {throw "missing roll"};
        for "_i" from 1 to 50 do {[_unit,3.59] call _check};
        if (_first != (_unit getVariable "roll")) then {throw "reroll"};
        _unit setVariable ["roll",.6];
        if ([_unit,3.59] call _check || {!([_unit,3.3] call _check)}) then {throw "progression"};
        _bloodVolume = 4.1; call _reset;
        if ((_unit getVariable ["roll",-1]) != .6) then {throw "partial recovery"};
        _bloodVolume = 4.2; call _reset;
        if !(isNil {_unit getVariable "roll"}) then {throw "reset"};
        _thresholdSetting = .50;
        if ([_unit,3.01] call _check) then {throw "endpoint"};
        diag_log "LOSS_PASS";
    """
    path = tmp_path / "blood_loss.sqf"
    path.write_text(case)
    result = subprocess.run([vm, "--automated", "--suppress-welcome", "--no-work-print", "--no-execute-print",
                             "--input-sqf", str(path)], capture_output=True, text=True, timeout=15)
    output = result.stdout + result.stderr
    assert result.returncode == 0 and "LOSS_PASS" in output and "[ERR]" not in output, output

