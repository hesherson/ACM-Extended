"""B452: too much midazolam or propofol stops the breathing, once for each new dose, and only past the drug's own limit."""
import re

import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

ADDONS = F.parents[1]
TICK = code(F / "fn_medicationToxicityTick.sqf")
# [maxDose, maxEffectDose, weightEffect] as ACM_Medication has them (acm_extended/config.cpp, core/ACM_Medication.hpp)
LIMITS = '[["Midazolam", [30, 10, 0]], ["Midazolam_IV", [30, 5, 0]], ["Propofol_IV", [400, 100, 1]]]'


def tick(on_board, generation, fired="-1", syndrome=0):
    """on_board: [class, how many times its reference dose is in the body]"""
    body = TICK
    for old, new in (("isNull _patient", "false"), ('private _cfg = configFile >> "ACM_Medication" >> "Medications" >> _x;', "private _cfg = _limits getOrDefault [_x, [0, 0, 0]];"),
                     ('getNumber (_cfg >> "maxDose")', "(_cfg select 0)"), ('getNumber (_cfg >> "maxEffectDose")', "(_cfg select 1)"),
                     ('getNumber (_cfg >> "weightEffect")', "(_cfg select 2)"), ("GET_BODYWEIGHT(_patient)", "83"), ("IDEAL_BODYWEIGHT", "83"),
                     ("ACM_ROUTE_IV", "1"), ("ACM_ROUTE_IM", "0")):
        assert old in body, old
        body = body.replace(old, new)
    # (the VM has no random [low, middle, high]: the middle)
    body = re.sub(r"random \[(-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]", r"\2", body)
    return f"""
        private _patientAlive = true; private _limits = createHashMapFromArray {LIMITS};
        private _body = createHashMapFromArray {on_board}; private _given = []; private _marked = [];
        _patient setVariable ["ace_medical_medications", [["x"]]];
        _patient setVariable ["ACME_medicationGenerations", createHashMapFromArray {generation}];
        _patient setVariable ["ACME_medicationToxicityFired", createHashMapFromArray [["midazolam", {fired}], ["Propofol_IV", {fired}]]];
        ACME_fnc_medicationCountCompat = {{if ("Overdose_" in (_this select 1)) then {{{syndrome}}} else {{_body getOrDefault [_this select 1, 0]}}}};
        ACME_fnc_medicationToxicityFiredCommit = {{_marked pushBack [_this select 2, _this select 3]; _patient getVariable "ACME_medicationToxicityFired"}};
        ace_medical_status_fnc_addMedicationAdjustment = {{_given pushBack _this;}};
        [_patient] call {{{adapt(body, 'circulation')}}};
    """


STOPS = '&& {((_given select 0) select 9) <= -40} && {((_given select 0) select 10) <= -0.9}'


@pytest.mark.parametrize("on_board, family, name, lasts", [
    ('[["Midazolam_IV", 6.5]]', "midazolam", "Overdose_Midazolam", 900),  # 32.5 mg in a vein
    ('[["Midazolam", 3.3]]', "midazolam", "Overdose_Midazolam", 900),  # 33 mg into a muscle
    ('[["Midazolam", 2], ["Midazolam_IV", 2.5]]', "midazolam", "Overdose_Midazolam", 900),  # 20 mg and 12.5 mg: both ways fill one limit
    ('[["Propofol_IV", 4.3]]', "Propofol_IV", "Overdose_Propofol", 300),  # 430 mg
])
def test_past_its_limit_the_breathing_stops(on_board, family, name, lasts):
    execute(tick(on_board, f'[["{family}", 1]]') + f"""
        [count _given == 1 && {{((_given select 0) select 1) == "{name}"}} && {{((_given select 0) select 3) == {lasts}}} {STOPS}
            && {{_marked isEqualTo [["{family}", 1]]}}, str [_given, _marked]] call _check;
    """)


@pytest.mark.parametrize("on_board, generation", [
    ('[["Midazolam_IV", 6]]', '[["midazolam", 1]]'),  # 30 mg: at the limit, not past it
    ('[["Midazolam", 3]]', '[["midazolam", 1]]'),
    ('[["Propofol_IV", 2]]', '[["Propofol_IV", 1]]'),  # an induction dose
    ('[["Propofol_IV", 4]]', '[["Propofol_IV", 1]]'),
    ('[["Midazolam_IV", 3], ["Propofol_IV", 3]]', '[["midazolam", 1], ["Propofol_IV", 1]]'),  # each drug has its own limit
])
def test_within_its_limit_nothing_happens(on_board, generation):
    execute(tick(on_board, generation) + '[_given isEqualTo [] && {_marked isEqualTo []}, str _given] call _check;')


def test_one_overdose_for_each_new_dose():
    # the same dose is not counted again, and nothing is stacked on an overdose that still runs
    execute(tick('[["Propofol_IV", 5]]', '[["Propofol_IV", 2]]', fired="2") + '[_given isEqualTo [], "the same dose again"] call _check;')
    execute(tick('[["Propofol_IV", 5]]', '[["Propofol_IV", 3]]', fired="2", syndrome=0.6) + '[_given isEqualTo [], "stacked"] call _check;')
    execute(tick('[["Propofol_IV", 5]]', '[["Propofol_IV", 3]]', fired="2") + '[count _given == 1, "a new dose on top"] call _check;')


def test_a_dose_is_counted_under_its_family():
    exposure = code(F / "fn_medicationExposure.sqf")
    assert 'case (_class in ["Midazolam","Midazolam_IV"]): {"midazolam"};' in exposure
    assert '["midazolam","Midazolam_IV","Overdose_Midazolam",["Midazolam","Midazolam_IV"]]' in TICK
    assert '["Propofol_IV","Propofol_IV","Overdose_Propofol",["Propofol_IV"]]' in TICK


def test_the_rest_of_the_mod_knows_the_two_overdoses():
    known = code(ADDONS / "circulation/functions/fnc_isOverdosed.sqf")
    assert '"Overdose_Midazolam"' in known and '"Overdose_Propofol"' in known
    watched = code(ADDONS / "circulation/functions/fnc_handleOverdose.sqf")
    for name in ("Midazolam", "Midazolam_IV", "Propofol_IV"):
        assert f'"{name}"' in watched


def test_the_limits_are_the_ones_in_the_config():
    # what LIMITS above says; a change of a limit there must be a decision, not an accident
    extended = (F.parent / "config.cpp").read_text(encoding="utf-8", errors="replace")
    midazolam = extended[extended.index("class Midazolam_IV: ACM_IV_Medication {"):]
    assert "maxDose = 30;" in midazolam[:1500] and "maxEffectDose = 5;" in midazolam[:1500]
    propofol = extended[extended.index("class Propofol_IV: ACM_IV_Medication {"):]
    assert "maxDose = 400;" in propofol[:1500] and "maxEffectDose = 100;" in propofol[:1500]
    core = (ADDONS / "core/ACM_Medication.hpp").read_text(encoding="utf-8", errors="replace")
    muscle = core[core.index("class Midazolam: ACM_IM_Medication {"):]
    assert "maxDose = 30;" in muscle[:400] and "maxEffectDose = 10;" in muscle[:400]
