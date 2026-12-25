"""v1.4.1.2: the last gaps a review of the owner changes found, 2026-12-24.

The mod's own code runs here in SQF-VM; units are namespaces and engine commands are plain variables.
"""
import pytest

from test_second_search_20261224 import source
from test_owner_changes_20261224 import body
from test_menu_death_lifecycle import adapt, execute


def test_a_new_body_keeps_no_mark_of_the_old_bodys_workers():
    reset = source("core/functions/fnc_resetVariables.sqf")
    assert '_patient setVariable ["ACM_core_CriticalVitals_PassedWait", false];' in reset
    respawn = source("core/functions/fnc_handleRespawn.sqf")
    start = respawn.index("{_unit setVariable [_x, -1];} forEach [")
    assert respawn.index("call EFUNC(circulation,resetVariables);") < start
    names = ["ACM_circulation_IV_Complication_PFH", "ACM_circulation_AED_AlarmPFH", "ACM_circulation_AED_TonePFH", "ACM_breathing_Hemothorax_PFH",
             "ACM_damage_Coagulation_PFH", "ACM_damage_IBCoagulation_PFH", "ACM_airway_SurgicalAirway_Strap_PFH", "ACM_core_Sitting_State_PFH", "ACME_hemo_rebleedPFH"]
    code = adapt(respawn[start:respawn.index("];", start + 45) + 2], "core").replace("_unit", "_patient")
    execute(f"""
        private _removed = 0; CBA_fnc_removePerFrameHandler = {{_removed = _removed + 1;}};
        private _names = {str(names).replace("'", '"')};
        {{_patient setVariable [_x, 12];}} forEach _names;
        {code}
        [_names findIf {{(_patient getVariable _x) != -1}} == -1, "each can start again"] call _check;
        [_removed == 0, "the old body keeps its own"] call _check;
    """)


@pytest.mark.parametrize("litter,holds,lying", [("false", "_patient", "false"), ("true", "_patient", "true"), ("true", "_medic", "false")])
def test_only_a_body_that_is_strapped_in_counts_as_lying_after_a_reset(litter, holds, lying):
    """Died strapped in and respawned: the new body has a copy of the link to the litter, which holds the old one (_medic)."""
    text = source("core/functions/fnc_resetVariables.sqf")
    line = next(l for l in text.splitlines() if l.startswith('_patient setVariable ["ACM_core_Lying_State"'))
    assert text.index('private _litter = _patient getVariable ["acme_sked_litter", objNull];') < text.index(line)
    execute(f"""
        private _litter = parsingNamespace; private _there = {litter};
        _litter setVariable ["acme_sked_patient", {holds}];
        {line.replace("!isNull _litter", "_there").replace("objNull", "missionNamespace").replace("}, true];", "}];")}
        [(_patient getVariable "ACM_core_Lying_State") isEqualTo {lying}, "lying"] call _check;
    """)


def test_an_agent_can_harm_him_again_after_an_instant_respawn():
    """Back within a second of dying in the gas, he had a copy of the handler's number: no zone ever started another."""
    respawn = source("core/functions/fnc_handleRespawn.sqf")
    start = respawn.index("{\n    if ((_unit getVariable [_x, -1]) != -1)")
    end = "_unit setVariable [QEGVAR(CBRN,LocalHandlers), []];"
    code = adapt(respawn[start:respawn.index(end) + len(end)], "core").replace("_unit", "_patient")
    execute(f"""
        ACM_CBRN_HazardType_Array = ["Chemical_Chlorine", "Chemical_Sarin"];
        _patient setVariable ["ACM_CBRN_chemical_chlorine_PFH", 12]; _patient setVariable ["ACM_CBRN_CoughPFH", 13];
        _patient setVariable ["ACM_CBRN_LocalHandlers", [12, 13]];
        {code}
        [(_patient getVariable "ACM_CBRN_chemical_chlorine_PFH") == -1 && {{(_patient getVariable "ACM_CBRN_CoughPFH") == -1}}, "each can start again"] call _check;
        [(_patient getVariable "ACM_CBRN_LocalHandlers") isEqualTo [], "none is his own"] call _check;
        [isNil {{_patient getVariable "ACM_CBRN_chemical_sarin_PFH"}}, "nothing is sent for an agent he never had"] call _check;
    """)


@pytest.mark.parametrize("name", ["core/overrides/fnc_treatment.sqf", "acm_extended/functions/fn_thoraOpen.sqf", "breathing/functions/fnc_useStethoscope.sqf"])
def test_two_medics_at_one_chest_share_the_preparation(name):
    """The last one who asked stood in readyLease; the first one waited for the time limit."""
    text = source(name)
    assert "readyLease" not in text.replace("stood in readyLease", "")
    lines = text.splitlines()
    at = next(i for i, l in enumerate(lines) if 'in keys (_p' in l and "ACME_chestAccess_leases" in l)
    if "useStethoscope" in name:
        code, own = 'private _yes = _chestLease in keys (_patient getVariable ["ACME_chestAccess_leases", createHashMap]);', "_chestLease"
        assert code[len("private _yes = "):-1] in lines[at]
    elif "treatment" in name:
        code, own = "\n".join(lines[at:at + 2]).replace("private _patientReady", "private _yes"), "_mine"
    else:
        code, own = "private _yes = " + lines[at] + ";", "_lease"
    for enrolled, ready, expect in (("mine", 5, True), ("mine", -1, False), ("his", 5, False)):
        execute(f"""
            private _p = _patient; private _mine = "a"; private _chestLease = "a"; private _ready = {ready}; private _serverNow = 10;
            private _lease = {'[_patient, "usestethoscope", "a"]' if own == "_mine" else '"a"'};
            _patient setVariable ["ACME_chestAccess_leases", createHashMapFromArray [["b", []], ["{'a' if enrolled == 'mine' else 'c'}", []]]];
            {adapt(code).replace("serverTime", "_serverNow")}
            [_yes isEqualTo {str(expect or (own == "_chestLease" and enrolled == "mine")).lower()}, str _yes] call _check;
        """)


def test_airframe_noise_gives_the_chest_back():
    text = source("breathing/functions/fnc_useStethoscope.sqf")
    refused = text[text.index("isEngineOn _mVeh}) exitWith {"):text.index("private _turning = false;")]
    assert '["ace_treatmentFailed", [_medic, _patient, _bodyPart, "ACM_ContinuousAction", "", "", false]] call CBA_fnc_localEvent;' in refused


@pytest.mark.parametrize("tourniquet,fracture,ended", [(-1, -1, []), (7, -1, [7]), (-1, 0, [0]), (7, 9, [7, 9])])
def test_the_reset_ends_the_tourniquet_and_the_fracture_worker(tourniquet, fracture, ended):
    text = source("disability/functions/fnc_resetVariables.sqf")
    end = text.index("} forEach [QGVAR(TourniquetEffects_PFH), QGVAR(Fracture_PFH)];")
    code = adapt(text[text.rindex("\n{", 0, end):text.index(";", end) + 1], "disability")
    execute(f"""
        private _ended = []; CBA_fnc_removePerFrameHandler = {{_ended pushBack (_this select 0);}};
        _patient setVariable ["ACM_disability_TourniquetEffects_PFH", {tourniquet}]; _patient setVariable ["ACM_disability_Fracture_PFH", {fracture}];
        {code}
        [_ended isEqualTo {ended}, str _ended] call _check;
        [(_patient getVariable "ACM_disability_TourniquetEffects_PFH") == -1 && {{(_patient getVariable "ACM_disability_Fracture_PFH") == -1}}, "both can start again"] call _check;
    """)


@pytest.mark.parametrize("number,own,starts", [(-1, [], True), (12, [12], False), (12, [3], True), (12, [], True)])
def test_a_cough_worker_of_the_last_owner_does_not_count(number, own, starts):
    text = source("cbrn/functions/fnc_initHazardUnit.sqf")
    line = next(l for l in text.splitlines() if l.startswith("if (") and "CoughPFH" in l and "exitWith {};" in l)
    execute(f"""
        _patient setVariable ["ACM_CBRN_CoughPFH", {number}]; _patient setVariable ["ACM_CBRN_LocalHandlers", {own}];
        private _started = false; call {{ {adapt(line, "CBRN")} _started = true; }};
        [_started isEqualTo {str(starts).lower()}, str _started] call _check;
    """)


@pytest.mark.parametrize("since", [None, 90])
def test_the_start_of_a_pea_goes_with_the_arrest(since):
    text = source("circulation/XEH_postInit.sqf")
    line = next(l for l in text.splitlines() if "QGVAR(ReversibleCardiacArrest_Time), nil, true]" in l)
    assert text.index(line) < text.index('"Adenosine_IV", false]')
    execute(f"""
        {"" if since is None else f'_patient setVariable ["ACM_circulation_ReversibleCardiacArrest_Time", {since}];'}
        {adapt(line, "circulation")}
        [isNil {{_patient getVariable "ACM_circulation_ReversibleCardiacArrest_Time"}}, "gone"] call _check;
    """)


@pytest.mark.parametrize("pending,receipt,there,answered,hung", [
    (True, False, True, True, False),    # his machine left with the request: the bag comes back
    (True, True, True, True, True),      # it was hung, and only the answer was lost
    (False, False, True, False, False),  # answered long ago
])
def test_a_bag_nobody_answers_for_comes_back(pending, receipt, there, answered, hung):
    text = source("acm_extended/functions/fn_rehangUsedBag.sqf")
    code = text[text.index("[_target2,\"rehangUsedBag\",_args] call ACME_fnc_ownerDispatch;"):]
    execute(f"""
        private _target2 = _patient; private _requestId = "r1"; private _usedId = "u1"; private _record = ["u1", "Blood", 200]; private _bp2 = "leftarm"; private _args = [];
        private _wait = []; private _answers = [];
        ACME_fnc_ownerDispatch = {{}}; CBA_fnc_waitAndExecute = {{_wait = _this;}}; ACME_fnc_rehangUsedBagResult = {{_answers pushBack _this;}};
        private _pending = createHashMap; {'_pending set ["r1", _record];' if pending else ''} _medic setVariable ["ACME_usedRehangPending", _pending];
        private _receipts = createHashMap; {'_receipts set ["r1", [_patient, "r1", true, "u1", _record, "leftarm", "", "bag"]];' if receipt else ''} _patient setVariable ["ACME_usedRehangReceipts", _receipts];
        {adapt(code).replace("uiNamespace", "_medic")}
        [(_wait select 2) > 10, "later than the time in which it can still be hung"] call _check;
        (_wait select 1) call (_wait select 0);
        [count _answers == {int(answered)}, str _answers] call _check;
        {f'[((_answers select 0) select 2) isEqualTo {str(hung).lower()} && {{((_answers select 0) select 3) == "u1"}}, str _answers] call _check;' if answered else ''}
    """)


def test_the_answer_kept_with_the_casualty_is_the_answer_itself():
    """The timer above hands a receipt on as it stands."""
    commit = source("acm_extended/functions/fn_rehangUsedBagCommit.sqf")
    assert "ACME_usedRehangReceipts" in commit and "ACME_rehangUsedBagResult" in commit


@pytest.mark.parametrize("side,ready,turned,opened", [("back", "false", 1, 0), ("front", "false", 0, 1), ("back", "true", 0, 1)])
def test_a_casualty_lying_face_down_is_turned_before_the_scope_opens(side, ready, turned, opened):
    text = source("breathing/functions/fnc_useStethoscope.sqf")
    code = adapt(text[text.index("private _turning = false;"):text.index('[_patient, "activity", "STR_ACM_breathing_Stethoscope_ActionLog"')], "breathing")
    execute(f"""
        private _entryReady = {ready}; private _bodyPart = "body"; private _turned = 0; private _opened = 0;
        ACME_fnc_chestSealCanPhysicalRoll = {{true}}; ACME_fnc_chestSealActualSide = {{"{side}"}}; ACME_fnc_stethoscopeEntryFlip = {{_turned = _turned + 1;}};
        call {{ {code} _opened = 1; }};
        [_turned == {turned} && {{_opened == {opened}}}, str [_turned, _opened]] call _check;
    """)


@pytest.mark.parametrize("cold,away,opened", [("true", 1, 0), ("false", 9, 0), ("false", 1, 1)])
def test_no_scope_for_a_medic_who_went_down_or_away_during_the_turn(cold, away, opened):
    code = body("acm_extended/functions/fn_stethoscopeEntryFlipTick.sqf").replace("isNull objectParent _provider", "true").replace("local _provider", "true")
    code = code.replace("animationState _provider", '""').replace("(_provider distance _patient)", str(away))
    execute(f"""
        private _patientAlive = true; private _alive = true; private _nowTime = 20; private _events = []; private _scopes = 0;
        CBA_fnc_removePerFrameHandler = {{}}; CBA_fnc_localEvent = {{_events pushBack (_this select 0);}}; ace_common_fnc_displayTextStructured = {{}};
        ACME_fnc_chestSealCanPhysicalRoll = {{true}}; ACME_fnc_treatmentPoseStop = {{}}; ACM_breathing_fnc_useStethoscope = {{_scopes = _scopes + 1;}};
        _medic setVariable ["ACE_isUnconscious", {cold}]; _medic setVariable ["ACME_rollProviderToken", "mine"]; _medic setVariable ["ACME_rollProviderSource", "stethoscopeEntry"];
        [[_medic, _patient, "body", 3, "mine", 1.85, 10, 15], 7] call {{ {code} }};
        [_scopes == {opened} && {{("ace_treatmentFailed" in _events) isEqualTo {str(not opened).lower()}}}, str [_scopes, _events]] call _check;
    """)


@pytest.mark.parametrize("by,failed,menu", [("stethoscopeEntry", 0, 0), ("recoveryPosition", 1, 0)])
def test_another_turn_ends_the_auscultation(by, failed, menu):
    code = body("acm_extended/functions/fn_stethoscopeEntryFlipTick.sqf").replace("isNull objectParent _provider", "true").replace("local _provider", "true")
    code = code.replace("animationState _provider", '""').replace("(_provider distance _patient)", "1")
    execute(f"""
        private _patientAlive = true; private _alive = true; private _nowTime = 10; private _ended = 0; private _events = [];
        CBA_fnc_removePerFrameHandler = {{_ended = _ended + 1;}}; CBA_fnc_localEvent = {{_events pushBack (_this select 0);}}; ace_common_fnc_displayTextStructured = {{}};
        ACME_fnc_chestSealCanPhysicalRoll = {{true}}; ACME_fnc_treatmentPoseStop = {{}};
        _medic setVariable ["ACME_rollProviderToken", "later"]; _medic setVariable ["ACME_rollProviderSource", "{by}"]; _medic setVariable ["ACME_treatmentPoseState", [3, "roll", "", 0]];
        [[_medic, _patient, "body", 3, "mine", 1.85, -1, 15], 7] call {{ {code} }};
        [_ended == 1 && {{({{_x == "ace_treatmentFailed"}} count _events) == {failed}}} && {{({{_x == "ACM_core_openMedicalMenu"}} count _events) == {menu}}}, str [_ended, _events]] call _check;
    """)


@pytest.mark.parametrize("second,frame,answer,starts", [
    ("same", 5, "true", 1),     # both clicks of a double click handled in one frame
    ("other", 5, "false", 1),   # another treatment in the very same frame is refused
    ("same", 6, "nil", 2),      # the next frame is a new start
])
def test_a_double_click_in_one_frame_starts_a_treatment_once(second, frame, answer, starts):
    text = source("core/functions/fnc_treatmentNative.sqf")
    guard = text[text.index("private _startedNow ="):text.index("// Consume one of the treatment items if needed")]
    assert text.index("private _startedNow =") > text.index("canTreatCached") and text.index("private _startedNow =") > text.index("if (_treatmentTime == 0)")
    code = adapt(guard, "core").replace("diag_frameNo", "_frame")
    execute(f"""
        private _frame = 5; private _starts = 0;
        private _start = {{ {code} _starts = _starts + 1; nil }};
        [_medic, _patient, "leftarm", "UseSyringe_10"] call _start;
        _frame = {frame};
        private _answer = [_medic, _patient, "leftarm", "{'UseSyringe_10' if second == 'same' else 'FieldDressing'}"] call _start;
        [_starts == {starts}, format ["%1 starts", _starts]] call _check;
        [{'isNil "_answer"' if answer == 'nil' else f'!isNil "_answer" && {{_answer isEqualTo {answer}}}'}, "what the caller is told"] call _check;
    """)


@pytest.mark.parametrize("name,frame,goes_on", [("RecoveryPosition", 5, 0), ("FieldDressing", 5, 1), ("RecoveryPosition", 6, 1)])
def test_the_second_click_of_a_double_click_leaves_the_running_treatment_alone(name, frame, goes_on):
    """The wrapper ended the first click's pose before the guard in the native part could answer: the bar flashed and closed."""
    text = source("core/overrides/fnc_treatment.sqf")
    head = text[text.index("params ["):text.index("private _animationsEnabled")]
    assert text.index("private _startedNow") < text.index("ACME_assessmentReturn") < text.index("ACME_fnc_treatmentPoseStop")
    code = adapt(head, "core").replace("diag_frameNo", "_frame")
    execute(f"""
        private _frame = {frame}; private _went = 0;
        _medic setVariable ["ACM_core_treatmentStart", [5, [_medic, _patient, "Head", "RecoveryPosition"]]];
        private _answer = [_medic, _patient, "Head", "{name}"] call {{ {code} _went = _went + 1; "went on" }};
        [_went == {goes_on} && {{_answer isEqualTo {'"went on"' if goes_on else 'true'}}}, str [_went, _answer]] call _check;
    """)


@pytest.mark.parametrize("rides,stops,resumes", [("true", 1, 0), ("false", 0, 1)])
def test_a_raise_ends_when_he_is_loaded_into_a_vehicle(rides, stops, resumes):
    code = adapt(source("acm_extended/functions/fn_headElevTryResume.sqf").replace("!isNull objectParent _patient", rides)
                 .replace("!isNull attachedTo _patient", "false").replace("serverTime", "20"), "acm_extended")
    execute(f"""
        private _nowTime = 20; private _serverNow = 20; private _stops = []; private _resumes = 0; private _later = 0;
        CBA_fnc_waitAndExecute = {{_later = _later + 1;}}; ACM_core_fnc_cprActive = {{false}};
        ACME_fnc_headElevateStop = {{_stops pushBack (_this select 2);}}; ACME_fnc_headElevResume = {{_resumes = _resumes + 1;}};
        {{_patient setVariable [_x, true];}} forEach ["ACME_headElev_ResumePending", "ACME_headElev_Suspended", "ACME_headElevated"];
        _patient setVariable ["ACME_headElev_poseToken", "one"];
        [_patient, "one"] call {{ {code} }};
        [count _stops == {stops} && {{_resumes == {resumes}}} && {{_later == 0}} && {{!(false in _stops)}}, str [_stops, _resumes, _later]] call _check;
    """)
    # loaded while he sits raised, with no resume under way: his watcher ends it
    watch = source("acm_extended/functions/fn_headElevWatch.sqf")
    ends = watch.index("if (!isNull objectParent _patient) exitWith {[objNull, _patient, true] call ACME_fnc_headElevateStop;};")
    assert watch.index('if !(_patient getVariable ["ACME_headElevated", false]) exitWith {', watch.index("private _pfh = [{")) < ends < watch.index("private _hold =")


@pytest.mark.parametrize("accepted,lifts,again", [("true", 1, 0), ("false", 0, 1)])
def test_the_provider_lifts_only_when_the_casualty_does(accepted, lifts, again):
    code = body("acm_extended/functions/fn_headElevResume.sqf").replace("getPosASL _patient", "[0,0,0]").replace("getDir _patient", "0")
    code = code.replace("isNull _headProp", "true").replace("backpack _patient", '"Pack"')
    execute(f"""
        private _alive = true; private _patientAlive = true; private _sent = []; private _later = 0;
        CBA_fnc_waitAndExecute = {{_later = _later + 1;}}; ACME_fnc_ownerDispatch = {{_sent pushBack (_this select 1);}};
        ACME_fnc_chestAccessVestRestore = {{}}; ACME_fnc_headElevPropApply = {{}}; ACME_fnc_headElevApplyTilt = {{{accepted}}};
        {{_patient setVariable [_x, true];}} forEach ["ACME_headElevated", "ACME_headElev_Suspended", "ACME_headElev_manualCarrierBorrowed"];
        _patient setVariable ["ACME_manualPlateCarrierProvider", _medic];
        [_patient] call {{ {code} }};
        [count _sent == {lifts} && {{_later == {again}}}, str [_sent, _later]] call _check;
        [(_patient getVariable "ACME_headElev_Suspended") isEqualTo {str(not lifts).lower()}, "suspended"] call _check;
    """)


def test_a_window_on_the_casualtys_own_machine_sees_every_change():
    bump = body("acm_extended/functions/fn_thoraBumpVer.sqf")
    execute(f"""
        _medic setVariable ["ACME_thora_verSeen", 4]; _patient setVariable ["ACME_thora_ver", 4];
        [_patient] call {{ {bump} }};
        [(_patient getVariable "ACME_thora_ver") == 5, "one version on"] call _check;
        [(_medic getVariable "ACME_thora_verSeen") == 4, "not seen before it was drawn"] call _check;
    """)
    tick = source("acm_extended/functions/fn_thoraTick.sqf")
    seen = tick.index('uiNamespace setVariable ["ACME_thora_verSeen", _tv];')
    assert seen < tick.index("[] call ACME_fnc_thoraRender;", seen)


@pytest.mark.parametrize("first,second,marked", [("left", "right", 1), ("right", "left", 1), ("left", "left", 0)])
def test_tubes_on_both_sides_make_a_surgical_casualty_on_his_own_machine(first, second, marked):
    commit = body("acm_extended/functions/fn_thoraSideStateCommit.sqf")
    execute(f"""
        private _marks = 0; ACME_fnc_surgicalCasualtyCommit = {{_marks = _marks + 1;}}; ACME_fnc_clinicalEpoch = {{0}};
        private _commit = {{ {commit} }};
        [_patient, "{first}", "tube", true] call _commit;
        [_marks == 0, "one tube"] call _check;
        [_patient, "{second}", "tube", true] call _commit;
        [_marks == {marked}, format ["%1 marks", _marks]] call _check;
    """)
    assert "surgicalCasualtyCommit" not in source("acm_extended/functions/fn_thoraMouseDown.sqf")


@pytest.mark.parametrize("credit,given,usable,fio2,left", [
    (0, 1.5, "true", 95, 1.0),       # the tank is on this machine: its answer is in before the breath is counted
    (0, 0, "true", 21, 0),           # the answer is still under way (a tank on another machine)
    (0, 1.5, "false", 21, 1.5),      # it answered that nothing can be used
    (0.8, 1.5, "true", 95, 0.3),     # enough paid already: nothing is drawn
])
def test_oxygen_drawn_for_a_breath_counts_for_that_breath(credit, given, usable, fio2, left):
    code = body("acm_extended/functions/fn_ventOxygenUse.sqf")
    execute(f"""
        private _usable = true; private _draws = 0;
        ACME_fnc_ventOxygenState = {{[true, _usable]}};
        ACME_fnc_setVarNetApprox = {{params ["_o", "_n", "_v"]; _o setVariable [_n, _v];}};
        ACME_fnc_ventOxygenTick = {{_draws = _draws + 1; _usable = {usable}; _patient setVariable ["ACME_vent_o2Credit", {credit} + {given}];}};
        _patient setVariable ["ACME_vent_o2Credit", {credit}];
        private _got = [_patient, 0.5338, 95] call {{ {code} }};
        [_got == {fio2}, format ["%1 percent", _got]] call _check;
        [abs ((_patient getVariable "ACME_vent_o2Credit") - {left}) < 0.01, format ["%1 l left", _patient getVariable "ACME_vent_o2Credit"]] call _check;
        [_draws == {0 if credit else 1}, "one draw at most"] call _check;
    """)


@pytest.mark.parametrize("after,kept", [(1, 2), (2, 2), (3, 3)])
def test_a_finished_battery_swap_stays_finished(after, kept):
    text = source("acm_extended/functions/fn_ventBatteryRequest.sqf")
    start = text.index('                private _current = _medic getVariable ["ACME_vent_batterySwapEscrow", createHashMap];')
    code = adapt(text[start:text.index("            };\n        };\n    } forEach keys _escrows;", start)], "acm_extended")
    execute(f"""
        private _request = [_patient, _medic, "swap1"]; private _decision = [true, "", 0];
        _medic setVariable ["ACME_vent_batterySwapEscrow", createHashMapFromArray [["swap1", [_request, {after}, _decision]]]];
        {code}
        private _state = ((_medic getVariable "ACME_vent_batterySwapEscrow") get "swap1") select 1;
        [_state == {kept}, format ["state %1", _state]] call _check;
    """)


def test_the_transfusion_menu_comes_back_after_a_bag_was_taken_off():
    text = source("circulation/functions/fnc_TransfusionMenu_RemoveBag.sqf")
    done = text[text.index('uiNamespace setVariable ["ACME_txRemovePending", _requestId];'):]
    # the answer opens the menu again, for a casualty on this machine inside the request itself
    assert done.index("closeDialog 0;") < done.index('"transfusionRemoveBag"') < done.index("}, {")
    assert "openTransfusionMenu" in source("acm_extended/functions/fn_transfusionRemoveBagResult.sqf")
