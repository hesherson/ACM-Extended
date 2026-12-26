"""v1.4.1.2: windows a medic has open on a casualty end when the casualty is out of reach.

The laryngoscopy and suction screen, the chest seal screen, the monitor, the casualty card and the blood fridge list
stayed open when the casualty (or the fridge) was deleted, carried off or driven away; an intubation could be finished
from any distance. They now ask one rule, ACME_fnc_windowContact, in the tick each already runs.

The rule runs from source in SQF-VM together with the mod's own distance and contact functions; vehicles, positions and
displays are fixtures. The window code around it runs from source as well, up to its own close command.
"""
import re
from pathlib import Path

import pytest

import test_b291_cards as cards
from test_b282_medical_contact import setup as contact_setup
from test_menu_death_lifecycle import adapt, execute, read

ROOT = Path(__file__).resolve().parents[3]


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


def rule():
    code = read("windowContact").replace("objNull, [objNull]", "objNull, [profileNamespace]")
    code = code.replace('["_display", displayNull, [displayNull]]', '["_display", objNull]')
    # The display is a fixture: what the rule keeps on it lives in plain variables.
    code = re.sub(r'_display getVariable \["(\w+)", [^\]]*\]?\]', r"_kept_\1", code)
    code = re.sub(r'_display setVariable \["(\w+)", (\w+)\]', r"_kept_\1 = \2", code)
    code = code.replace("objectParent _target", '(_target getVariable ["fixtureParent", objNull])')
    code = code.replace("objectParent _medic", '(_medic getVariable ["fixtureParent", objNull])')
    code = code.replace("!isNull _seat", "!(_seat isEqualTo objNull)").replace("(attachedTo _target)", '(_target getVariable ["fixtureAttachedTo", objNull])')
    code = code.replace("!isNull findDisplay 312", "_zeus").replace("isNull findDisplay 312", "!_zeus")
    code = code.replace("isNull _vehicle", "(_vehicle isEqualTo objNull)").replace("isNull _openedIn", "(_openedIn isEqualTo objNull)")
    code = code.replace("alive _medic", "_alive")
    return "ACME_fnc_windowContact={" + adapt(code) + "};"


def setup():
    """The medic stands on foot 2 m from a casualty on the ground; nothing is loaded, ACE's distance is 3 m."""
    return contact_setup() + rule() + r"""
        private _zeus = false; private _told = [];
        private _kept_ACME_windowOpened = []; private _kept_ACME_windowLost = false;
        private _truck = parsingNamespace; _truck setVariable ["isAir", false];
        CBA_fnc_execNextFrame = {(_this select 1) call (_this select 0);};
        ace_common_fnc_displayTextStructured = {_told pushBack (_this select 0);};
        private _at = {_patient setVariable ["fixturePosition", [_this, 0, 0]];};
        private _in = {params ["_who", "_what"]; _who setVariable ["fixtureParent", _what];};
        private _keeps = {[[_medic, _patient, objNull] call ACME_fnc_windowContact, _this] call _check;};
        private _ends = {[!([_medic, _patient, objNull] call ACME_fnc_windowContact), _this] call _check;};
        _medic setVariable ["fixturePosition", [0, 0, 0]];
        _medic setVariable ["ACE_isUnconscious", false];
        2 call _at;
        ACME_fnc_flightSupport = {[]};
    """


# --- the rule ------------------------------------------------------------------------------------------------

def test_a_casualty_carried_off_ends_the_window_with_one_hint():
    execute(setup() + r"""
        "closed beside him" call _keeps;
        4.9 call _at; "no room over the opening distance" call _keeps;
        5.1 call _at; "still open on a casualty carried off" call _ends;
        "open again on the next tick" call _ends;
        [_told isEqualTo ["Closed: the casualty is out of reach."], "told " + str _told] call _check;
    """)


def test_a_deleted_casualty_ends_the_window():
    execute(setup() + r"""
        "closed beside him" call _keeps;
        [!([_medic, objNull, objNull] call ACME_fnc_windowContact), "still open on a deleted casualty"] call _check;
        [_told isEqualTo ["Closed: the casualty is gone."], "told " + str _told] call _check;
    """)


def test_the_distance_follows_the_servers_interaction_distance():
    execute(setup() + r"""
        missionNamespace setVariable ["ace_medical_gui_maxDistance", 4];
        5.9 call _at; "server setting ignored" call _keeps;
        6.1 call _at; "no limit" call _ends;
    """)


def test_riding_in_one_vehicle_keeps_the_window_whatever_the_seats():
    execute(setup() + r"""
        [_medic, _truck] call _in; [_patient, _truck] call _in;
        12 call _at; "lost in the same vehicle" call _keeps;
        [_told isEqualTo [], "told although nothing closed"] call _check;
    """)


def test_both_loaded_into_the_same_vehicle_while_it_is_open():
    execute(setup() + r"""
        "closed beside him" call _keeps;
        [_medic, _truck] call _in; [_patient, _truck] call _in; 9 call _at;
        "lost when both were loaded" call _keeps;
    """)


def test_a_casualty_loaded_into_a_vehicle_beside_the_medic_ends_the_window():
    execute(setup() + r"""
        "closed beside him" call _keeps;
        [_patient, _truck] call _in; "still open on a loaded casualty" call _ends;
    """)


def test_a_medic_put_into_a_vehicle_loses_the_window_on_somebody_outside_it():
    """(pulled into a car 4 m away he finished a thoracostomy from its seat, 2026-12-24)"""
    execute(setup() + r"""
        "closed beside him" call _keeps;
        [_medic, _truck] call _in; "still open from the seat of a car" call _ends;
        [_told isEqualTo ["Closed: the casualty is out of reach."], "told " + str _told] call _check;
    """)


def test_a_medic_put_into_the_vehicle_whose_floor_the_litter_stands_on_keeps_it():
    execute(setup() + r"""
        _patient setVariable ["fixtureAttachedTo", _truck];
        "closed beside him" call _keeps;
        [_medic, _truck] call _in; "lost beside the litter on its floor" call _keeps;
    """)


def test_a_window_opened_on_a_seated_casualty_from_outside_stays_until_he_is_driven_off():
    # The medical menu opens on a casualty in a vehicle from beside it, so the window must not end at once.
    execute(setup() + r"""
        [_patient, _truck] call _in;
        "ended although he sat there when it was opened" call _keeps;
        5.1 call _at; "still open on a casualty driven away" call _ends;
    """)


def test_a_monitor_opened_from_a_vehicles_patient_list_farther_off():
    execute(setup() + r"""
        [_patient, _truck] call _in; 7 call _at;
        "ended where the vehicle's list had just opened it" call _keeps;
        8.9 call _at; "no room over the opening distance" call _keeps;
        9.1 call _at; "still open on a casualty driven away" call _ends;
    """)


def test_a_medic_riding_beside_a_litter_fixed_in_a_ground_vehicle_keeps_the_window():
    execute(setup() + r"""
        [_medic, _truck] call _in; _patient setVariable ["fixtureAttachedTo", _truck];
        3 call _at; "lost beside the litter he rides with" call _keeps;
    """)


def test_a_hoisted_litter_next_to_the_medic_in_the_aircraft_keeps_the_window():
    execute(setup() + r"""
        [_medic, _air] call _in; _patient setVariable ["fixtureAttachedTo", _air];
        4 call _at; "lost beside the hoisted litter" call _keeps;
        20 call _at; "still open on a litter hanging far below" call _ends;
    """)


def test_zeus_keeps_a_window_at_any_distance_but_not_on_a_deleted_casualty():
    execute(setup() + r"""
        _zeus = true; 900 call _at; "closed for Zeus" call _keeps;
        [!([_medic, objNull, objNull] call ACME_fnc_windowContact), "open on a deleted casualty"] call _check;
    """)


@pytest.mark.parametrize("state", ["_alive = false;", '_medic setVariable ["ACE_isUnconscious", true];'])
def test_a_medic_who_goes_down_loses_the_window_without_a_hint(state):
    execute(setup() + state + r"""
        "still open for a medic who is down" call _ends;
        [_told isEqualTo [], "told a medic who is down"] call _check;
    """)


def test_the_fridge_has_its_own_opening_distance_and_name():
    execute(setup() + r"""
        5.9 call _at;
        [[_medic, _patient, objNull, 4, "fridge"] call ACME_fnc_windowContact, "closed within reach of the fridge"] call _check;
        6.1 call _at;
        [!([_medic, _patient, objNull, 4, "fridge"] call ACME_fnc_windowContact), "still open away from the fridge"] call _check;
        [_told isEqualTo ["Closed: the fridge is out of reach."], "told " + str _told] call _check;
    """)


# --- the windows that ask it ---------------------------------------------------------------------------------

FAKE = r"""
    private _reached = false; private _closed = []; private _asked = [];
    private _window = parsingNamespace;
    ACME_fnc_windowContact = {_asked pushBack _this; _contact};
    ACME_fnc_minigameClose = {_closed pushBack (_this select 0);};
"""


def head(code, end):
    """The start of a window's tick, down to its first line of ordinary work."""
    assert code.count(end) == 1, end
    code = code[:code.index(end)] + "_reached = true;"
    if "_acmeNVArgs call {" in code:
        code += "\n};"
    return re.sub(r"_(display|dlg) closeDisplay (\d)", r"_closed pushBack \2", code)


@pytest.mark.parametrize("contact", [True, False])
def test_laryngoscopy_and_suction(contact):
    code = adapt(head(read("laryngoTick"), "// clamped."))
    execute(FAKE + f"private _contact = {str(contact).lower()};" + r"""
        uiNamespace setVariable ["ACME_laryngo_dlg", _window];
        uiNamespace setVariable ["ACME_laryngo_medic", _medic];
        uiNamespace setVariable ["ACME_laryngo_patient", _patient];
        [] call {""" + code + r"""};
        [_asked isEqualTo [[_medic, _patient, _window]], "asked about someone else"] call _check;
        [_reached isEqualTo _contact, "tick went on without the casualty, or stopped with him"] call _check;
        [_closed isEqualTo ([[87800], []] select _contact), "closed " + str _closed] call _check;
    """)


def test_a_failed_attempt_on_screen_does_not_hold_the_window_open():
    # For 0.7 s after a failed attempt the tick stops early; the reach is looked at before that.
    code = read("laryngoTick")
    assert code.index("ACME_fnc_windowContact") < code.index('"ACME_laryngo_done"')


@pytest.mark.parametrize("contact", [True, False])
def test_chest_seal(contact):
    code = head(read("chestSealTick"), "if (isNull _medic ||")
    execute(FAKE + f"private _contact = {str(contact).lower()};" + r"""
        uiNamespace setVariable ["ACME_CS_DLG", _window];
        uiNamespace setVariable ["ACME_CS_PFH", 4];
        uiNamespace setVariable ["ACME_CS_Medic", _medic];
        uiNamespace setVariable ["ACME_CS_Patient", _patient];
        [[_window], 4] call {""" + adapt(code) + r"""};
        [_asked isEqualTo [[_medic, _patient, _window]], "asked about someone else"] call _check;
        [_reached isEqualTo _contact, "tick went on without the casualty, or stopped with him"] call _check;
        [_closed isEqualTo ([[2], []] select _contact), "closed " + str _closed] call _check;
    """)


def monitor_check():
    code = text("addons/circulation/functions/fnc_displayAEDMonitor.sqf")
    # From the start of the handler: nothing may be read from the casualty before the check, he may be deleted.
    start = code.index("    private _dlg = (uiNamespace getVariable [QGVAR(AEDMonitor_DLG),displayNull]);")
    code = adapt(head(code[start:], "    private _padsState = [_patient, \"\", 1]"), "circulation")
    return code.replace("isNull _dlg", "(_dlg isEqualTo objNull)")


@pytest.mark.parametrize("contact,shown,ends", [
    (True, "_patient", False), (False, "_patient", True),
    # the handler of an earlier casualty still runs while another casualty's monitor is on screen
    (False, "missionNamespace", False)])
def test_monitor(contact, shown, ends):
    execute(FAKE + f"private _contact = {str(contact).lower()}; private _ends = {str(ends).lower()};"
            f"ACM_circulation_AED_Monitor_Target = {shown};" + r"""
        ACM_circulation_AED_Monitor_Medic = _medic; ACM_circulation_AED_ReOpenMenu = true;
        uiNamespace setVariable ["ACM_circulation_AEDMonitor_DLG", _window];
        [] call {""" + monitor_check() + r"""};
        [_reached isEqualTo !_ends, "monitor went on without the casualty, or stopped with him"] call _check;
        [_closed isEqualTo ([[], [2]] select _ends), "closed " + str _closed] call _check;
        [ACM_circulation_AED_ReOpenMenu isEqualTo !_ends, "medical menu asked for on a casualty out of reach"] call _check;
    """)


def test_a_monitor_already_closed_goes_on_to_its_own_cleanup():
    execute(FAKE + r"""private _contact = false;
        ACM_circulation_AED_Monitor_Target = _patient; ACM_circulation_AED_Monitor_Medic = objNull;
        ACM_circulation_AED_ReOpenMenu = true;
        uiNamespace setVariable ["ACM_circulation_AEDMonitor_DLG", objNull];
        [] call {""" + monitor_check() + r"""};
        [_reached && {_asked isEqualTo []} && {_closed isEqualTo []}, "handler of a closed monitor never ends"] call _check;
        [ACM_circulation_AED_ReOpenMenu, "medical menu lost after a normal close"] call _check;
    """)


def test_the_card_saves_what_was_written_when_the_casualty_is_carried_off():
    load = cards.source("onLoad")
    cut = load.index("private _draft = _context select 6;")
    execute(cards.setup() + load[:cut] + "};" + FAKE + r"""
        private _contact = true;
        ACE_player = _medic;
        [_display, 1] call DD1380_card_fnc_onLoad;
        [count _handlers == 1, "no look at the casualty"] call _check;
        private _look = {[(_handlers select 0) select 1, 0] call ((_handlers select 0) select 0);};
        _display setVariable ["fixtureText", createHashMapFromArray [[1107, "Unit A"]]];
        call _look;
        [_closed isEqualTo [] && {_events isEqualTo []}, "form closed beside the casualty"] call _check;
        _contact = false; call _look;
        [(_asked select 1) isEqualTo [_medic, _patient, _display], "asked about someone else"] call _check;
        [count _closed == 1, "form still open"] call _check;
        private _saves = _events select {(_x select 0) isEqualTo "LNX_DD1380_Save"};
        [count _saves == 1 && {((((_saves select 0) select 1) select 5) select 2) get 1107 == "Unit A"}, "entries lost"] call _check;
    """)


@pytest.mark.parametrize("metres,saved", [(5.6, True), (6.5, True), (9, True), (13, False)])
def test_the_casualtys_machine_still_takes_the_entries_when_he_has_moved_on(metres, saved):
    # The form closes at about 5 m as the medic sees it. On a dedicated server the casualty is farther on by the time the
    # save reaches his machine; at the old limit of 6 m the entries were lost.
    execute(cards.setup() + f"_distance = {metres}; private _saved = {str(saved).lower()};" + r"""
        (_data select 2) set [1107, "Unit A"];
        _packet call DD1380_card_fnc_receiveData;
        [(_patient getVariable ["DD1380_Revision", 0]) == ([0, 1] select _saved), "saved: " + str !_saved] call _check;
    """)


def test_the_blood_fridge_list_closes_and_its_check_ends_with_it():
    code = read("bloodFridgeContents")
    code = code[code.index("[{\n"):].replace("_display closeDisplay 2", "_closed pushBack 2")
    execute(FAKE + r"""
        private _contact = true; private _anchor = _patient;
        uiNamespace setVariable ["ACME_bfc_dlg", _window];
        """ + adapt(code) + r"""
        private _look = {[_this, 0] call ((_handlers select 0) select 0);};
        private _args = (_handlers select 0) select 1;
        _args call _look;
        [_closed isEqualTo [], "closed at the fridge"] call _check;
        _contact = false; _args call _look;
        [_closed isEqualTo [2], "still open"] call _check;
        [(_asked select 1) isEqualTo [_medic, _patient, _window, 4, "fridge"], "asked about something else"] call _check;
        [objNull, _medic, _anchor] call _look;
        [!((_handlers select 0) select 2) && {count _asked == 2}, "check outlives the window"] call _check;
    """)


# --- wiring --------------------------------------------------------------------------------------------------

def test_the_rule_is_registered_once_and_every_window_unloads_into_its_own_close():
    config = text("addons/acm_extended/config.cpp")
    assert len(re.findall(r"class windowContact \{\};", config)) == 1
    for dialog, close in (("ACME_Laryngoscopy_Dialog", "ACME_fnc_laryngoClose"), ("ACME_ChestSeal_Dialog", "ACME_fnc_chestSealClose")):
        body = config[config.index(f"class {dialog} {{"):][:600]
        assert re.search(r'onUnload = "[^"]*' + close, body), dialog


def test_the_narc_box_already_ends_with_its_casualty():
    # Opened for a casualty it is one of ACM's continuous actions on him, which end on a deleted casualty and on lost
    # contact and close the box; the box's own unload saves a mixed syringe. It needs no second rule.
    draw = text("addons/circulation/functions/fnc_Syringe_Draw.sqf")
    assert re.search(r"findDisplay IDC_SYRINGEDRAW\) then \{\s*closeDialog 0;", draw)
    assert "IDC_SYRINGEDRAW] call EFUNC(core,beginContinuousAction);" in draw
    assert "if (_infusion) then {objNull} else {_patient}" in read("skOpenDraw")
    core = text("addons/core/functions/fnc_beginContinuousAction.sqf")
    assert "private _patientCondition = (isNull _patient);" in core
    assert "!([_medic,_patient] call ACME_fnc_patientInteractionContact)" in core


# ---- the manikin's panel and a cooler box in the world ------------------------------------------------------------

@pytest.mark.parametrize("gone,since,now,closes", [(False, -1, 100, 0), (True, -1, 100, 0), (True, 97, 100, 0), (True, 94, 100, 1)])
def test_the_manikin_panel_closes_when_the_manikin_was_deleted(gone, since, now, closes):
    code = read("megacodePanelTick")
    code = code[code.index("if (isNull _dummy) exitWith {"):code.index("// Keep the LifePak generator")]
    code = (code.replace("isNull _dummy", str(gone).lower()).replace("diag_tickTime", "_now")
                .replace("_display closeDisplay 2", "_closed = _closed + 1").replace("ACE_player", "0"))
    execute(f"""
        private _closed = 0; private _now = {now}; private _display = missionNamespace;
        ace_common_fnc_displayTextStructured = {{}};
        _display setVariable ["ACME_MC_goneAt", {since}];
        call {{ {code} }};
        [_closed == {closes}, "closed " + str _closed] call _check;
        private _want = if ({str(gone).lower()}) then {{if ({since} < 0) then {{{now}}} else {{{since}}}}} else {{-1}};
        [(_display getVariable "ACME_MC_goneAt") == _want, "remembers " + str (_display getVariable "ACME_MC_goneAt")] call _check;
    """)


def test_a_cooler_box_deleted_in_the_world_closes_its_window():
    tick = (ROOT / "addons/acme_equipment/functions/fn_equipmentCoolerVisualTick.sqf").read_text(encoding="utf-8")
    opened = (ROOT / "addons/acme_equipment/functions/fn_equipmentCoolerOpen.sqf").read_text(encoding="utf-8")
    assert 'setVariable ["ACME_CLR_World",true]' in opened
    # a carried cooler uses the same window without a box: only the mark of a box in the world closes it
    assert '{_window getVariable ["ACME_CLR_World",false]}' in tick
    assert "ACME_CLR_World" not in read("coolerOpenDialog")
