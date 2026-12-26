"""v1.4.1.2: a snapped hung-bag line pulls out the field IV only, or the whole IV when there is no field IV.

mavis 2026-12-14: "if a field IV is not established ... then it should pull that entire IV catheter setup out.
whereas if they DO have a field IV established, it should only pull out that external IV setup out and not the
actual access IV. this should happen when people are hanging bags and walk out of range enough to snap the line".

The owner decision in fn_ivLineSnap.sqf runs in SQF-VM (skipped without it). Native IV storage, bag custody, mark
commits and event transport are stand-ins: the manual-pull functions they stand for have their own tests.
"""
import re
from pathlib import Path

import pytest

from test_menu_death_lifecycle import adapt, execute, read

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "functions"


def src(name):
    return (F / f"fn_{name}.sqf").read_text()


# --- wiring -------------------------------------------------------------------------------------------------

def test_function_registered_and_owner_routed():
    config = (ROOT / "config.cpp").read_text()
    assert re.search(r"class ivCatheterPull \{\};\s*class ivLineSnap \{\};", config)
    dispatch = src("ownerDispatch")
    assert 'case "ivLineSnap": {(["snap",_patient]+(_args select [0,4])) call ACME_fnc_ivLineSnap;};' in dispatch


def test_held_bag_snaps_both_hands_before_the_bag_comes_down():
    tick = src("hangBagTick")
    first = tick.index('["send", _patient, _medic getVariable ["ACME_hang_Part", ""], _medic getVariable ["ACME_hang_Line", []], _medic] call ACME_fnc_ivLineSnap')
    # the first bag's part/line are read before the second bag can take over the first slot
    assert first < tick.index('[_medic, 0, _snapped + " Bag lowered."] call ACME_fnc_hangBagSecondDrop')
    assert '_why = _snapped + " Bag lowered.";' in tick
    second = tick.index('["send", _patient, _medic getVariable ["ACME_hang2_Part", ""], _medic getVariable ["ACME_hang2_Line", []], _medic] call ACME_fnc_ivLineSnap')
    assert second < tick.index('[_medic, 1, _snapped + " Bag lowered."] call ACME_fnc_hangBagSecondDrop')
    assert "IV line pulled free. Bag lowered." not in tick.split("_why = _snapped")[0].split("ACME_fnc_ivLinePulled")[1]


def test_stand_and_cord_snap_before_the_bag_is_cleared():
    server = src("ivStandServer")
    tension = server[server.index('case "tension"'):server.index('case "request"')]
    assert '_x params ["_stand", "_slot", "_patient", "_jip", ["_hungPart", ""], ["_hungLine", []]];' in tension
    assert tension.index('["send", _patient, _hungPart, _hungLine, _receiver] call ACME_fnc_ivLineSnap') < tension.index("call _fnc_clear")
    # the hung entry really is [stand, slot, patient, jip, part, line]
    assert "ACME_ivStand_hung pushBack [_stand, _slot, _patient, _jip, _part, _line];" in server


def test_line_tension_does_not_cover_the_stand_message():
    tension = src("lineTension")
    assert '(_y select 2) != "held IV line" && {((_y select [0,2]) findIf {_x isKindOf "Land_IntravenStand_01_base_F" || {_x isKindOf "ACME_IVCarabiner"}}) < 0}' in tension


def test_no_per_frame_cost():
    snap = src("ivLineSnap")
    for word in ("addPerFrameHandler", "waitAndExecute", "lineIntersects", "nearEntities", "nearObjects", "remoteExec"):
        assert word not in snap


# --- owner decision (SQF-VM) --------------------------------------------------------------------------------

FIXTURE = r'''
private _calls = [];
private _running = true;
ACME_fnc_ivRunningBag = {if (_running) then {["leftarm", ["SalineBag",500,0,1,true,"",0,0,"bag:1"]]} else {[]}};
ACME_fnc_ivSiteIndex = {''' + adapt(read("ivSiteIndex")) + r'''};
ACME_fnc_ivFieldTransition = {''' + adapt(read("ivFieldTransition")) + r'''};
ACME_fnc_ivAccessoryUnplug = {_calls pushBack ["unplug"] + _this; true};
ACM_circulation_fnc_setIVLocal = {_calls pushBack ["setIV"] + _this;};
ACME_fnc_ivMarkCommit = {_calls pushBack ["mark", _this select 1]; true};
ACME_fnc_ivLogSite = {"L AC"};
ace_medical_treatment_fnc_addToLog = {_calls pushBack ["log", _this select 2];};
ACME_fnc_ownerDispatch = {_calls pushBack ["dispatch", _this select 1, _this select 2];};
ACME_fnc_ivLineSnap = {''' + adapt(read("ivLineSnap")) + r'''};
private _hub = {
    params ["_state"];
    ["leftarm","front",0.4,0.5,"hub","","",16,0,"",  "middle",0,0,0,"ivhub:0:1",_state,[],"ivline:x",3]
};
private _reset = {
    params ["_state"];
    _calls = [];
    _running = true;
    _patient setVariable ["ACM_circulation_IV_Placement", [[0,0,0],[0,0,0],[0,1,0],[0,0,0],[0,0,0],[0,0,0]]];
    _patient setVariable ["ACME_IV_Marks", [[_state] call _hub]];
    _patient setVariable ["ACME_IV_MarkVer", 0];
    _patient setVariable ["ACME_clinicalEpoch", 4];
};
private _check = {params ["_got","_want","_what"]; if !(_got isEqualTo _want) then {_ok = false; diag_log format ["FAIL %1: got %2 want %3", _what, _got, _want];};};
private _line = [1, true, "bag:1"];
'''


def run(body):
    execute(FIXTURE + body)


def test_plain_iv_pulls_the_whole_catheter():
    run(r'''
[[true,true,true,true,false,0]] call _reset;
[["peek",_patient,"leftarm",_line] call ACME_fnc_ivLineSnap, 2, "peek"] call _check;
[["snap",_patient,"leftarm",_line,_medic,4] call ACME_fnc_ivLineSnap, 2, "snap"] call _check;
[(_calls select 0) select 0, "unplug", "unplug first"] call _check;
[(_calls select 1), ["setIV",_medic,_patient,"leftarm",0,true,1,4], "catheter removed, leftover to the receiver"] call _check;
[(_calls select 2) select 1, "remove", "hub mark removed"] call _check;
[(_calls select 3) select 1, "IV pulled out by a snapped line, %1", "log"] call _check;
''')


def test_field_iv_pulls_only_the_external_set():
    run(r'''
[[true,true,true,true,true,14,true]] call _reset;
[["peek",_patient,"leftarm",_line] call ACME_fnc_ivLineSnap, 1, "peek"] call _check;
[["snap",_patient,"leftarm",_line,_medic,4] call ACME_fnc_ivLineSnap, 1, "snap"] call _check;
[count (_calls select {(_x select 0) == "setIV"}), 0, "access IV stays"] call _check;
[count (_calls select {(_x select 0) == "mark"}), 0, "hub mark stays"] call _check;
[(_calls select 0), ["unplug",_patient,"leftarm",1], "tubing and bags off that site"] call _check;
private _row = (_patient getVariable ["ACME_IV_Marks",[]]) select 0;
[_row select 15, [false,false,false,false,true,0,true], "saline lock and base dressing stay, field set gone"] call _check;
[_row select 17, "", "line id cleared"] call _check;
[_patient getVariable ["ACME_IV_MarkVer",0], 1, "marks republished"] call _check;
[(_calls select 1) select 1, "Field IV pulled out by a snapped line, %1", "log"] call _check;
''')


def test_nothing_more_comes_out_for_io_a_gone_line_or_no_iv():
    run(r'''
[[true,true,true,true,false,0]] call _reset;
[["snap",_patient,"leftarm",[1,false,"bag:1"],_medic,4] call ACME_fnc_ivLineSnap, 0, "IO"] call _check;
_running = false;
[["snap",_patient,"leftarm",_line,_medic,4] call ACME_fnc_ivLineSnap, 0, "line already off this site"] call _check;
_running = true;
[["snap",_patient,"leftarm",[0,true,"bag:1"],_medic,4] call ACME_fnc_ivLineSnap, 0, "no IV at that site"] call _check;
[["snap",_patient,"leftarm",_line,_medic,3] call ACME_fnc_ivLineSnap, 0, "stale clinical epoch"] call _check;
[count _calls, 0, "no changes"] call _check;
''')


def test_send_asks_the_owner_and_names_what_came_out():
    run(r'''
[[true,true,true,true,true,16]] call _reset;
[["send",_patient,"leftarm",_line,_medic] call ACME_fnc_ivLineSnap, "IV line snapped. The field IV pulled out; the access IV stayed in.", "field text"] call _check;
[_calls select 0, ["dispatch","ivLineSnap",["leftarm",_line,_medic,4]], "owner asked"] call _check;
[[false,false,false,true,false,0]] call _reset;
[["send",_patient,"leftarm",_line,_medic] call ACME_fnc_ivLineSnap, "IV line snapped. The IV catheter pulled out.", "plain text"] call _check;
_calls = [];
[["send",_patient,"leftarm",[1,false,"bag:1"],_medic] call ACME_fnc_ivLineSnap, "IV line pulled free.", "IO text"] call _check;
[count _calls, 0, "IO: no owner request"] call _check;
''')
