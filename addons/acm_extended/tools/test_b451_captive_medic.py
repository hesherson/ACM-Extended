"""A medic in handcuffs, or with his hands up, treats nobody (ACE captives): not in an open window either."""
from pathlib import Path
import re

import pytest

import test_b451_windows_close as w
from test_menu_death_lifecycle import adapt, execute, read

ADDONS = Path(__file__).resolve().parents[2]
STATES = ["", '_medic setVariable ["ace_captives_isHandcuffed", true];', '_medic setVariable ["ace_captives_isSurrendering", true];']


def plain(text):
    """The macros of the core and circulation scripts, written out."""
    text = re.sub(r"QACEGVAR\((\w+),(\w+)\)", r'"ace_\1_\2"', text)
    text = re.sub(r"ACEGVAR\((\w+),(\w+)\)", r"ace_\1_\2", text)
    return re.sub(r"ACEFUNC\((\w+),(\w+)\)", r"ace_\1_fnc_\2", text)


def zeus(text):
    return text.replace("isNull findDisplay 312", "!_zeus")


def source(path):
    return (ADDONS / path).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("in_zeus", [False, True])       # (a captured player who opens Zeus treats from there)
def test_every_window_on_a_casualty_closes(state, in_zeus):
    execute(w.setup() + state + f"private _want = {str(in_zeus or not state).lower()}; _zeus = {str(in_zeus).lower()};" + r"""
        [([_medic, _patient, objNull] call ACME_fnc_windowContact) isEqualTo _want, "wrong"] call _check;
        [_told isEqualTo [], "told"] call _check;
    """)


@pytest.mark.parametrize("state", STATES)
def test_the_iv_screen_closes(state):
    code = read("ivInteractionValid").replace("local _medic", "true").replace("alive _medic", "true")
    execute(w.setup() + state + f"private _want = {str(not state).lower()};" + r"""
        uiNamespace setVariable ["ACME_IV_Medic", _medic]; uiNamespace setVariable ["ACME_IV_Patient", _patient];
        ACME_fnc_controlledProvider = {_medic}; ACME_fnc_patientInteractionDistance = {2};
        private _got = [] call {""" + adapt(code) + r"""};
        [_got isEqualTo _want, "wrong " + str _got] call _check;
    """)


@pytest.mark.parametrize("state", STATES)
def test_the_medical_menu_does_not_come_back(state):
    code = read("reopenMedicalMenu")
    code = code.replace('["_patient", objNull, [objNull]]', '["_patient", objNull]').replace('["_provider", objNull, [objNull]]', '["_provider", objNull]')
    code = code.replace("!hasInterface", "false").replace("!local _provider", "false").replace("!alive _provider", "false")
    code = zeus(code).replace("+allDisplays", "[]").replace("allDisplays", "[]").replace("dialog ||", "false ||")
    execute(w.setup() + state + f"private _want = {0 if state else 1};" + r"""
        private _opened = 0; ACME_fnc_controlledProvider = {_medic};
        ace_medical_gui_fnc_openMenu = {_opened = _opened + 1;}; ace_medical_gui_fnc_canOpenMenu = {true};
        CBA_fnc_waitAndExecute = {(_this select 1) call (_this select 0);};
        [_patient, "airway"] call {""" + adapt(code) + r"""};
        [_opened == _want, "opened " + str _opened] call _check;
    """)


@pytest.mark.parametrize("state", STATES)
def test_nor_by_the_event_every_hold_ends_with(state):
    body = source("core/XEH_postInit.sqf").split("[QGVAR(openMedicalMenu), {", 1)[1].split("}] call CBA_fnc_addEventHandler;", 1)[0]
    execute(w.setup() + state + f"private _want = {0 if state else 1};" + r"""
        private _opened = 0; ACME_fnc_controlledProvider = {_medic}; CBA_missionTime = 1000;
        ace_medical_gui_fnc_openMenu = {_opened = _opened + 1;};
        CBA_fnc_execNextFrame = {(_this select 1) call (_this select 0);};
        [_patient] call {""" + adapt(zeus(plain(body))) + r"""};
        [_opened == _want, "opened " + str _opened] call _check;
    """)


@pytest.mark.parametrize("path,names", [
    ("acm_extended/functions/fn_reopenTransfusion.sqf", "_medic"), ("acm_extended/functions/fn_ventPanelContext.sqf", "_provider"),
    ("acm_extended/functions/fn_beginStethoscopeAction.sqf", "_medic"), ("acm_extended/functions/fn_respirationTick.sqf", "_medic"),
    ("circulation/functions/fnc_openTransfusionMenu.sqf", "_medic"), ("circulation/functions/fnc_feelPulse.sqf", "_medic"),
    ("circulation/functions/fnc_beginCPR.sqf", "_medic"), ("core/functions/fnc_beginContinuousAction.sqf", "_medic"),
])
def test_the_windows_and_holds_with_a_test_of_their_own(path, names):
    text = plain(source(path))
    for mark in ("isHandcuffed", "isSurrendering"):
        assert re.search(names + r' getVariable \["ace_captives_' + mark + r'",\s*false\]', text), (path, mark)
    if "beginCPR" in path:
        assert text.count("ace_captives_isHandcuffed") == 2      # as it starts, and while it runs


def test_the_roller_clamp_ends_like_every_other_window():
    text = source("acm_extended/functions/fn_registerClampDragRuntime.sqf")
    asked = text.index("call ACME_fnc_windowContact) exitWith {_display closeDisplay 2;};")
    assert text.index("if (isNull _display) exitWith {};") < asked < text.index("call ACME_fnc_onClampLoad;")
    assert '"ACME_RollerClamp_Return", []]) param [1, objNull]' in text
    for opener in ("fn_openRollerClamp.sqf", "fn_queueInfusionClamp.sqf"):
        assert re.search(r'"ACME_RollerClamp_Return", \[(_m|ACE_player), (_p|_patient), ', source("acm_extended/functions/" + opener)), opener


@pytest.mark.parametrize("dialog_,closed,medic,far,gone,want", [
    (1, 0, 0, 1, 0, '["Closed: the casualty is out of reach."]'), (1, 0, 0, 1, 1, '["Closed: the casualty is gone."]'),
    (1, 1, 0, 1, 0, "[]"),      # he closed it himself
    (1, 0, 1, 1, 0, "[]"),      # he is down, or in handcuffs
    (0, 0, 0, 1, 0, "[]"),      # a hold without a window
    (1, 0, 0, 0, 0, "[]"),
])
def test_a_medic_is_told_why_the_window_closed(dialog_, closed, medic, far, gone, want):
    text = plain(source("core/functions/fnc_beginContinuousAction.sqf"))
    hint = text[text.index("if (_isDialog && {_startupComplete} && {!_dialogCondition}"):text.index("[_medic, _patient, _bodyPart, _extraArgs, _notInVehicle] call _onCancel;")]
    yes = lambda v: "true" if v else "false"
    execute(w.setup() + f"private _isDialog={yes(dialog_)};private _startupComplete=true;private _dialogCondition={yes(closed)};private _medicCondition={yes(medic)};"
            f"private _identityChanged=false;private _vehicleCondition={yes(far)};private _patientCondition={yes(gone)};" + hint + f"""
        [_told isEqualTo {want}, "told " + str _told] call _check;""")


def test_no_way_out_of_the_pose_is_played_for_a_captive():
    stop = source("acm_extended/functions/fn_treatmentPoseStop.sqf")
    mark = stop.index('{_medic getVariable ["ace_captives_isSurrendering", false]}) then {_handoff = true;};')
    assert stop.index("_epoch != _currentEpoch}) exitWith {};") < mark < stop.index("&& {!_handoff} && {local _medic}")
    sequence = source("acm_extended/functions/fn_headElevMedicSeq.sqf").split("_mode = toLowerANSI _mode;", 1)[0]
    assert 'ace_captives_isHandcuffed", false]}' in sequence and 'ace_captives_isSurrendering", false]}) exitWith {};' in sequence
