"""v1.4.1.2: a carried blood cooler is set down, opened and drawn from beside a medic setting up blood.

The prop is cosmetic. The medic's client sends one small CBA event per phase and every client draws a local simple
object, so nothing global is created (BattlEye) and the server does no work. The sender runs in SQF-VM with the menu,
list and engine queries as fixtures; the local renderer is checked for what it may and may not do.
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

FUNCTIONS = Path(__file__).resolve().parent.parent / 'functions'
ADDON = FUNCTIONS.parent


def read(name):
    return (FUNCTIONS / f'fn_{name}.sqf').read_text(encoding='utf-8')


def cue_source():
    code = read('coolerPropCue')
    for old, new in (
        ('hasInterface', 'true'),
        ('isNull _medic', 'false'),
        ('!alive _medic', '!_aliveFixture'),
        ('!isNull objectParent _medic', '_inVehicleFixture'),
        ('isNull (findDisplay 86000)', '!_menuOpen'),
        ('(findDisplay 86000) displayCtrl 86005', '"list"'),
        ('isNull _list', 'false'),
        ('lbCurSel _list', '_selectionFixture'),
        ('(_list lbData _row)', '_rowDataFixture'),
        ('getDirVisual _medic', '90'),
        ('getPosASLVisual _medic', '[100,200,5]'),
        ('diag_tickTime', '_nowFixture'),
        ('[_medic] call ACME_fnc_coolerRows', '_rowsFixture'),
        ('call CBA_fnc_globalEvent', 'call _recordEvent'),
    ):
        assert old in code, old
        code = code.replace(old, new)
    code = re.sub(r'lineIntersectsSurfaces \[[^\n]*\]', '_hitsFixture', code)
    return code


def run(body):
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    program = r'''
private _ok = true;
private _check = {params ["_condition","_message"]; if (!_condition) then {_ok = false; diag_log ("CHECK FAILED: " + _message);};};
private _events = [];
private _recordEvent = {_events pushBack +_this;};
private _menuOpen = true;
private _aliveFixture = true;
private _inVehicleFixture = false;
private _selectionFixture = 0;
private _rowDataFixture = "ACME_BloodBag_ONeg_500|Blood500|COOLER";
private _nowFixture = 10;
private _hitsFixture = [[[101,199,4.9],[0,0,1]]];
private _rowsFixture = [["sid1",["ACME_BloodCooler_CSWB4U",0,[["ACME_BloodBag_ONeg_500",0]],0]]];
ACE_player = "medic";
missionNamespace setVariable ["ACME_coolerPropCue",[]];
missionNamespace setVariable ["ACME_coolerPropSerial",0];
missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Target","patient"];
private _cue = {''' + cue_source() + r'''};
''' + body + '\ndiag_log (if (_ok) then {"PROP_OK"} else {"PROP_FAIL"});'
    with tempfile.TemporaryDirectory(prefix='acme-prop-') as directory:
        path = Path(directory) / 'case.sqf'
        path.write_text(program, encoding='utf-8')
        result = subprocess.run([vm, '--automated', '--suppress-welcome', '--no-execute-print', '--no-work-print',
                                 '--input-sqf', str(path)], capture_output=True, text=True, timeout=15)
    output = result.stdout + result.stderr
    assert result.returncode == 0 and '[ERR]' not in output and '[FAT]' not in output, output
    assert 'PROP_OK' in output and 'PROP_FAIL' not in output, output


def test_picking_a_carried_cooled_unit_opens_one_cooler_then_draws_and_closes_once():
    run(r'''
        ["medic","pick"] call _cue;
        [count _events == 1,"pick did not send one open"] call _check;
        (_events select 0) params ["_name","_args"];
        [_name == "ACME_coolerProp","wrong event"] call _check;
        [(_args select 1) == "open" && {(_args select 2) == 1} && {(_args select 3) == 4},"open, serial 1, 4U expected"] call _check;
        [(_args select 4) isEqualTo [101,199,4.9],"not set on the surface found beside the medic"] call _check;
        [count _args == 7,"payload grew"] call _check;
        ["medic","pick"] call _cue;
        [count _events == 1,"a second pick sent again"] call _check;
        _nowFixture = 11;
        ["medic","draw","ACME_BloodCooler_CSWB4U"] call _cue;
        [count _events == 2 && {((_events select 1) select 1) select 1 == "draw"},"draw not sent"] call _check;
        [((_events select 1) select 1) select 2 == 1,"draw moved to a new cooler"] call _check;
        _nowFixture = 11.5;
        ["medic","draw","ACME_BloodCooler_CSWB4U"] call _cue;
        [count _events == 2,"draws not throttled"] call _check;
        _nowFixture = 13;
        ["medic","draw","ACME_BloodCooler_CSWB4U"] call _cue;
        [count _events == 3,"later draw dropped"] call _check;
        ["medic","close"] call _cue;
        [count _events == 4 && {((_events select 3) select 1) isEqualTo ["medic","close",1]},"close not sent"] call _check;
        ["medic","close"] call _cue;
        [count _events == 4,"close sent twice"] call _check;
        ["medic","pick"] call _cue;
        [count _events == 5 && {((_events select 4) select 1) select 2 == 2},"next session not a new serial"] call _check;
    ''')


def test_only_the_medics_own_carried_cooler_in_an_open_menu_makes_a_prop():
    run(r'''
        _rowDataFixture = "ACME_BloodBag_ONeg_500|Blood500";
        ["medic","pick"] call _cue;
        [count _events == 0,"a plain bag row opened a cooler"] call _check;
        _rowDataFixture = "ACME_BloodBag_APos_500|Blood500|COOLER";
        ["medic","pick"] call _cue;
        [count _events == 0,"blood held only by a set-down box opened a carried cooler"] call _check;
        _selectionFixture = -1;
        ["medic","pick"] call _cue;
        [count _events == 0,"no selection opened a cooler"] call _check;
        ["other","draw","ACME_BloodCooler_CSWB4U"] call _cue;
        [count _events == 0,"another unit's draw sent from this client"] call _check;
        _menuOpen = false;
        ["medic","draw","ACME_BloodCooler_CSWB4U"] call _cue;
        [count _events == 0,"a draw after the menu closed opened a cooler"] call _check;
        _menuOpen = true; _inVehicleFixture = true;
        ["medic","draw","ACME_BloodCooler_CSWB4U"] call _cue;
        [count _events == 0,"a cooler was set down from a vehicle seat"] call _check;
        _inVehicleFixture = false;
        ["medic","close"] call _cue;
        [count _events == 0,"close without a prop sent an event"] call _check;
        ["medic","draw","ACME_BloodCooler_CSWB2U"] call _cue;
        [count _events == 1 && {((_events select 0) select 1) select 3 == 2},"draw from a 2U set down a different size"] call _check;
        [((_events select 0) select 1) select 1 == "draw","first draw must place and draw"] call _check;
    ''')


def test_no_surface_hit_keeps_the_medics_floor_and_steep_hits_stay_upright():
    run(r'''
        _hitsFixture = [];
        ["medic","pick"] call _cue;
        private _args = (_events select 0) select 1;
        [(_args select 4) select 2 == 5,"fell back to terrain instead of the medic's floor"] call _check;
        [(_args select 6) isEqualTo [0,0,1],"not upright"] call _check;
        ["medic","close"] call _cue;
        _hitsFixture = [[[101,199,4.9],[0.9,0,0.2]]];
        ["medic","pick"] call _cue;
        [((_events select 2) select 1) select 6 isEqualTo [0,0,1],"tipped on a steep hit"] call _check;
    ''')


def test_renderer_is_local_only_and_cleans_up():
    show = read('coolerPropShow')
    # Local simple objects only: no global vehicles, no remote calls, no public variables (BattlEye, network).
    assert 'createVehicle' not in show and 'remoteExec' not in show and 'publicVariable' not in show
    assert re.search(r'setVariable \[[^\]]*,\s*true\]', show) is None
    creates = re.findall(r'createSimpleObject \[[^\n]*', show)
    assert creates and all(c.rstrip().endswith('true];') for c in creates), creates
    # Same models a deployed box uses; closes then goes away; a watchdog runs only while props exist.
    assert 'bloodcooler%1u_%2.p3d' in show and '["closed","open"]' in show
    assert 'CBA_fnc_waitAndExecute' in show and '0.8] call CBA_fnc_waitAndExecute' in show
    assert 'CBA_fnc_removePerFrameHandler' in show and ',1] call CBA_fnc_addPerFrameHandler' in show
    for guard in ('!alive _medic', '!isNull objectParent _medic', '> 4', '+ 900'):
        assert guard in show, guard
    assert 'hasInterface' in show


def test_hooks_registration_and_draw_path():
    config = (ADDON / 'config.cpp').read_text(encoding='utf-8')
    assert 'class coolerPropCue {};' in config and 'class coolerPropShow {};' in config
    post = read('postInit')
    assert post.count('call ACME_fnc_registerCoolerPropRuntime;') == 1 and 'class registerCoolerPropRuntime {};' in config
    register = read('registerCoolerPropRuntime')
    assert 'if (hasInterface && {isNil "ACME_coolerPropEH"}) then {' in register
    assert 'ACME_coolerPropEH = ["ACME_coolerProp", {_this call ACME_fnc_coolerPropShow;}] call CBA_fnc_addEventHandler;' in register
    layout = read('layoutTransfusionMenu')
    assert '[ACE_player,"close"] call ACME_fnc_coolerPropCue;' in layout
    assert layout.count('[ACE_player,"pick"] call ACME_fnc_coolerPropCue;') == 3
    draw = read('coolerDraw')
    carried, box = draw.split('private _boxes=', 1)
    assert '[_owner,"draw",_base] call ACME_fnc_coolerPropCue;' in carried
    assert 'coolerPropCue' not in box
    cue = read('coolerPropCue')
    assert cue.count('CBA_fnc_globalEvent') == 3 and 'createSimpleObject' not in cue and 'remoteExec' not in cue
    for text in (cue, read('coolerPropShow')):
        assert '—' not in text
