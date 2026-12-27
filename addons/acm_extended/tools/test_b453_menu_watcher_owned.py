"""B453: the medical menu refresh restored after a procedure screen belongs to the open menu, and ends with it.

Four players, 2026-12-25, and again on B452 (2026-12-26): after a chest seal try that gave up, the player's progress
bars ended at once and screens shut on their first frame, for minutes. The try's own close brings the medical menu
back; a second close while that menu was up made ACM_GUI_fnc_resumeMedicalMenuPFH add ACE's bare menuPFH beside the
menu's live renderer. The menu's close removes only the handler its display owns, so the bare one ran to the end of
the mission and called closeDialog 0 whenever the player was out of reach of that menu's casualty.

The real pause, resume and retire functions and the handler lines of the menu's close run here in SQF-VM. A display
is a namespace, a frame calls every handler that is left, and ACE's menuPFH only counts its calls.
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
GUI = ROOT / 'addons/gui'


def body(rel):
    text = (GUI / rel).read_text(encoding='utf-8')
    text = text.replace('#include "..\\script_component.hpp"', '')
    # a display is a namespace here, and one that is gone is objNull (the VM has no isNull for a namespace)
    text = text.replace('displayNull', 'objNull').replace('isNull _display', '(_display isEqualTo objNull)')
    return text.replace('isNull (uiNamespace getVariable ["ace_medical_gui_menuDisplay", objNull])',
                        '((uiNamespace getVariable ["ace_medical_gui_menuDisplay", objNull]) isEqualTo objNull)')


def menu_close():
    text = body('overrides/fnc_onMenuClose.sqf')
    part = text[text.index('private _ownedPFH = '):text.index('uiNamespace setVariable [QACEGVAR(medical_gui,menuDisplay), objNull];')]
    part = part.replace('QACEGVAR(medical_gui,menuPFH)', '"ace_medical_gui_menuPFH"').replace('ACEGVAR(medical_gui,menuPFH) = -1;', 'ace_medical_gui_menuPFH = -1;')
    assert 'GVAR' not in part
    return part + 'uiNamespace setVariable ["ace_medical_gui_menuDisplay", objNull];'


SETUP = r'''
private _failed = [];
private _check = {params ["_ok", "_what"]; if (!_ok) then {_failed pushBack _what}};
private _handlers = []; private _next = 100; private _stock = 0;
CBA_fnc_addPerFrameHandler = {params ["_fn", "", "_args"]; _next = _next + 1; _handlers pushBack [_next, _fn, _args]; _next};
CBA_fnc_removePerFrameHandler = {params ["_id"]; _handlers = _handlers select {(_x select 0) != _id}};
ace_medical_gui_fnc_menuPFH = {_stock = _stock + 1};
private _frame = {_stock = 0; {[_x select 2, _x select 0] call (_x select 1)} forEach (+_handlers); _stock};
ACM_GUI_fnc_pauseMedicalMenuPFH = {''' + '%PAUSE%' + r'''};
ACM_GUI_fnc_resumeMedicalMenuPFH = {''' + '%RESUME%' + r'''};
ACM_GUI_fnc_retireMedicalMenuPFH = {''' + '%RETIRE%' + r'''};
private _menuClose = {params ["_display"]; ''' + '%CLOSE%' + r'''};
// a medical menu opens: ACE's handle for it, then one frame later the menu's own renderer, and ACE's handle is retired
private _menuOpen = {
    params ["_display"];
    uiNamespace setVariable ["ace_medical_gui_menuDisplay", _display];
    private _first = [{call ace_medical_gui_fnc_menuPFH}, 0, []] call CBA_fnc_addPerFrameHandler;
    _display setVariable ["ACME_medicalMenuPFH", _first];
    missionNamespace setVariable ["ace_medical_gui_menuPFH", _first];
    private _renderer = [{
        params ["_args", "_id"];
        if ((_args select 0) isNotEqualTo (uiNamespace getVariable ["ace_medical_gui_menuDisplay", objNull])) exitWith {
            [_id] call CBA_fnc_removePerFrameHandler;
            if ((uiNamespace getVariable ["ACME_medicalMenuRendererPFH", -1]) == _id) then {uiNamespace setVariable ["ACME_medicalMenuRendererPFH", -1]};
        };
        call ace_medical_gui_fnc_menuPFH;
    }, 0, [_display]] call CBA_fnc_addPerFrameHandler;
    uiNamespace setVariable ["ACME_medicalMenuRendererPFH", _renderer];
    [_renderer] call ACM_GUI_fnc_retireMedicalMenuPFH;
};
private _menu = parsingNamespace; private _other = profileNamespace;
uiNamespace setVariable ["ace_medical_gui_menuDisplay", objNull];
uiNamespace setVariable ["ACME_medicalMenuRendererPFH", -1];
missionNamespace setVariable ["ace_medical_gui_menuPFH", -1];
'''


def execute(case):
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    code = (SETUP.replace('%PAUSE%', body('functions/fnc_pauseMedicalMenuPFH.sqf'))
            .replace('%RESUME%', body('functions/fnc_resumeMedicalMenuPFH.sqf'))
            .replace('%RETIRE%', body('functions/fnc_retireMedicalMenuPFH.sqf'))
            .replace('%CLOSE%', menu_close()))
    code += case + '\ndiag_log (if (_failed isEqualTo []) then {"B453-MENU-OK"} else {"B453-MENU-FAILED " + str _failed});\n'
    with tempfile.TemporaryDirectory(prefix='acme-sqf-test-') as folder:
        path = Path(folder) / 'case.sqf'
        path.write_text(code, encoding='utf-8')
        run = subprocess.run([vm, '--automated', '--suppress-welcome', '--no-execute-print', '--no-work-print', '--input-sqf', str(path)],
                             capture_output=True, text=True, timeout=120)
    out = run.stdout + run.stderr
    assert 'B453-MENU-OK' in out, out[-3000:]
    assert '[ERR]' not in out, out[-3000:]


def test_a_second_close_while_the_menu_is_back_leaves_no_watcher_behind():
    # the four-player sequence: the try gives up, the menu comes back, the screen's close function runs once more,
    # the menu is closed, and the player walks to the next casualty
    execute(r'''
        [_menu] call _menuOpen;
        [(call _frame) == 1 && {count _handlers == 1}, "an open menu is not driven by its renderer alone"] call _check;
        private _restored = call ACM_GUI_fnc_resumeMedicalMenuPFH;
        [!_restored && {count _handlers == 1}, "a watcher was added beside the live renderer"] call _check;
        [(call _frame) == 1, "the open menu is refreshed more than once a frame"] call _check;
        [_menu] call _menuClose;
        call _frame;
        [(call _frame) == 0 && {_handlers isEqualTo []}, "ACE's watcher still runs after the menu closed"] call _check;
        [(missionNamespace getVariable ["ace_medical_gui_menuPFH", 0]) == -1, "the global handle is not cleared"] call _check;
    ''')


def test_a_menu_left_open_under_a_procedure_screen_is_refreshed_again_and_its_close_ends_that():
    execute(r'''
        [_menu] call _menuOpen;
        call ACM_GUI_fnc_pauseMedicalMenuPFH;
        [(call _frame) == 0 && {_handlers isEqualTo []}, "the pause left a handler"] call _check;
        private _restored = call ACM_GUI_fnc_resumeMedicalMenuPFH;
        [_restored && {count _handlers == 1} && {(call _frame) == 1}, "the menu under the screen is not refreshed again"] call _check;
        private _id = missionNamespace getVariable ["ace_medical_gui_menuPFH", -1];
        [_id >= 0 && {(_menu getVariable ["ACME_medicalMenuPFH", -1]) == _id}, "the restored watcher is not recorded as this menu's own"] call _check;
        [!(call ACM_GUI_fnc_resumeMedicalMenuPFH) && {count _handlers == 1}, "a second call added a second watcher"] call _check;
        [_menu] call _menuClose;
        [(call _frame) == 0 && {_handlers isEqualTo []}, "the menu's close did not remove the restored watcher"] call _check;
    ''')


@pytest.mark.parametrize('after', ['objNull', '_other'])
def test_the_restored_watcher_ends_itself_when_its_menu_is_gone_or_replaced(after):
    # whatever closes the menu (ACE's own close function is in force in some load orders)
    execute(r'''
        [_menu] call _menuOpen;
        call ACM_GUI_fnc_pauseMedicalMenuPFH;
        call ACM_GUI_fnc_resumeMedicalMenuPFH;
        private _id = missionNamespace getVariable ["ace_medical_gui_menuPFH", -1];
        uiNamespace setVariable ["ace_medical_gui_menuDisplay", ''' + after + r'''];
        [(call _frame) == 0, "the watcher ran once more for a menu that is gone"] call _check;
        [_handlers isEqualTo [] && {(call _frame) == 0}, "the watcher did not end itself"] call _check;
        [(missionNamespace getVariable ["ace_medical_gui_menuPFH", 0]) == -1, "its global handle is still set"] call _check;
    ''')


def test_the_global_handle_of_a_newer_menu_is_left_alone():
    execute(r'''
        [_menu] call _menuOpen;
        call ACM_GUI_fnc_pauseMedicalMenuPFH;
        call ACM_GUI_fnc_resumeMedicalMenuPFH;
        uiNamespace setVariable ["ace_medical_gui_menuDisplay", _other];
        missionNamespace setVariable ["ace_medical_gui_menuPFH", 777];
        call _frame;
        [_handlers isEqualTo [] && {(missionNamespace getVariable ["ace_medical_gui_menuPFH", 0]) == 777}, "the newer menu's handle was cleared"] call _check;
    ''')


def test_nothing_is_restored_without_a_menu_or_with_a_live_handle():
    execute(r'''
        [!(call ACM_GUI_fnc_resumeMedicalMenuPFH) && {_handlers isEqualTo []}, "a watcher was added with no menu open"] call _check;
        uiNamespace setVariable ["ace_medical_gui_menuDisplay", _menu];
        missionNamespace setVariable ["ace_medical_gui_menuPFH", 55];
        [!(call ACM_GUI_fnc_resumeMedicalMenuPFH) && {_handlers isEqualTo []}, "a watcher was added beside a live handle"] call _check;
    ''')


def test_no_watcher_is_added_that_no_display_owns():
    text = (GUI / 'functions/fnc_resumeMedicalMenuPFH.sqf').read_text(encoding='utf-8')
    code = '\n'.join(line.split('//', 1)[0] for line in text[text.index('*/'):].splitlines())
    assert not re.search(r'\[\s*ace_medical_gui_fnc_menuPFH\s*,', code), "ACE's bare menuPFH is added again"
    assert '_display setVariable ["ACME_medicalMenuPFH", _pfh];' in code
    assert 'uiNamespace getVariable ["ACME_medicalMenuRendererPFH", -1]' in code
    # what the menu's close relies on (overrides/fnc_onMenuClose.sqf)
    close = (GUI / 'overrides/fnc_onMenuClose.sqf').read_text(encoding='utf-8')
    assert 'private _ownedPFH = _display getVariable ["ACME_medicalMenuPFH", -1];' in close
    assert '_ownedPFH == _currentPFH' in close
