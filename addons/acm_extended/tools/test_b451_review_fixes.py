"""v1.4.1.2 (B451): what the last reading of the changed code and the last runs on a server found, 2026-12-25.

The mod's own code runs here in SQF-VM; units are namespaces, engine commands and CBA's timers are stand-ins.
"""
import re

import pytest

import test_historical_chest_workspace as workspace
import test_chestseal_preparation_progress as prep
import test_historical_vial_execution as vials
from test_menu_death_lifecycle import ROOT, adapt, execute
from test_second_search_20261224 import between, source

PARKED = '_actualSide="front"; _patient setVariable ["ACE_isUnconscious",true]; _patient setVariable ["ACME_chestAccess_vestLoadout",["Vest_A",[]]];'
RETURN = '[_patient,false,objNull,"access"] call ACME_fnc_chestAccessVestRestore;'


def counted_facing(setup):
    """The same functions, with every sending of the side he lies on written down."""
    line = '_patient setVariable ["ACME_CS_facing","front"];'
    assert setup.count(line) >= 1
    return "private _sent = 0;" + setup.replace(line, "_sent = _sent + 1; " + line)


def watcher():
    """The handler that looks after a parked carrier, as ACME_fnc_chestAccessVestAcquire starts it."""
    code = workspace.code("chestAccessVestAcquire", server_clock="_serverClock")
    body = between(code, "private _pfh = [{", "}, 0.20, [_p,_ctx,_savedVar,_pfhVar]]")
    return "private _watch = {" + body + '}; private _tick = {[[_patient,"access","ACME_chestAccess_vestLoadout","ACME_chestAccess_vestPFH"],7] call _watch};'


# ---------------------------------------------------------------- the carrier's return while somebody bags him

def test_one_wait_for_each_casualty_however_often_it_is_asked():
    """Five times a second the watcher asked, and each question left a wait of 15 minutes behind: 1,500 after five minutes."""
    execute(workspace.setup() + PARKED + f"""
        private _bagged = true; ACM_core_fnc_bvmActive = {{_bagged}};
        for "_i" from 1 to 50 do {{CBA_missionTime = 10 + _i * 0.2; {RETURN}}};
        [count _waits == 1, "waits after 50 questions: " + str count _waits] call _check;
        [_vest == "", "put back on while he is bagged"] call _check;
        // a new kit (a respawn, a full heal) does not lean on the wait of the old one
        _patient setVariable ["ACME_equipmentKitEpoch", 1]; {RETURN} {RETURN}
        [count _waits == 2, "the new kit has no wait of its own: " + str count _waits] call _check;
        // and a wait that ran out is followed by a new one
        CBA_missionTime = 1000; {RETURN} {RETURN}
        [count _waits == 3, "no new wait after the old one ran out: " + str count _waits] call _check;
        // the bagging ends: he gets it back, and the next care starts from nothing
        _bagged = false; private _last = _waits select 2; _waits = []; [_last] call _deliver; call _drain;
        [_vest == "Vest_A", "the carrier did not come back"] call _check;
        _bagged = true; _vest = ""; _patient setVariable ["ACME_chestAccess_vestLoadout", ["Vest_A", []]]; {RETURN}
        [count _waits == 1, "the next care has no wait"] call _check;
    """)


def test_the_watcher_leaves_one_wait_behind_too():
    execute(workspace.setup() + PARKED + watcher() + """
        private _serverClock = 1000; ACM_core_fnc_bvmActive = {true};
        for "_i" from 1 to 200 do {CBA_missionTime = 10 + _i * 0.2; call _tick;};
        [count _waits == 1, "waits after 40 seconds: " + str count _waits] call _check;
    """)


def test_an_undressed_casualty_costs_no_messages():
    """Strapped down while his carrier was off, he cannot get it back: the same value went out five times a second."""
    execute(counted_facing(workspace.setup()) + PARKED + watcher() + f"""
        private _serverClock = 1000; _patient setVariable ["acme_sked_gear", [["his"], ["kit"]]];
        for "_i" from 1 to 50 do {{CBA_missionTime = 10 + _i * 0.2; call _tick;}};
        [_sent == 0, "sent by the watcher: " + str _sent] call _check;
        for "_i" from 1 to 5 do {{{RETURN}}};   // asked by hand: only the change is sent
        [_sent == 1, "sent when asked: " + str _sent] call _check;
        [_vest == "", "two carriers"] call _check;
        // dressed again: the watcher goes on
        _patient setVariable ["acme_sked_gear", []]; call _tick; call _drain;
        [_vest == "Vest_A", "not put back on after he was dressed"] call _check;
    """)


@pytest.mark.parametrize("context,ready", [("access", "ACME_chestAccess_readyServer"), ("chestseal", "ACME_CS_vestReadyServer")])
def test_the_chest_of_an_undressed_casualty_in_a_seat_is_free(context, ready):
    """The chest seal window and a thoracostomy waited for a carrier that could not go back on, and gave up."""
    record = "ACME_CS_vestLoadout" if context == "chestseal" else "ACME_chestAccess_vestLoadout"
    execute(prep.setup() + prep.function("chestAccessVestAcquire") + f"""
        _parent = missionNamespace; _patient setVariable ["{record}", ["Vest_A", []]]; _patient setVariable ["acme_sked_gear", [["his"], ["kit"]]];
        _patient setVariable ["ACME_CS_PreparationToken", "viewer"]; _patient setVariable ["ACME_CS_ProcedureTokens", ["viewer"]];
        _patient setVariable ["{ready}", -1];
        [_patient, _medic, "{context}", false] call ACME_fnc_chestAccessVestAcquire;
        [(_patient getVariable ["{ready}", -1]) == 1000, "nobody says that the chest is free"] call _check;
        [_vest == "" && {{(_patient getVariable "{record}") isEqualTo ["Vest_A", []]}}, "his carrier was lost or put on"] call _check;
        // dressed: the old carrier goes back on first, as before
        _patient setVariable ["acme_sked_gear", []]; _patient setVariable ["{ready}", -1];
        [_patient, _medic, "{context}", false] call ACME_fnc_chestAccessVestAcquire;
        [_vest == "Vest_A" && {{(_patient getVariable ["{ready}", -1]) >= 0}}, "worn " + _vest] call _check;
    """)


# ---------------------------------------------------------------- vials of a casualty on the cabin floor

@pytest.mark.parametrize("plain,measured,accepted", [(9, 2, "true"), (2, 2, "true"), (9, 9, "false"), (5, 5, "true")])
def test_the_vials_are_lent_by_the_measure_of_the_medics_own_machine(plain, measured, accepted):
    execute(vials.setup() + f"""
        _distance = {plain}; ACME_fnc_patientInteractionDistance = {{{measured}}};
        [_patient, _medic, "claim", "his"] call ACME_fnc_vialLeaseCommit;
        [(!isNil {{_patient getVariable "ACME_vialLease"}}) isEqualTo {accepted}, "lent: " + str (!isNil {{_patient getVariable "ACME_vialLease"}})] call _check;
    """)


# ---------------------------------------------------------------- the vomiting that was drawn

def airway(effect):
    text = source("airway/functions/fnc_handleAirway.sqf")
    code = adapt(text[text.index("if (GVAR(airwayObstructionVomitChance) > 0 &&"):], "airway").replace("(GET_BODYPART_DAMAGE(_patient) select 0)", "0")
    return f"""
        ACM_airway_airwayObstructionVomitChance = 1; private _effect = {effect}; private _drawn = 0; private _clocks = []; private _started = 0;
        private _epoch = 1; private _airwayReflexDelay = 20;
        ACME_fnc_clinicalEpoch = {{1}}; ACM_circulation_fnc_getNauseaMedicationEffects = {{_drawn = _drawn + 1; _effect}};
        CBA_fnc_waitAndExecute = {{_clocks pushBack _this}};
        // (the worker takes the mark away when it starts)
        CBA_fnc_targetEvent = {{_started = _started + 1; _patient setVariable ["ACME_vomitPending", false];}};
        private _takesOver = {{ {code} }};
        private _ring = {{((_clocks select _this) select 1) call ((_clocks select _this) select 0)}};
    """


def test_the_next_machine_keeps_the_clock_of_a_drawn_vomiting():
    """The clock ran only on the machine that had drawn it. It left the game, and he never vomited."""
    execute(airway(5) + """
        call _takesOver; call _takesOver;
        [_drawn == 1 && {count _clocks == 2}, format ["drawn %1, clocks %2", _drawn, count _clocks]] call _check;
        // the first machine is gone: only the clock of the second one rings
        1 call _ring; [_started == 1, "started " + str _started] call _check;
        // had the first one stayed, its clock ends without a second one
        0 call _ring; [_started == 1, "started twice"] call _check;
        call _takesOver; [_drawn == 1 && {count _clocks == 2}, "again after it began"] call _check;
    """)


def test_a_casualty_who_was_spared_stays_spared():
    execute(airway(-5) + """
        call _takesOver; _effect = 5; call _takesOver;
        [_drawn == 1 && {count _clocks == 0}, format ["drawn %1, clocks %2", _drawn, count _clocks]] call _check;
    """)


def test_the_mark_goes_when_it_begins_and_with_every_reset():
    worker = source("airway/functions/fnc_handleAirwayObstruction_Vomit.sqf")
    cleared = worker.index('_patient setVariable ["ACME_vomitPending", nil, true]')
    assert worker.index('ACME_clinicalRestoring') < cleared < worker.index('"ACM_airway_AirwayObstructionVomit_Count", 0]) < 1')
    assert '["ACME_vomitPending", nil, true]' in source("airway/functions/fnc_resetVariables.sqf")
    assert '["ACME_vomitPending", "", true]' in source("acm_extended/functions/fn_clinicalFields.sqf")


@pytest.mark.parametrize("pending,epoch_later,starts", [("true", 1, 1), ("false", 1, 0), ("true", 2, 0)])
def test_a_drawn_vomiting_outlives_saving(pending, epoch_later, starts):
    text = source("core/overrides/fnc_deserializeState.sqf")
    code = adapt(between(text, "// drawn before he was saved and still to come (ACM_airway_fnc_handleAirway): its clock starts again\n", "    };\n};\n\n// Breathing"))
    execute(f"""
        private _unit = _patient; private _clocks = []; private _started = 0; private _now = 1; ACME_fnc_clinicalEpoch = {{_now}};
        CBA_fnc_waitAndExecute = {{_clocks pushBack _this}}; CBA_fnc_targetEvent = {{_started = _started + 1}};
        _unit setVariable ["ACME_vomitPending", {pending}];
        {code}
        [count _clocks == ([0, 1] select {pending}), "clocks " + str count _clocks] call _check;
        _now = {epoch_later}; {{(_x select 1) call (_x select 0)}} forEach _clocks;
        [_started == {starts}, "started " + str _started] call _check;
    """)


# ---------------------------------------------------------------- a server without the litter addon

def test_the_reinforcement_gets_its_kit_without_the_litter_addon():
    """The version check lets a server leave acme_sked_ace out. The reinforcement then came with the gear of its class."""
    code = between(source("evacuation/XEH_postInit.sqf"), "nobody is undressed: CBA's loadout is enough.)\n", "        [_unit, _loadout] call CBA_fnc_setLoadout;")
    for litter, expected in (("", "worn"), ('acme_sked_fnc_ownLoadout = {[["kept", [], [], [], [], [], "", "", [], []], []]};', "kept")):
        execute(f"""
            private _originalUnit = _patient; CBA_fnc_getLoadout = {{[["worn", [], [], [], [], [], "", "", [], []], []]}}; {litter}
            {code}
            [((_loadout select 0) select 0) == "{expected}" && {{_goggles == ""}}, "kit " + str _loadout] call _check;
        """)


def test_nothing_else_calls_the_litter_addon_without_asking():
    """Each of these runs only with a litter there, so with the addon."""
    with_a_litter = {"fn_ivPoleBag.sqf", "CfgVehicles.hpp", "config.cpp", "init.sqf"}
    for path in [p for pattern in ("*.sqf", "*.hpp", "config.cpp") for p in (ROOT / "addons").rglob(pattern)]:
        if path.relative_to(ROOT / "addons").parts[0].startswith("acme_sked") or path.name in with_a_litter:
            continue
        text = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(encoding="utf-8", errors="replace"), flags=re.S)
        for name in set(re.findall(r"acme_sked_fnc_\w+", text)):
            assert re.search(r"isNil[^;]*" + name, text), (path.name, name)


# ---------------------------------------------------------------- what every machine must know

def test_all_that_ace_sends_with_the_vital_signs_still_goes_out():
    """ACE's functions are told to keep the vital signs to themselves (fnc_handleUnitVitals). Pain is one of what they had sent
    (updatePainSuppress), and was left out of the list: the medical menu of every other player showed none."""
    vitals = source("core/overrides/fnc_handleUnitVitals.sqf")
    assert "_deltaT, false] call ACEFUNC(medical_vitals,updatePainSuppress);" in vitals
    for path in ("core/functions/fnc_syncVitals.sqf", "core/functions/fnc_sendVitals.sqf"):
        text = source(path)
        names = set(re.findall(r"\bVAR_\w+", text[text.index("} forEach ["):]))
        assert {"VAR_BLOOD_VOL", "VAR_HEART_RATE", "VAR_BLOOD_PRESS", "VAR_SPO2", "VAR_PERIPH_RES", "VAR_PAIN_SUPP", "VAR_PAIN"} <= names, path


def test_two_medics_at_one_dial_end_up_with_the_same_number():
    code = source("acm_extended/functions/fn_ventDialsSettle.sqf")
    send = "_patient setVariable [_x, _value, true];"
    assert code.count(send) == 1
    code = adapt(code.replace(send, "_sent pushBack [_x, _value];"))
    execute(f"""
        private _sent = []; ACME_fnc_ventDialsSettle = {{ {code} }};
        private _tick = {{CBA_missionTime = _this; [_patient] call ACME_fnc_ventDialsSettle}};
        _patient setVariable ["ACME_vent_bpm", 12]; _patient setVariable ["ACME_vent_vt", 500];
        0 call _tick; 5 call _tick; [_sent isEqualTo [], "sent although nobody turned anything"] call _check;
        // both turn it: 13, and 11 is what is left here. The last word goes out once it is quiet
        _patient setVariable ["ACME_vent_bpm", 13]; 6 call _tick; _patient setVariable ["ACME_vent_bpm", 11]; 7 call _tick; 8 call _tick;
        [_sent isEqualTo [], "sent while it was still being turned"] call _check;
        8.6 call _tick; [_sent isEqualTo [["ACME_vent_bpm", 11]], "sent " + str _sent] call _check;
        20 call _tick; [count _sent == 1, "sent again and again"] call _check;
        // there and back within a moment: another machine may have kept the number in between
        _patient setVariable ["ACME_vent_vt", 510]; 21 call _tick; _patient setVariable ["ACME_vent_vt", 500]; 21.2 call _tick; 23 call _tick;
        [_sent isEqualTo [["ACME_vent_bpm", 11], ["ACME_vent_vt", 500]], "there and back: " + str _sent] call _check;
        // a setting that is taken away is not sent as anything
        _patient setVariable ["ACME_vent_peep", 8]; 30 call _tick; 32 call _tick; [count _sent == 3, "peep"] call _check;
    """)
    drive = source("acm_extended/functions/fn_ventDriveTick.sqf")
    idle = drive.index('[_patient, "ventDrive", 0.25, 5] call ACME_fnc_clinicalTickDelta;')
    assert idle < drive.index("[_patient] call ACME_fnc_ventDialsSettle;") < drive.index("[_patient] call ACME_fnc_ventOxygenTick;")
    assert "class ventDialsSettle {};" in source("acm_extended/config.cpp")
