"""B452: a chest that was needled too often breathes worse, as its leak says, and never dies of that alone."""
import re

import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

ADDONS = F.parents[1]
STATE = code(ADDONS / "breathing/functions/fnc_getBreathingState.sqf")
TICK = code(F / "fn_ncdAirLeakTick.sqf")


def state(leak, before=""):
    return f"""
        {{_patient setVariable [_x, 0];}} forEach ["ACM_breathing_Hemothorax_Fluid", "ACM_breathing_Pneumothorax_State", "ACM_circulation_Overload_Volume"];
        _patient setVariable ["ACM_breathing_TensionPneumothorax_State", false]; _patient setVariable ["ACM_breathing_Hardcore_Pneumothorax", false];
        _patient setVariable ["ACM_CBRN_BreathingAbility_State", 1]; _patient setVariable ["ace_medical_inCardiacArrest", false];
        _patient setVariable ["ACME_ncd_leak", {leak}]; {before}
        private _s = [_patient] call {{{adapt(STATE, 'breathing')}}};
    """


@pytest.mark.parametrize("leak, breathing", [(0, 1), (0.25, 0.97), (0.5, 0.94), (1, 0.88), (3, 0.88)])
def test_the_leak_takes_up_to_twelve_percent_of_the_breathing(leak, breathing):
    execute(state(leak) + f'[abs (_s - {breathing}) < 0.0005, str _s] call _check;')


def test_it_stacks_under_what_else_is_wrong_with_the_chest():
    execute(state(1, '_patient setVariable ["ACM_breathing_Pneumothorax_State", 2];') + '[abs (_s - 0.8 * 0.88) < 0.0005, str _s] call _check;')


@pytest.mark.parametrize("before, breathing", [
    ('missionNamespace setVariable ["ACME_sys_ncdLeak", false];', 1),  # the leak is switched off for this mission
    ('ACME_ncd_leakMaxPenalty = 0.3;', 0.7), ('ACME_ncd_leakMaxPenalty = -1;', 1), ('ACME_ncd_leakMaxPenalty = 5;', 0),
])
def test_switch_and_number(before, breathing):
    execute(state(1, before) + f'[abs (_s - {breathing}) < 0.0005, str _s] call _check;')


def test_a_full_leak_alone_leaves_him_awake():
    lines = dict(re.findall(r"#define ACM_OXYGEN_(\w+) (\d+)", (ADDONS / "main/script_macros.hpp").read_text()))
    worst = 99 * (1 - 0.12)
    assert worst > int(lines["VISION"]) > int(lines["UNCONSCIOUS"]) > int(lines["DEATH"])
    # the 45 % that was written beside the leak, and never used, would have ended under the line at which he dies
    assert 99 * (1 - 0.45) < int(lines["DEATH"])


def test_one_place_works_the_penalty_out():
    assert '"ACME_ncd_leakMaxPenalty", 0.12' in STATE
    assert "ACME_ncd_breathPenalty" not in TICK and "ACME_ncd_leakMaxPenalty" not in TICK
    # nothing else holds a copy of it
    for path in list(ADDONS.rglob("*.sqf")) + list((ADDONS.parent / "tools/qa/missions").rglob("*.sqf")):
        assert "ncd_breathpenalty" not in path.read_text(encoding="utf-8", errors="replace").lower(), path
    # a chest tube empties the leak, and with it the penalty
    assert '_patient setVariable ["ACME_ncd_leak", 0, true];' in TICK
