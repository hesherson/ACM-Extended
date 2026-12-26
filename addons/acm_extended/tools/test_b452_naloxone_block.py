"""B452: naloxone given in the last minutes holds back an opioid given after it, and less as they pass."""
import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

ADDONS = F.parents[1]
BLOCK = code(F / "fn_naloxoneBlock.sqf")
LOCAL = code(ADDONS / "core/overrides/fnc_medicationLocal.sqf")


def block(drug, records, before=""):
    """records: (age in seconds, strength[, ACM's time in the body]) of each naloxone given"""
    body = BLOCK.replace('getText (configFile >> "ACM_Medication" >> "Medications" >> _class >> "medicationType")', '(_types getOrDefault [_class, "Default"])')
    assert body != BLOCK
    rows = ", ".join(['["Morphine_IV", 990, 5, 1800, 0, 0, 0, 0, 0, 0, 0, 0, 1, "Opioid", 0]']
                     + [f'["Naloxone", {1000 - r[0]}, 5, {r[2] if len(r) > 2 else 360}, 0, 0, 0, 0, 0, 0, 0, 0, {r[1]}, "Default", 0]' for r in records])
    return f"""
        private _types = createHashMapFromArray [["Morphine", "Opioid"], ["Morphine_IV", "Opioid"], ["Fentanyl", "Opioid"], ["Fentanyl_IV", "Opioid"],
            ["Fentanyl_BUC", "Opioid"], ["Ketamine_IV", "Ketamine"], ["Midazolam_IV", "Midazolam"]];
        ACME_fnc_clinicalClock = {{1000}};
        _patient setVariable ["ace_medical_medications", [{rows}]];
        {before}
        private _lost = [_patient, "{drug}"] call {{{adapt(body)}}};
    """


@pytest.mark.parametrize("drug", ["Morphine", "Morphine_IV", "Fentanyl", "Fentanyl_IV", "Fentanyl_BUC"])
def test_every_opioid_is_held_back(drug):
    # it holds back from the moment it is given, not from when its own effect has built up
    execute(block(drug, [(0, 1)]) + '[abs (_lost - 0.75) < 0.0001, str _lost] call _check;')


@pytest.mark.parametrize("records, lost", [
    ([], 0), ([(0, 1)], 0.75), ([(90, 1)], 0.5625), ([(180, 1)], 0.375), ([(360, 1)], 0), ([(3600, 1)], 0),
    # (half a dose; two sprays; a spray given after the first has worn off)
    ([(0, 0.5)], 0.375), ([(180, 1), (180, 1)], 0.75), ([(900, 1), (90, 1)], 0.5625),
    # (the time is the one the record carries)
    ([(300, 1, 600)], 0.375),
])
def test_it_fades_in_six_minutes_and_not_in_hours(records, lost):
    execute(block("Fentanyl_IV", records) + f'[abs (_lost - {lost}) < 0.0001, str _lost] call _check;')
    # not what is left in the body: that has a half-life of two hours in the mod's own table
    assert "medicationCountCompat" not in BLOCK and "getMedicationCount" not in BLOCK
    assert '["naloxone", [7200]]' in code(F / "fn_medicationKinetics.sqf")


@pytest.mark.parametrize("seconds, age, lost", [(1800, 900, 0.375), (1800, 360, 0.6), (60, 90, 0), (0, 180, 0.375), (-1, 180, 0.375)])
def test_a_mission_can_set_the_time(seconds, age, lost):
    execute(block("Morphine_IV", [(age, 1)], f"ACME_naloxone_blockSeconds = {seconds};") + f'[abs (_lost - {lost}) < 0.0001, str _lost] call _check;')


@pytest.mark.parametrize("drug", ["Ketamine_IV", "Midazolam_IV", "Naloxone", "Epinephrine_IV"])
def test_other_drugs_are_not_touched(drug):
    execute(block(drug, [(0, 1)]) + '[_lost == 0, str _lost] call _check;')


@pytest.mark.parametrize("share, lost", [(0, 0), (0.4, 0.4), (1, 1), (3, 1), (-2, 0)])
def test_the_share_is_a_number_of_the_mission(share, lost):
    execute(block("Morphine_IV", [(0, 1)], f"ACME_naloxone_blockShare = {share};") + f'[abs (_lost - {lost}) < 0.0001, str _lost] call _check;')


def test_the_dose_is_weakened_before_its_effects_are_worked_out():
    weaken = LOCAL.index("_concentrationRatio = _concentrationRatio * (1 - _naloxoneBlock);")
    # after the blood loss was counted in, before heart rate, breathing and pain are taken from the strength
    assert LOCAL.index("_concentrationRatio = _concentrationRatio * _absorptionModifier;") < weaken < LOCAL.index("private _heartRateChange = 0;")
    assert weaken < LOCAL.index("_painReduce = (_referencePain min _maxPainReduce) * _concentrationRatio;")
    # and after the places where a dose leaves again to wait (tourniquet, no circulation)
    assert LOCAL.index('_patient setVariable ["ACME_medicationPendingFlow", _pending, true];') < weaken


def test_the_one_who_pushes_is_told_but_not_for_a_drip():
    start = LOCAL.index("private _naloxoneBlock = [_patient, _classname] call ACME_fnc_naloxoneBlock;")
    part = LOCAL[start:start + 1100]
    assert '_naloxoneBlock >= 0.25 && {!isNull _medic} && {(_delivery param [3, "bolus"]) isNotEqualTo "infusion"}' in part
    assert part.count("call ACME_fnc_clinicalNotice;") == 1
    # once for a push that arrives in parts (each part carries the push's own name), and the text keeps its usual box
    # (kept on the medic: two medics who push into one casualty at the same time are each told once, not with every part)
    assert '{_push isEqualTo "" || {_push isNotEqualTo (_medic getVariable ["ACME_naloxoneToldPush", ""])}}' in part
    assert 'if (_push isNotEqualTo "") then {_medic setVariable ["ACME_naloxoneToldPush", _push];};' in part
    assert 'it would."] call ACME_fnc_clinicalNotice;' in part
    batch = code(F / "fn_hardcorePushSendBatch.sqf")
    assert 'private _rateMeta = ["hcPush",_job getOrDefault ["duration",3],_job getOrDefault ["session",""],_rate];' in batch


def test_the_lozenge_names_its_giver_and_a_fast_push_lands_softer_too():
    lozenge = code(ADDONS / "circulation/functions/fnc_setLozenge.sqf")
    assert '(format ["%1_BUC", _type]), 1, false, false, [], [], _medic], _patient] call CBA_fnc_targetEvent;' in lozenge
    assert LOCAL.split("params [", 1)[1].split("];", 1)[0].count('"_') == 9 and '["_medic", objNull, [objNull]]' in LOCAL
    rate = code(F / "fn_hardcoreMedicationRateEffect.sqf")
    assert "private _norm = ((_amount/_ref) * (1 - ([_patient,_class] call ACME_fnc_naloxoneBlock))) max 0 min 4;" in rate


def test_it_is_a_function_of_the_mod():
    assert "class naloxoneBlock {};" in (F.parent / "config.cpp").read_text(encoding="utf-8", errors="replace")
