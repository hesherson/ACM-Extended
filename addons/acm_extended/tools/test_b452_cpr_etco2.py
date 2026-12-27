"""B452: during CPR the EtCO2 follows how good the compressions are, and is the same number on every machine."""
import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

ADDONS = F.parents[1]
QUALITY = code(F / "fn_cprQuality.sqf")
ETCO2 = code(ADDONS / "breathing/functions/fnc_getEtCO2.sqf")


def swap(text, pairs):
    for old, new in pairs:
        assert old in text, old
        text = text.replace(old, new)
    return text


def quality(skill, since, before=""):
    """skill: 0 other, 1 medic, 2 doctor; since: seconds of compressions, or None for compressions without a session"""
    body = swap(QUALITY, [("isNull _medic", "(!_present)")])
    row = "[]" if since is None else f'[_medic, "t", 1, 2, 3, 4, 5, true, {100 - since}, 0, -1]'
    return f"""
        private _present = true; private _alive = true; CBA_missionTime = 100;
        ace_medical_treatment_fnc_isMedic = {{{skill} >= (_this select 1)}};
        _patient setVariable ["ace_medical_CPR_provider", _medic]; _patient setVariable ["ACME_resus_cpr", {row}];
        {before}
        private _q = [_patient] call {{{adapt(body)}}};
    """


@pytest.mark.parametrize("skill, since, expected", [
    (2, 0, 0.5), (2, 30, 0.75), (2, 60, 1), (2, 600, 1),  # a doctor: the first minute builds up
    (1, 0, 0.4), (1, 60, 0.8), (0, 0, 0.275), (0, 60, 0.55),  # a medic, somebody else
    (1, None, 0.8),  # compressions without a session count as going on for long
])
def test_who_compresses_and_for_how_long_without_floor(skill, since, expected):
    execute(quality(skill, since, 'ACM_circulation_cprQualityFloor = 0;') +
            f'[abs (_q - {expected}) < 0.0005, str _q] call _check;')


@pytest.mark.parametrize("before", ["_present = false;", "_alive = false;", '_medic setVariable ["ACE_isUnconscious", true];'])
def test_nobody_compresses(before):
    execute(quality(2, 60, before) + '[_q == 0, str _q] call _check;')


def test_the_session_of_somebody_else_is_not_his():
    # the row still names the one before him: his own time is not known, so it is not held against him
    execute(quality(2, 0, '_patient setVariable ["ACME_resus_cpr", [_patient, "t", 1, 2, 3, 4, 5, true, 100, 0, -1]];') + '[_q == 1, str _q] call _check;')


def test_the_numbers_belong_to_the_mission():
    execute(quality(0, 0, 'ACME_cpr_qualitySkill = [0.9, 0.95, 1]; ACME_cpr_qualityBuild = [1, 60];') + '[abs (_q - 0.9) < 0.0005, str _q] call _check;')


def etco2(q, airway=1, breathing=1, volume=6, bad=0, compressing="true"):
    body = swap(ETCO2, [
        ("isNull _patient", "false"), ("GET_AIRWAYSTATE(_patient)", str(airway)), ("GET_BREATHINGSTATE(_patient)", str(breathing)),
        ("GET_EFF_BLOOD_VOLUME(_patient)", str(volume)), ("GET_HEART_RATE(_patient)", "_heartRate"), ("IN_CRDC_ARRST(_patient)", "true"),
        ("GET_RESPIRATION_RATE(_patient)", "0"), ("IS_UNCONSCIOUS(_patient)", "true"),
        ("alive (_patient getVariable [QACEGVAR(medical,CPR_provider), objNull])", "_compressing"),
        ("!finite _value", "false"),
    ])
    return f"""
        private _patientAlive = true; private _compressing = {compressing}; private _heartRate = 100; CBA_missionTime = 1000;
        ACM_core_fnc_cprActive = {{_compressing}}; ACME_fnc_cprQuality = {{{q}}};
        _patient setVariable ["ACME_vent_cprBadTime", {bad}];
        private _co2 = [_patient] call {{{adapt(body, 'breathing')}}};
    """


@pytest.mark.parametrize("q, expected", [(0.275, 8.4), (0.4, 10.4), (0.5, 12), (0.55, 12.8), (0.8, 16.8), (1, 20)])
def test_the_number_follows_the_compressions(q, expected):
    execute(etco2(q) + f'[abs (_co2 - {expected}) < 0.01, str _co2] call _check;')


def test_it_no_longer_follows_the_random_heart_rate():
    for rate in (100, 110, 120):
        execute(etco2(0.8).replace("_heartRate = 100;", f"_heartRate = {rate};") + '[abs (_co2 - 16.8) < 0.01, str _co2] call _check;')
    assert "_value = GET_HEART_RATE(_patient);" not in ETCO2


def test_what_else_lowers_it_still_does():
    execute(etco2(1, airway=0.475) + '[abs (_co2 - 12) < 0.01, "a half closed airway: " + str _co2] call _check;')
    execute(etco2(1, airway=0) + '[abs (_co2 - 4) < 0.01, "a closed airway: " + str _co2] call _check;')
    execute(etco2(1, volume=2.95) + '[abs (_co2 - 10) < 0.01, "half the blood: " + str _co2] call _check;')
    execute(etco2(1, bad=45) + '[abs (_co2 - 8) < 0.01, "a ventilator that fights the compressions: " + str _co2] call _check;')


def test_without_compressions_there_is_no_number():
    execute(etco2(1, compressing="false") + '[_co2 == 0, str _co2] call _check;')


def test_it_is_a_function_of_the_mod():
    assert "class cprQuality {};" in (F.parent / "config.cpp").read_text(encoding="utf-8", errors="replace")
    # every part of it is known on every machine: the provider and the session row are sent to all
    commit = code(F / "fn_resusCommit.sqf")
    assert "_row set [8,CBA_missionTime];" in commit and "_patient setVariable [_key,_row,true];" in commit
