"""Run provider, monitor and patient-owner CPR paths with simulated time in SQF-VM."""
import pytest

from test_b282_resuscitation_owner import worker_setup
from test_b452_cpr_etco2 import quality, etco2
from test_cpr_lifecycle import execute as controller
from test_menu_death_lifecycle import execute


def test_only_active_compressions_cost_effort_and_the_warning_does_not_repeat():
    controller('''
        call _start; call _enter;
        private _capacity = {_medic getVariable ["ACM_circulation_cprCapacity", 1]};
        [call _capacity == 1, "entry"] call _check;
        CBA_missionTime = CBA_missionTime + 60; call _tick;
        [abs ((call _capacity) - 0.91) < 0.001, "minute one"] call _check;
        CBA_missionTime = CBA_missionTime + 60; call _tick;
        [abs ((call _capacity) - 0.64) < 0.001, "minute two"] call _check;
        CBA_missionTime = CBA_missionTime + 60; call _tick;
        [abs ((call _capacity) - 0.20) < 0.001, "minute three"] call _check;
        [{_x == "CPR_Rotate"} count _texts == 1, "rotation warning"] call _check;
        ["ACM_circulation_CPRToggle_MouseID"] call _key; call _tick;
        CBA_missionTime = CBA_missionTime + 45; call _tick;
        _engineFatigue = 0; // Arma recovers movement stamina during rest.
        ["ACM_circulation_CPRToggle_MouseID"] call _key; call _tick;
        [abs ((call _capacity) - 0.80) < 0.001, "partial recovery"] call _check;
        call _cancel; call _freed;
        call _start; call _enter;
        [call _capacity < 0.9, "restart erased fatigue"] call _check;
        call _cancel; CBA_missionTime = CBA_missionTime + 90;
        call _start; call _enter;
        [call _capacity == 1, "full recovery"] call _check;
    ''')


@pytest.mark.parametrize("ace,engine,expected", [
    ("true", 0, 0.8), ("false", 0, 1), ("false", 1, 0.2),
])
def test_stamina_at_entry(ace, engine, expected):
    controller(f'''
        ace_advanced_fatigue_enabled = {ace};
        _engineFatigue = {engine};
        _medic setVariable ["ace_advanced_fatigue_aimFatigue", 0.5];
        call _start; call _enter;
        private _factor = _medic getVariable ["ACM_circulation_cprCapacity", 1];
        [abs (_factor - {expected}) < 0.001, str _factor] call _check;
    ''')


def test_ace_fatigue_is_sampled_during_cpr_without_resting_while_kneeling():
    controller('''
        ace_advanced_fatigue_enabled = true;
        _medic setVariable ["ace_advanced_fatigue_aimFatigue", 0];
        call _start; call _enter;
        _medic setVariable ["ace_advanced_fatigue_aimFatigue", 0.75];
        CBA_missionTime = CBA_missionTime + 1; call _tick;
        [abs ((_medic getVariable ["ACM_circulation_cprCapacity",1]) - 0.55) < 0.001, "missed stamina drop"] call _check;
        _medic setVariable ["ace_advanced_fatigue_aimFatigue", 0];
        CBA_missionTime = CBA_missionTime + 45; call _tick;
        [abs ((_medic getVariable ["ACM_circulation_cprCapacity",1]) - 0.2) < 0.001, "rested during CPR"] call _check;
        [(_medic getVariable "ace_advanced_fatigue_aimFatigue") == 0, "overwrote ACE"] call _check;
    ''')


def test_personal_workload_independent_of_patient_and_other_providers():
    controller('''
        ACM_circulation_cprEnduranceSeconds = 60;
        ACM_circulation_cprRecoverySeconds = 30;
        ACM_circulation_cprFatigueFloor = 0;
        call _start; call _enter;
        CBA_missionTime = CBA_missionTime + 60; call _tick;
        [(_medic getVariable ["ACM_circulation_cprCapacity",1]) == 0, "floor"] call _check;
        private _other = parsingNamespace;
        [_other,-1] call ACM_circulation_fnc_cprEffort;
        [(_other getVariable ["ACM_circulation_cprCapacity",1]) == 1, "inherited fatigue"] call _check;
        CBA_missionTime = CBA_missionTime + 15;
        [_medic,-1] call ACM_circulation_fnc_cprEffort;
        [(_medic getVariable ["ACM_circulation_cprCapacity",1]) == 0.75, "recovery rate"] call _check;
        ACM_circulation_cprFatigueEnabled = false;
        call _tick;
        [(_medic getVariable ["ACM_circulation_cprCapacity",0]) == 1, "disable"] call _check;
    ''')


@pytest.mark.parametrize("role_limits,fatigue,scale,expected", [
    ("true", "true", 1, 0.275), ("false", "true", 1, 0.5),
    ("false", "false", 1, 1), ("false", "true", 0.6, 0.3),
    ("false", "true", 2, 0.5),
])
def test_monitor_reads_provider_capacity(role_limits, fatigue, scale, expected):
    execute(quality(0, 60, f'''
        ACM_circulation_cprQualityFloor = 0;
        ACM_circulation_cprRoleLimits = {role_limits};
        ACM_circulation_cprFatigueEnabled = {fatigue};
        ACM_circulation_cprQualityMultiplier = {scale};
        _medic setVariable ["ACM_circulation_cprCapacity",0.5];
    ''') + etco2("_q") + f'''
        [abs (_co2 - {4 + 16 * expected}) < 0.001, str _co2] call _check;
    ''')


@pytest.mark.parametrize("role,since,capacity,settings,expected", [
    (1, 0, 1, "", 0.5),
    (1, 60, 0.49, "", 0.5),
    (1, 60, 0.9, "", 0.72),
    (1, 60, 0.2, "ACM_circulation_cprQualityFloor = 0.62;", 0.62),
    (1, 60, 0.2, "ACM_circulation_cprQualityFloor = 0;", 0.16),
    (0, 60, 0.2, "ACM_circulation_cprQualityFloor = 0.9;", 0.55),
    (1, 60, 0.2, "ACM_circulation_cprQualityMultiplier = 0.5;", 0.4),
    (2, 60, 0.2, "ACM_circulation_cprQualityMultiplier = 0;", 0),
    (0, 60, 0.2, "ACM_circulation_cprQualityFloor = 0.9; ACM_circulation_cprRoleLimits = false;", 0.9),
    (1, 60, 0.2, "ACM_circulation_cprFatigueEnabled = false;", 0.8),
])
def test_active_quality_floor(role, since, capacity, settings, expected):
    execute(quality(role, since, settings + f'''
        _medic setVariable ["ACM_circulation_cprCapacity", {capacity}];
    ''') + etco2("_q") + f'''
        [abs (_q - {expected}) < 0.001, str _q] call _check;
        [abs (_co2 - {4 + 16 * expected}) < 0.001, str _co2] call _check;
    ''')


def test_patient_owner_applies_capacity_and_role_exactly_once():
    # Observe the computed chance before the random draw, keeping the native worker.
    marker = "if (_chance > 0.1"
    worker = worker_setup()
    assert marker in worker
    execute(worker.replace(marker, "_observed = _chance; " + marker) + '''
        private _observed = -1;
        CBA_missionTime = 620;
        ace_medical_treatment_fnc_isMedic = {false};
        call _tickClinical;
        private _basic = _observed;
        [_basic > 0, "no baseline"] call _check;
        ACM_circulation_cprRoleLimits = false;
        call _tickClinical;
        private _doctor = _observed;
        [abs (_doctor / _basic - 2.75) < 0.001, "training"] call _check;
        _medic setVariable ["ACM_circulation_cprCapacity",0.4];
        call _tickClinical;
        [abs (_observed / _doctor - 0.4) < 0.001, "capacity"] call _check;
        ACM_circulation_cprFatigueEnabled = false;
        ACM_circulation_CPREffectiveness = 0.5;
        call _tickClinical;
        [abs (_observed / _doctor - 0.5) < 0.001, "effectiveness"] call _check;
    ''')
