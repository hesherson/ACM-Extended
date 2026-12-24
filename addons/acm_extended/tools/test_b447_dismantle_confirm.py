"""v1.4.1.2: Dismantle Set sits in the Prepared IV sets action row, on the right, in red, and asks "Confirm?" first.

The first press only arms the question for the selected set; a second press on that same set reserves and dismantles
it. Any other button, tab or body part press, another set, a set that can no longer come apart, or leaving Prepared IV
sets drops the question. The start of fn_preparedDismantle runs in SQF-VM with the menu and ledger as fixtures.
Also here: a FAST1 IO goes in within 3 s, whatever the setting says.
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent
ROOT = ADDON.parent.parent


def read(name):
    return (ADDON / 'functions' / f'fn_{name}.sqf').read_text(encoding='utf-8')


def dismantle_source():
    code = read('preparedDismantle')
    for old, new in (
        ('findDisplay 86000', '_displayFixture'),
        ('isNull _display', 'false'),
        ('ACE_player', '_medicFixture'),
        ('isNull _medic', 'false'),
        ('!local _medic', 'false'),
        ('!alive _medic', 'false'),
        ('_display displayCtrl 86145', '"sets"'),
        ('isNull _setList', 'false'),
        ('lbCurSel _setList', '_selectionFixture'),
        ('_setList lbData _row', '_rowDataFixture'),
        ('clientOwner', '2'),
        ('call ACME_fnc_updateTransfusionControls', 'call _refresh'),
        ('call ACME_fnc_preparedDismantleParts', 'call _parts'),
        ('call ACME_fnc_inventoryLedgerReserve', 'call _reserve'),
        ('call ACME_fnc_clinicalNotice', 'call _notice'),
        ('call ace_common_fnc_displayTextStructured', 'call _notice'),
    ):
        assert old in code, old
        code = code.replace(old, new)
    return code


def run(body):
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    program = r'''
private _ok = true;
private _check = {params ["_condition","_message"]; if (!_condition) then {_ok = false; diag_log ("CHECK FAILED: " + _message);};};
private _displayFixture = missionNamespace;
private _medicFixture = uiNamespace;
private _selectionFixture = 0;
private _rowDataFixture = "set:one";
private _refreshes = 0;
private _reserves = [];
private _notices = 0;
private _refresh = {_refreshes = _refreshes + 1;};
private _parts = {["ACME_YTubing"]};
private _reserve = {_reserves pushBack +_this; []};
private _notice = {_notices = _notices + 1;};
_medicFixture setVariable ["ACE_isUnconscious",false];
_medicFixture setVariable ["ACME_persistenceFrozen",false];
_medicFixture setVariable ["ACME_preparedDismantlePending",""];
_medicFixture setVariable ["ACME_preparedIVSets",[["set:one"],["set:two"]]];
_medicFixture setVariable ["ACME_infusion_PreparedBags",[]];
_displayFixture setVariable ["ACME_txDismantleArm",""];
missionNamespace setVariable ["ACME_preparedDismantleSerial",0];
private _dismantle = {''' + dismantle_source() + r'''};
''' + body + '\ndiag_log (if (_ok) then {"CONFIRM_OK"} else {"CONFIRM_FAIL"});'
    with tempfile.TemporaryDirectory(prefix='acme-dismantle-') as directory:
        path = Path(directory) / 'case.sqf'
        path.write_text(program, encoding='utf-8')
        result = subprocess.run([vm, '--automated', '--suppress-welcome', '--no-execute-print', '--no-work-print',
                                 '--input-sqf', str(path)], capture_output=True, text=True, timeout=15)
    output = result.stdout + result.stderr
    assert result.returncode == 0 and '[ERR]' not in output and '[FAT]' not in output, output
    assert 'CONFIRM_OK' in output and 'CONFIRM_FAIL' not in output, output


def test_first_press_only_asks_and_the_second_press_on_the_same_set_dismantles():
    run(r'''
        call _dismantle;
        [count _reserves == 0,"the first press dismantled without asking"] call _check;
        [(_displayFixture getVariable "ACME_txDismantleArm") == "set:one","Confirm? not armed for the selected set"] call _check;
        [_refreshes == 1,"the button was not repainted to Confirm?"] call _check;
        call _dismantle;
        [count _reserves == 1 && {((_reserves select 0) select 2) == "set:one"},"Confirm? did not dismantle the set"] call _check;
        [(_displayFixture getVariable "ACME_txDismantleArm") == "","Confirm? stayed armed after use"] call _check;
    ''')


def test_confirm_for_one_set_never_dismantles_another():
    run(r'''
        call _dismantle;
        _rowDataFixture = "set:two";
        call _dismantle;
        [count _reserves == 0,"a Confirm? armed on one set dismantled another"] call _check;
        [(_displayFixture getVariable "ACME_txDismantleArm") == "set:two","the new set was not the one asking"] call _check;
    ''')


def test_a_set_that_cannot_come_apart_never_arms():
    run(r'''
        _parts = {[]};
        call _dismantle;
        [(_displayFixture getVariable "ACME_txDismantleArm") == "" && {_notices == 1},"an ineligible set armed Confirm?"] call _check;
        _parts = {["ACME_YTubing"]};
        _medicFixture setVariable ["ACME_preparedDismantlePending","busy"];
        call _dismantle;
        [(_displayFixture getVariable "ACME_txDismantleArm") == "","a set armed while another dismantle was pending"] call _check;
    ''')


def test_other_actions_and_menu_switches_cancel_and_the_button_is_red():
    layout = read('layoutTransfusionMenu')
    hook = layout.split('// v1.4.1.2: Dismantle Set asks "Confirm?" first', 1)[1].split('} forEach (allControls _display);', 1)[0]
    assert '(ctrlType _x) in [1,11,16] && {ctrlIDC _x != 86142}' in hook
    assert '"ButtonClick",{(ctrlParent (_this select 0)) setVariable ["ACME_txDismantleArm",""]; false}' in hook
    # The hooks are added once per menu, with the other once-only display hooks.
    assert layout.index('ACME_txLayoutHooks') < layout.index('forEach (allControls _display);')
    paint = layout.split('// v1.4.1.2: Dismantle Set is red', 1)[1].split('_tint];', 1)[0]
    assert '[[0.86,0.30,0.28,1],[1,0.10,0.08,1]] select _armed' in paint
    update = read('updateTransfusionControls')
    assert 'if (_dArm != "" && {!_dOk || {_dArm != _dId}}) then {_dArm = ""; _display setVariable ["ACME_txDismantleArm",""];};' in update
    assert '_ctrlY ctrlSetText (["Dismantle Set","Confirm?"] select (_dArm != ""));' in update
    assert 'if (!_dismantleY) then {_display setVariable ["ACME_txDismantleArm",""];};' in update
    dismantle = read('preparedDismantle')
    assert dismantle.index('ACME_txDismantleArm') < dismantle.index('ACME_fnc_inventoryLedgerReserve')


def test_fast_io_goes_in_within_three_seconds():
    setting = (ROOT / 'addons/circulation/XEH_preInit.sqf').read_text(encoding='utf-8')
    block = setting.split('QGVAR(treatmentTimeIO_FAST1),', 1)[1].split('] call CBA_fnc_addSetting;', 1)[0]
    assert '[1, 3, 3, 1],' in block
    config = (ADDON / 'config.cpp').read_text(encoding='utf-8')
    fast = config.split('class InsertIO_FAST1: InsertIV_16_Upper {', 1)[1].split('class InsertIO_EZ:', 1)[0]
    match = re.search(r'treatmentTime = "([^"]+)";', fast)
    assert match and 'min 3' in match.group(1) and 'ACM_circulation_treatmentTimeIO_FAST1' in match.group(1)
    # EZ-IO keeps its own drill-sound length.
    core = (ROOT / 'addons/core/ACE_Medical_Treatment_Actions.hpp').read_text(encoding='utf-8')
    ez = core.split('class InsertIO_EZ: InsertIO_FAST1 {', 1)[1].split('};', 1)[0]
    assert 'treatmentTime = 3.1237708333;' in ez
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    cases = ' '.join(
        f'ACM_circulation_treatmentTimeIO_FAST1 = {value}; if (({match.group(1)}) != {want}) then {{_ok = false;}};'
        for value, want in ((4, 3), (30, 3), (2, 2), (0, 1)))
    with tempfile.TemporaryDirectory(prefix='acme-io-') as directory:
        path = Path(directory) / 'case.sqf'
        path.write_text('private _ok = true; ' + cases + ' diag_log (if (_ok) then {"IO_OK"} else {"IO_FAIL"});',
                        encoding='utf-8')
        result = subprocess.run([vm, '--automated', '--suppress-welcome', '--no-execute-print', '--no-work-print',
                                 '--input-sqf', str(path)], capture_output=True, text=True, timeout=15)
    output = result.stdout + result.stderr
    assert 'IO_OK' in output and '[ERR]' not in output, output
