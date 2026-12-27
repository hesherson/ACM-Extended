"""Run the CPR controller and ACE effects hook with simulated stamina inputs."""
import pytest

from test_cpr_lifecycle import ROOT, execute
from test_menu_death_lifecycle import adapt


def ace_loop(scenario):
    effects = (ROOT / "addons/core/overrides/fnc_handleEffects_AF.sqf").read_text(encoding="utf-8")
    # Run the production hook at ACE's post-recovery boundary, before sound and rendering.
    hook = adapt(effects.split("// - Audible effects")[0])
    assert "ACM_circulation_fnc_cprStamina" in hook
    execute('''
        ace_advanced_fatigue_enabled = true;
        ace_advanced_fatigue_performanceFactor = 1;
        ace_advanced_fatigue_recoveryFactor = 1;
        ace_advanced_fatigue_loadFactor = 1;
        private _maximum = 3750;
        ace_advanced_fatigue_anReserve = _maximum;
        ace_advanced_fatigue_anReservePercentage = 1;
        private _effects = {
    ''' + hook + '''
            _unit setVariable ["ace_advanced_fatigue_aimFatigue", _fatigue];
        };
        private _aceTick = {
            ace_advanced_fatigue_anReservePercentage = ace_advanced_fatigue_anReserve / _maximum;
            [_medic, 1 - ace_advanced_fatigue_anReservePercentage, false, 0, 0] call _effects;
        };
    ''' + scenario)


def test_ace_reserve_and_effects_after_stationary_recovery():
    ace_loop('''
        call _start; call _enter;
        for "_i" from 1 to 240 do {
            CBA_missionTime = CBA_missionTime + 1;
            // Simulate positive idle recovery between calls, including at exhaustion.
            ace_advanced_fatigue_anReserve = (ace_advanced_fatigue_anReserve + 30) min _maximum;
            call _aceTick; call _tick;
            private _expected = 1 - _i / 240;
            [abs (ace_advanced_fatigue_anReserve / _maximum - _expected) < 0.0001, str _i] call _check;
            [abs ((_medic getVariable "ace_advanced_fatigue_aimFatigue") - (1 - _expected)) < 0.0001, "effects"] call _check;
        };
        [_engineFatigue == 0, "double charged Arma"] call _check;
        call _cancel;
        ace_advanced_fatigue_anReserve = 300;
        CBA_missionTime = CBA_missionTime + 1; call _aceTick;
        [ace_advanced_fatigue_anReserve == 300, "recovery blocked after stop"] call _check;
    ''')


@pytest.mark.parametrize("settings,remaining", [
    ("", 0.5),
    ("ace_advanced_fatigue_performanceFactor = 3;", 1 - 0.5 / 2**0.5),
    ("ace_advanced_fatigue_recoveryFactor = 3;", 1 - 0.5 / 2**0.5),
    ('_medic setVariable ["ace_advanced_fatigue_performanceFactor", 3];', 1 - 0.5 / 2**0.5),
    ('_medic setVariable ["ace_movement_totalLoad",500]; ace_advanced_fatigue_loadFactor = 2;', 1 - 0.5 * 2**0.5),
    ("_gearMass = 700; ace_advanced_fatigue_loadFactor = 0;", 0.5),
    ("_gearMass = 900; ace_advanced_fatigue_loadFactor = 5; ace_advanced_fatigue_recoveryFactor = 0;", 0.1),
    ("ACM_circulation_cprStaminaRate = 0.1;", 0.8),
    ("ACM_circulation_cprStaminaRate = 0;", 1),
    ("ACM_circulation_cprDrainStamina = false;", 1),
    ("ACM_circulation_cprFatigueEnabled = false;", 0.5),
])
def test_two_minutes_with_live_settings(settings, remaining):
    ace_loop(settings + f'''
        call _start; call _enter;
        CBA_missionTime = CBA_missionTime + 120;
        call _tick; call _aceTick; call _aceTick;
        private _left = ace_advanced_fatigue_anReserve / _maximum;
        [_left > 0 && {{abs (_left - {remaining}) < 0.0001}}, str _left] call _check;
    ''')


def test_ace_partial_reserve_pause_resume_and_loss_of_control():
    ace_loop('''
        _maximum = 800;
        ace_advanced_fatigue_anReserve = 400; call _aceTick;
        call _start; call _enter;
        CBA_missionTime = CBA_missionTime + 60; call _aceTick;
        [abs (ace_advanced_fatigue_anReserve - 200) < 0.01, "wrong starting capacity"] call _check;
        ["ACM_circulation_CPRToggle_MouseID"] call _key; call _tick;
        CBA_missionTime = CBA_missionTime + 90;
        ace_advanced_fatigue_anReserve = 640; call _aceTick;
        [ace_advanced_fatigue_anReserve == 640, "charged pause"] call _check;
        ["ACM_circulation_CPRToggle_MouseID"] call _key; call _tick;
        CBA_missionTime = CBA_missionTime + 12; call _aceTick;
        [abs (ace_advanced_fatigue_anReserve - 600) < 0.01, "lost rest"] call _check;
        ACE_player = parsingNamespace;
        CBA_missionTime = CBA_missionTime + 12; call _aceTick;
        [abs (ace_advanced_fatigue_anReserve - 600) < 0.01, "charged wrong player"] call _check;
    ''')


@pytest.mark.parametrize("settings,spent", [
    ("", 0.5), ("_drainCoef = 0.5;", 0.25), ("_drainCoef = 0;", 0),
    ("_engineStaminaEnabled = false;", 0), ("ACM_circulation_cprDrainStamina = false;", 0),
])
def test_vanilla_stamina(settings, spent):
    execute(settings + f'''
        call _start; call _enter;
        CBA_missionTime = CBA_missionTime + 60; call _tick;
        [abs (_engineFatigue - {spent / 2}) < 0.0001, "minute one"] call _check;
        _engineFatigue = 0;
        CBA_missionTime = CBA_missionTime + 60; call _tick;
        [abs (_engineFatigue - {spent}) < 0.0001, "minute two"] call _check;
    ''')


def test_vanilla_idle_regeneration_during_compressions_and_after_pause():
    execute('''
        call _start; call _enter;
        for "_i" from 1 to 5 do {
            _engineFatigue = 0;
            CBA_missionTime = CBA_missionTime + 0.125; call _tick;
            [abs (_engineFatigue - _i / 1920) < 0.00001, "subsecond stamina"] call _check;
        };
        ["ACM_circulation_CPRToggle_MouseID"] call _key; call _tick;
        _engineFatigue = 0;
        CBA_missionTime = CBA_missionTime + 2; call _tick;
        [_engineFatigue == 0, "spent while paused"] call _check;
        ["ACM_circulation_CPRToggle_MouseID"] call _key; call _tick;
        [_engineFatigue == 0, "billed the pause on resume"] call _check;
        CBA_missionTime = CBA_missionTime + 0.125; call _tick;
        [abs (_engineFatigue - 1 / 1920) < 0.00001, "lost recovery on resume"] call _check;
    ''')
