"""v1.4.1.2 (B451): what takes both hands of a medic, and when he gets his stance back.

The mod's own code runs here in SQF-VM. Medics and casualties are namespaces; engine commands are plain variables.
"""
import re

import pytest

from test_second_search_20261224 import between, source
from test_menu_death_lifecycle import adapt, execute, read

F = "acm_extended/functions/fn_{}.sqf"


def fn(name, **engine):
    """One of the mod's functions; what the engine answers is given by name (animation="...")."""
    text = read(name).replace("animationState _medic", engine.get("animation", '"standing"'))
    text = re.sub(r"_(\w+) setUnitPos ([^;]+);", r"_stances pushBack (\2);", text)
    text = text.replace("!isNull objectParent _medic", engine.get("seated", "false"))
    text = text.replace("!isNull (findDisplay (_x select 0))", engine.get("window", "false"))
    text = text.replace("serverTime", "10").replace("local _unit", "true")
    return f"ACME_fnc_{name} = {{" + adapt(text) + "};"


START = "private _stances = []; private _other = parsingNamespace; ACM_core_ContinuousAction_Controller = [];"

# ---------------------------------------------------------------- whose maneuver is it


@pytest.mark.parametrize("state,mine", [
    ("", False),
    ('_patient setVariable ["ace_medical_CPR_provider", _other];', False),
    ('_patient setVariable ["ACM_breathing_BVM_provider", _other];', False),
    ('_patient setVariable ["ace_medical_CPR_provider", _medic];', True),
    ('_patient setVariable ["ACM_breathing_BVM_provider", _medic];', True),
    ('_medic setVariable ["ACM_circulation_isPerformingCPR", true];', True),
    ('_medic setVariable ["ACM_breathing_isUsingBVM", true];', True),
    ("ACM_core_ContinuousAction_Active = true;", True),
])
def test_only_his_own_maneuver_counts(state, mine):
    execute(START + fn("providerManeuver") + state + f"""
        [([_medic, _patient] call ACME_fnc_providerManeuver) isEqualTo {str(mine).lower()}, "wrong"] call _check;
    """)


# ---------------------------------------------------------------- both hands

BOTH = [
    ("", "false", False, False),
    ('_medic setVariable ["ACME_rollProviderActive", true];', "false", True, True),
    ('_medic setVariable ["ACME_headElev_seqActive", true]; _medic setVariable ["ACME_headElev_seqLastSeen", 9.9];', "false", True, True),
    ('_medic setVariable ["ACME_headElev_seqActive", true]; _medic setVariable ["ACME_headElev_seqLastSeen", 2];', "false", False, False),
    ("ACM_core_ContinuousAction_Active = true; ACM_core_ContinuousAction_Controller = [_medic, _patient, 1];", "false", True, True),
    ("ACM_core_ContinuousAction_Active = true; ACM_core_ContinuousAction_Controller = [_other, _patient, 1];", "false", False, False),
    ('_medic setVariable ["ACME_nativeTreatmentRate", [1, _patient, "body", "RecoveryPosition", 1]];', "false", True, True),
    ('_medic setVariable ["ACME_nativeTreatmentRate", [1, _patient, "leftarm", "ApplyTourniquet", 1]];', "false", False, False),
    ('uiNamespace setVariable ["ACME_Thora_Medic", _medic];', "(_x select 0) == 86600", True, True),
    ('uiNamespace setVariable ["ACME_CS_Medic", _medic];', "(_x select 0) == 86400", True, True),
    ('uiNamespace setVariable ["ACME_IV_Medic", _medic];', "(_x select 0) == 86500", True, True),
    ('uiNamespace setVariable ["ACME_laryngo_medic", _medic];', "(_x select 0) == 87800", True, True),
    ('uiNamespace setVariable ["ACME_laryngo_medic", _other];', "(_x select 0) == 87800", False, False),
    # (closed: the window's medic is remembered after it)
    ('uiNamespace setVariable ["ACME_laryngo_medic", _medic];', "false", False, False),
    ('_medic setVariable ["ACME_assessment", [1]];', "false", False, True),
    ('uiNamespace setVariable ["ACME_PulseCheckActive", true]; uiNamespace setVariable ["ACME_PulseCheckMedic", _medic];', "false", False, True),
    ('uiNamespace setVariable ["ACME_PulseCheckActive", true]; uiNamespace setVariable ["ACME_PulseCheckMedic", _other];', "false", False, False),
    ('uiNamespace setVariable ["ACME_RespirationSession", [1, _medic, _patient]];', "false", False, True),
]


@pytest.mark.parametrize("state,window,both,with_exams", BOTH)
def test_what_takes_both_hands(state, window, both, with_exams):
    execute(START + fn("bothHandsCare", window=window) + state + f"""
        [([_medic] call ACME_fnc_bothHandsCare) isEqualTo {str(both).lower()}, "without exams"] call _check;
        [([_medic, true] call ACME_fnc_bothHandsCare) isEqualTo {str(with_exams).lower()}, "with exams"] call _check;
    """)


# ---------------------------------------------------------------- the stance is given back

@pytest.mark.parametrize("state,seated,free", [
    ("", "false", True),
    ("", "true", False),
    ("_alive = false;", "false", False),
    ('_medic setVariable ["ACE_isUnconscious", true];', "false", False),
    ('_medic setVariable ["ACME_AAJT_zone3", true];', "false", False),
    ('_medic setVariable ["ACME_blast_stanceToken", [1, 7, 1]];', "false", False),
    ("_owned = true;", "false", False),
])
def test_the_stance_is_given_back_unless_something_needs_it(state, seated, free):
    execute(START + "private _owned = false; ACME_fnc_providerStanceOwned = {_owned};" + fn("providerStanceFree", seated=seated) + state + f"""
        [([_medic] call ACME_fnc_providerStanceFree) isEqualTo {str(free).lower()}, "answer"] call _check;
        [_stances isEqualTo {'["AUTO"]' if free else '[]'}, "stance " + str _stances] call _check;
    """)


def runtime():
    """The handlers of the release runtime, by event name."""
    text = read("registerProviderStanceReleaseRuntime")
    text = re.sub(r"_(\w+) setUnitPos ([^;]+);", r"_stances pushBack (\2);", text)
    text = re.sub(r"!isNull objectParent _\w+", "false", text).replace("!local _unit", "false")
    return START + """
        private _registered = []; private _classHandlers = [];
        CBA_fnc_addEventHandler = {_registered pushBack [_this select 0, _this select 1];};
        CBA_fnc_addClassEventHandler = {_classHandlers pushBack _this;};
        private _fire = {params ["_name", "_args"]; {if ((_x select 0) == _name) then {_args call (_x select 1);};} forEach _registered;};
        private _later = {private _now = +_waits; _waits resize 0; {(_x select 1) call (_x select 0);} forEach _now;};
        private _freed = []; ACME_fnc_providerStanceFree = {_freed pushBack (_this select 0); true};
        ACME_fnc_respirationStop = {}; ACME_fnc_providerAnimSpeedOwned = {false};
        private _owned = false; ACME_fnc_providerStanceOwned = {_owned};
        call {""" + adapt(text) + "};"


@pytest.mark.parametrize("ending", ["ace_treatmentSucceded", "ace_treatmentFailed"])
def test_the_kneel_of_an_ordinary_treatment_is_released(ending):
    execute(runtime() + f"""
        _medic setVariable ["ACME_nativeTreatmentRate", [1, _patient, "leftarm", "ApplyTourniquet", 1.5]];
        _owned = true;
        ["{ending}", [_medic, _patient, "leftarm", "ApplyTourniquet"]] call _fire;
        call _later;
        [_freed isEqualTo [_medic], "not released: " + str count _freed] call _check;
        [(_medic getVariable ["ACME_nativeTreatmentRate", [0]]) isEqualTo [], "its record stays"] call _check;
    """)


def test_a_newer_treatment_keeps_the_kneel():
    execute(runtime() + """
        _medic setVariable ["ACME_nativeTreatmentRate", [1, _patient, "leftarm", "ApplyTourniquet", 1.5]];
        ["ace_treatmentSucceded", [_medic, _patient, "leftarm", "ApplyTourniquet"]] call _fire;
        _medic setVariable ["ACME_nativeTreatmentRate", [2, _patient, "rightarm", "ApplyTourniquet", 1.5]];
        _owned = true;
        call _later;
        [_freed isEqualTo [], "released under the newer treatment"] call _check;
    """)


@pytest.mark.parametrize("provider,resumes", [("_other", True), ("_medic", False)])
@pytest.mark.parametrize("variable", ["ace_medical_CPR_provider", "ACM_breathing_BVM_provider"])
def test_pressure_resumes_after_a_treatment_though_another_medic_compresses(provider, resumes, variable):
    execute(runtime() + f"""
        _patient setVariable ["{variable}", {provider}];
        _medic setVariable ["ACME_DP_Active", true]; _medic setVariable ["ACME_DP_Patient", _patient];
        _medic setVariable ["ACME_DP_TreatmentBusy", true];
        ["ace_treatmentSucceded", [_medic, _patient, "leftarm", "ApplyTourniquet"]] call _fire;
        [(_medic getVariable ["ACME_DP_TreatmentBusy", true]) isEqualTo {str(not resumes).lower()}, "pressure state"] call _check;
    """)


def test_a_seated_medic_gets_his_pressure_back_after_a_treatment():
    text = read("registerProviderStanceReleaseRuntime")
    ends = text.split('["ace_treatmentSucceded", "ace_treatmentFailed"]')[0]
    guard = ends[ends.index('params ["_medic", "_patient", "_bodyPart", ["_classname", ""]];\n        // (Also for a medic in a seat'):]
    assert "objectParent" not in guard.split("private _classKey")[0]
    # (the stance alone waits for the ground)
    assert "{!isNull objectParent _m}) exitWith {};" in text


@pytest.mark.parametrize("pause,ending,ends", [
    ("establishsurgicalairway", "ACM_ContinuousAction", True),
    ("establishsurgicalairway", "ApplyTourniquet", False),
    ("cpr", "ACM_ContinuousAction", False),            # (the pressure's own worker watches those)
    ("checkairway", "CheckAirway", True),
])
def test_the_pause_of_a_surgical_airway_ends_with_it(pause, ending, ends):
    execute(runtime() + f"""
        _medic setVariable ["ACME_DP_Active", true]; _medic setVariable ["ACME_DP_Patient", _patient];
        _medic setVariable ["ACME_DP_Paused", true]; _medic setVariable ["ACME_DP_PauseTreatmentClass", "{pause}"];
        ["ace_treatmentFailed", [_medic, _patient, "head", "{ending}"]] call _fire;
        [(_medic getVariable ["ACME_DP_Paused", true]) isEqualTo {str(not ends).lower()}, "pause"] call _check;
    """)


@pytest.mark.parametrize("state,late,owned", [
    ('_medic setVariable ["ACME_hang_Active", true]; _medic setVariable ["ACME_hang_Pose", "gesture"];', True, False),
    ('_medic setVariable ["ACME_hang_Active", true]; _medic setVariable ["ACME_hang_Pose", "gesture"];', False, True),
    ('_medic setVariable ["ACME_hang_Active", true]; _medic setVariable ["ACME_hang_Pose", "kneel"];', True, True),
    ('_medic setVariable ["ACME_hang_Raising", true]; _medic setVariable ["ACME_hang_Pose", "gesture"];', True, True),
    ('_medic setVariable ["ACME_hang_Active", true]; _medic setVariable ["ACME_hang_Pose", "gesture"]; _medic setVariable ["ACM_circulation_isPerformingCPR", true];', True, True),
])
def test_a_bag_held_by_the_arm_does_not_tie_him_to_an_ended_kneel(state, late, owned):
    execute(START + "ace_common_fnc_isPlayer = {true};" + fn("providerStanceOwned") + state + f"""
        [([_medic, false, false, {str(late).lower()}] call ACME_fnc_providerStanceOwned) isEqualTo {str(owned).lower()}, "owned"] call _check;
    """)


def test_every_late_release_ignores_such_a_bag():
    pose = read("treatmentPoseStop")
    assert pose.count("[_u, false, false, true] call ACME_fnc_providerStanceOwned") == 2
    assert pose.count("[_unit, false, false, true] call ACME_fnc_providerStanceOwned") == 1
    assert "[_medic, false, false, true] call ACME_fnc_providerStanceOwned" in read("providerStanceFree")
    assert "[_m, false, false, true] call ACME_fnc_providerStanceOwned" in read("registerProviderStanceReleaseRuntime")


def test_the_stance_comes_back_after_the_seat():
    execute(runtime() + """
        [count _classHandlers == 1 && {((_classHandlers select 0) select 1) == "GetOutMan"}, "handler"] call _check;
        [_medic] call ((_classHandlers select 0) select 2);
        call _later;
        [_freed isEqualTo [_medic], "not released"] call _check;
        _freed = [];
        [_other] call ((_classHandlers select 0) select 2);
        call _later;
        [_freed isEqualTo [], "somebody else's"] call _check;
    """)


def test_bagging_leaves_no_stance_behind():
    text = source("breathing/functions/fnc_useBVM.sqf")
    ending = between(text, '[_medic, _patient, "stop", _swapToCPR] call ACME_fnc_bvmPose;', "exitWith {};")
    assert '_medic setUnitPos "AUTO";' in ending and "providerStanceOwned" not in ending


# ---------------------------------------------------------------- direct pressure

def pressure(mode="limb", animation='"standing"'):
    return START + f"""
        private _exits = []; private _freed = [];
        ACME_fnc_directPressurePoseExit = {{_exits pushBack (_this select 1); _exitDone}}; private _exitDone = true;
        ACME_fnc_providerStanceFree = {{_freed pushBack 1; true}};
        ACME_fnc_directPressurePoseRetire = {{_medic setVariable ["ACME_DP_InPose", false];}};
        private _posed = 0; ACME_fnc_directPressurePose = {{_posed = _posed + 1;}};
        private _stopped = []; ACME_fnc_directPressureStop = {{_stopped pushBack _this;}};
        ACME_fnc_clinicalEpoch = {{0}}; ACME_fnc_patientInteractionDistance = {{1}};
        ACM_core_fnc_cprActive = {{!isNil {{_patient getVariable "ace_medical_CPR_provider"}}}};
        ACM_core_fnc_bvmActive = {{!isNil {{_patient getVariable "ACM_breathing_BVM_provider"}}}};
        {{_medic setVariable _x;}} forEach [["ACME_DP_Active", true], ["ACME_DP_PFH", 0], ["ACME_DP_Patient", _patient],
            ["ACME_DP_Part", "leftarm"], ["ACME_DP_Mode", "{mode}"], ["ACME_DP_InPose", true], ["ACME_DP_Pose", "ACME_DirectPressureHold"],
            ["ACME_DP_Start", 9], ["ACME_DP_NextClot", 0]];
        _handlers pushBack [{{}}, [], true];
        {fn("directPressureTick", animation=animation)}
        private _tickPressure = {{[[_medic, _patient, "leftarm", "{mode}"], 0] call ACME_fnc_directPressureTick;}};
        private _marks = {{(_events select {{(_x select 1) == "directPressureMarker"}}) apply {{(_x select 2) select 2}}}};
    """


def test_the_hold_ends_when_another_medic_starts_compressions():
    execute(pressure() + """
        _patient setVariable ["ace_medical_CPR_provider", _other];
        call _tickPressure;
        [_exits isEqualTo [false], "he stays in the hold: " + str _exits] call _check;
        [(call _marks) isEqualTo [false], "the pressure is not paused"] call _check;
        [_posed == 0 && {_stopped isEqualTo []}, "it went on or ended"] call _check;
        call _tickPressure;
        [count _exits == 1, "the way out is played again"] call _check;
        _patient setVariable ["ace_medical_CPR_provider", nil];
        call _tickPressure;
        [(call _marks) isEqualTo [false, true] && {_posed == 1}, "it does not come back"] call _check;
    """)


def test_his_own_next_work_keeps_its_pose_and_only_the_stance_is_freed():
    execute(pressure() + """
        _exitDone = false;       // (what the way out answers while his own work goes on)
        _medic setVariable ["ACME_rollProviderActive", true];
        call _tickPressure;
        [count _freed == 1, "stance not freed"] call _check;
        _medic setVariable ["ACME_DP_InPose", true]; _medic setVariable ["ACME_DP_Paused", true];
        call _tickPressure;
        [count _freed == 1, "freed under the bag he raises"] call _check;
    """)


ELSEWHERE = [
    ("limb", "", False),
    ("limb", '_medic setVariable ["ACME_hang_Active", true];', True),
    ("limb", '_medic setVariable ["ACME_rollProviderActive", true];', True),
    ("limb", '_medic setVariable ["ACME_assessment", [1]];', True),
    ("limb", 'uiNamespace setVariable ["ACME_RespirationSession", [1, _medic, _other]];', True),
    ("limb", 'uiNamespace setVariable ["ace_common_dlgProgress", profileNamespace];', False),
    ("torso", 'uiNamespace setVariable ["ace_common_dlgProgress", profileNamespace];', True),
    ("torso", "", False),
]


@pytest.mark.parametrize("mode,state,pauses", ELSEWHERE)
def test_pressure_waits_while_his_hands_are_on_somebody_else(mode, state, pauses):
    execute(pressure(mode) + state + f"""
        call _tickPressure;
        [(_medic getVariable ["ACME_DP_ClinicalYield", false]) isEqualTo {str(pauses).lower()}, "paused?"] call _check;
        [_posed == {0 if pauses else 1}, "pose"] call _check;
        [_stopped isEqualTo [], "ended"] call _check;
    """)


@pytest.mark.parametrize("seats,contact,away,ends", [
    (("_other", "objNull"), "true", 9, False),        # he sits, the casualty lies on a litter in that cabin
    (("_other", "objNull"), "false", 1, True),
    (("_other", "_other"), "false", 0, False),
    (("objNull", "objNull"), "false", 1, False),
    (("objNull", "objNull"), "true", 9, True),
])
def test_pressure_from_a_seat_follows_the_reach_of_other_care(seats, contact, away, ends):
    text = pressure()
    for who, seat in zip(("_medic", "_patient"), seats):
        text = text.replace(f"private {who}Vehicle = objectParent {who};", f"private {who}Vehicle = {seat};").replace(
            f"private {who}Vehicle = objNull;", f"private {who}Vehicle = {seat};")
    execute(text + f"""
        ACME_fnc_patientInteractionContact = {{{contact}}}; ACME_fnc_patientInteractionDistance = {{{away}}};
        call _tickPressure;
        [(count _stopped) == {int(ends)}, "ended " + str count _stopped] call _check;
    """)


@pytest.mark.parametrize("provider,leaves", [("_other", True), ("_medic", False)])
def test_released_pressure_leaves_the_hold_unless_he_compresses_himself(provider, leaves):
    execute(START + fn("directPressurePoseBusy") + fn("directPressurePoseRetire") + fn("directPressureStop").replace(
        "_medic setVariable [_name, _value, _public];", "_medic setVariable [_name, _value];") + f"""
        private _exits = 0; ACME_fnc_directPressurePoseExit = {{_exits = _exits + 1; true}};
        ACME_fnc_bodyPartName = {{""}}; ACME_fnc_medLog = {{}}; ace_interaction_fnc_hideMouseHint = {{}};
        {{_medic setVariable _x;}} forEach [["ACME_DP_Active", true], ["ACME_DP_Patient", _patient], ["ACME_DP_Part", "leftarm"], ["ACME_DP_InPose", true]];
        _patient setVariable ["ace_medical_CPR_provider", {provider}];
        [true, _medic] call ACME_fnc_directPressureStop;
        [_exits == {int(leaves)}, "way out " + str _exits] call _check;
        [!(_medic getVariable ["ACME_DP_Active", true]), "still pressing"] call _check;
    """)


@pytest.mark.parametrize("held", [True, False])
def test_the_hold_ends_when_its_option_is_switched_off(held):
    pose = fn("directPressurePose", animation='"standing"').replace("getPosASL _medic", "[0,0,0]")
    execute(START + pose + fn("directPressurePoseExit").replace("animationState _m", '""').replace("_m getUnitMovesInfo 2", "2").replace(
        "_m getUnitMovesInfo 1", "1") + f"""
        ACME_interventionAnimations = false;
        ACME_fnc_directPressurePoseRetire = {{}}; ACME_fnc_directPressurePoseBusy = {{false}}; ACME_fnc_animBlocked = {{false}};
        ACME_fnc_providerAnimation = {{_this select 1}};
        _medic setVariable ["ACME_DP_InPose", {str(held).lower()}];
        [_medic, _patient] call ACME_fnc_directPressurePose;
        [_moves isEqualTo {'["AmovPknlMstpSnonWnonDnon"]' if held else '[]'}, "moves " + str _moves] call _check;
        [_stances isEqualTo {'["AUTO"]' if held else '[]'}, "stance " + str _stances] call _check;
        ACME_interventionAnimations = true;
    """)


# ---------------------------------------------------------------- a timed push, a raised bag

@pytest.mark.parametrize("state,stops", [
    ("", False),
    ('_medic setVariable ["acme_drag_target", _other];', False),       # (a tow leaves a hand)
    ('_medic setVariable ["acme_frontObject", _other];', True),
    ('_medic setVariable ["ACM_circulation_isPerformingCPR", true];', True),
    ('_medic setVariable ["ACM_breathing_isUsingBVM", true];', True),
    ('_medic setVariable ["ace_dragging_isDragging", true];', True),
    ('_medic setVariable ["ace_dragging_isCarrying", true];', True),
    ("_both = true;", True),
    # (the Narc Box in which the push is started is a held action itself, also in the frame in which it closes)
    ("_both = true; ACM_core_ContinuousAction_Controller = [_medic, _patient, 1, 0, [_medic, _patient, \"\", [], true, false, {}, {}, 84000], 5];", False),
    ("_both = true; ACM_core_ContinuousAction_Controller = [_medic, _patient, 1, 0, [_medic, _patient, \"\", [], true, false, {}, {}, 80000], 5];", True),
])
def test_a_timed_push_ends_when_both_hands_are_taken(state, stops):
    part = between(read("hardcorePushTick"), "the rest stays in the syringe.\n", "// ACM's AED leash")
    part = re.sub(r"!isNull (\(_medic getVariable \[[^\]]+\]\))", r"!(\1 isEqualTo objNull)", part)
    execute(START + "private _both = false; ACME_fnc_bothHandsCare = {_both};" + state + """
        private _ended = []; ACME_fnc_hardcorePushStop = {_ended pushBack (_this select 0);};
        private _told = 0; ace_common_fnc_displayTextStructured = {_told = _told + 1;};
        private _went = false;
        call {""" + adapt(part) + f"""; _went = true;}};
        [_ended isEqualTo {'["manual"]' if stops else '[]'}, "ended " + str _ended] call _check;
        [_told == {int(stops)} && {{_went isEqualTo {str(not stops).lower()}}}, "told"] call _check;
    """)


@pytest.mark.parametrize("state,comes_down", [("", False), ('_medic setVariable ["ACME_rollProviderActive", true];', True)])
def test_a_raised_bag_comes_down_for_two_handed_care(state, comes_down):
    text = read("hangBagTick")
    part = "if (!_stop && {[_medic] call ACME_fnc_bothHandsCare}) then {" + between(text, "if (!_stop && {[_medic] call ACME_fnc_bothHandsCare}) then {", "if (_stop) exitWith {")
    execute(START + state + 'private _stop = false; private _why = "";' + adapt(part) + f"""
        [_stop isEqualTo {str(comes_down).lower()} && {{(_why != "") isEqualTo _stop}}, "wrong"] call _check;
    """)


@pytest.mark.parametrize("bar,raised,second,comes_down", [
    (True, 2, True, True), (True, 9.5, True, False), (False, 2, True, False), (True, 2, False, False)])
def test_the_second_bag_comes_down_for_a_treatment(bar, raised, second, comes_down):
    text = read("hangBagTick")
    head = 'if (_medic getVariable ["ACME_hang2_Active", false] && {!isNull (uiNamespace'
    part = head + between(text, head, "// The owner reply")
    execute(START + f"""
        private _down = []; ACME_fnc_hangBagSecondDrop = {{_down pushBack (_this select 1); true}};
        _medic setVariable ["ACME_hang2_Active", {str(second).lower()}]; _medic setVariable ["ACME_hang2_RaisedAt", {raised}];
        uiNamespace setVariable ["ace_common_dlgProgress", {'profileNamespace' if bar else 'objNull'}];
        {adapt(part)}
        [_down isEqualTo {'[1]' if comes_down else '[]'}, "wrong " + str _down] call _check;
    """)


def test_no_bag_goes_up_during_two_handed_care():
    execute(START + fn("hangBagCanStart", seated="false") + """
        _patient setVariable ["ACM_circulation_IV_Bags", createHashMapFromArray [["leftarm", [[1]]]]];
        [[_medic, _patient] call ACME_fnc_hangBagCanStart, "refused with free hands"] call _check;
        _medic setVariable ["ACME_rollProviderActive", true];
        [!([_medic, _patient] call ACME_fnc_hangBagCanStart), "goes up while he rolls somebody"] call _check;
    """)


# ---------------------------------------------------------------- the abdominal tourniquet

@pytest.mark.parametrize("ours", [True, False])
def test_a_casualty_may_get_up_once_the_abdominal_tourniquet_is_off(ours):
    execute(START + fn("aajtDownedStop") + f"""
        _patient setVariable ["ACME_AAJT_proneOurs", {str(ours).lower()}];
        [_patient] call ACME_fnc_aajtDownedStop;
        [_stances isEqualTo {'["AUTO"]' if ours else '[]'}, "stance " + str _stances] call _check;
        [!(_patient getVariable ["ACME_AAJT_proneOurs", false]), "mark stays"] call _check;
    """)
    forced = read("aajtForceProne")
    assert forced.index('_patient setUnitPos "DOWN";') < forced.index('"ACME_AAJT_proneOurs", true')


# ---------------------------------------------------------------- a syringe that cannot be pushed yet

@pytest.mark.parametrize("carried,reserved,told", [(True, True, 0), (True, False, 1), (False, True, 1)])
def test_a_push_that_cannot_start_says_so(carried, reserved, told):
    execute(START + fn("skInventoryReserve").replace("!local _owner", "false") + f"""
        ACME_fnc_inventoryLedgerPossessed = {{{str(carried).lower()}}};
        ACME_fnc_inventoryLedgerReserve = {{{'[1]' if reserved else '[]'}}};
        private _told = 0; ace_common_fnc_displayTextStructured = {{_told = _told + 1;}};
        private _row = ["", "", 1, "", 0, [], 0, 0, 0, 0, 0, "syringe1", 0, "inventoryB279"];
        private _request = [_medic, _row] call ACME_fnc_skInventoryReserve;
        [(_request != "") isEqualTo {str(told == 0).lower()}, "request " + _request] call _check;
        [_told == {told}, "told " + str _told] call _check;
    """)


def waiting_push(ready_at):
    """The push has played; the syringe can be reserved from this second on. The clock is moved by hand."""
    soon = fn("skInventoryReserveSoon").replace("!local _owner", "false").replace("!alive _owner", "_dead")
    return START + soon + fn("skInventoryReserve").replace("!local _owner", "false") + f"""
        private _dead = false; _nowTime = 100; private _jobs = []; private _given = []; private _told = 0;
        CBA_fnc_waitAndExecute = {{_jobs pushBack [_this select 0, _this select 1, _nowTime + (_this select 2)];}};
        ACME_fnc_inventoryLedgerPossessed = {{true}};
        ACME_fnc_inventoryLedgerReserve = {{if (_nowTime >= 100 + {ready_at}) then {{[1]}} else {{[]}}}};
        ace_common_fnc_displayTextStructured = {{_told = _told + 1;}};
        private _row = ["", "", 1, "", 0, [], 0, 0, 0, 0, 0, "syringe1", 0, "inventoryB279"];
        private _press = {{[_medic, _row, {{params ["_args", "_request"]; _given pushBack [_args select 0, _request != ""];}}, ["dose"]] call ACME_fnc_skInventoryReserveSoon}};
        private _run = {{
            for "_i" from 1 to 60 do {{
                _nowTime = _nowTime + 0.1;
                private _due = _jobs; _jobs = [];
                {{if ((_x select 2) <= _nowTime + 0.001) then {{(_x select 1) call (_x select 0);}} else {{_jobs pushBack _x;}};}} forEach _due;
            }};
        }};
    """


@pytest.mark.parametrize("ready_at,given,told", [(0, 1, 0), (0.5, 1, 0), (2.5, 1, 0), (30, 0, 1)])
def test_a_push_that_has_played_waits_for_the_syringe(ready_at, given, told):
    execute(waiting_push(ready_at) + f"""
        call _press; call _run;
        [count _given == {given}, "given " + str _given] call _check;
        [_told == {told}, "told " + str _told] call _check;
        [_jobs isEqualTo [], "still waiting"] call _check;
        [(missionNamespace getVariable ["ACME_syringeReserveWaiting", []]) isEqualTo [], "the syringe stays marked"] call _check;
    """)


def test_a_second_press_while_it_waits_gives_nothing_twice():
    execute(waiting_push(1) + """
        call _press; call _press; call _run;
        [_given isEqualTo [["dose", true]], "given " + str _given] call _check;
        call _press;
        [count _given == 2, "a later press must work again"] call _check;
    """)


def test_a_medic_who_dies_while_it_waits_gives_nothing():
    execute(waiting_push(1).replace("[1]} else", "[]} else") + """
        call _press; _dead = true; call _run;
        [_given isEqualTo [] && {_jobs isEqualTo []}, "goes on after his death"] call _check;
    """)


def test_every_push_that_has_played_waits():
    menu = source("circulation/functions/fnc_Syringe_Inject.sqf")
    for text in (read("skInjectSite"), read("epinephrinePushStored"), menu):
        assert "ACME_fnc_skInventoryReserveSoon" in text and "ACME_fnc_skInventoryReserve;" not in text
