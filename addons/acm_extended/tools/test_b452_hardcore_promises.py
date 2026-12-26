"""B452: the five [HARDCORE] options that did nothing, or less than their first texts said, do it again.

Direct pressure, chest seal, rewarming, TBI and shock. Every adjustment is neutral while its option is off, is used
where the base value is read, and the numbers in the option texts are the numbers the script sets.
"""
import re

import pytest

from test_b451_hands_free import code
from test_b451_options_have_readers import run, script
from test_menu_death_lifecycle import F, adapt, execute

APPLY = script("applyHardcore")
OPTIONS = (F.parent / "XEH_preInit.sqf").read_text(encoding="utf-8-sig")
NAMES = ("ACME_DP_clotHoldSec", "ACME_hcAdj_csSecondHole", "ACME_hcAdj_csFindRadius", "ACME_hcAdj_hpmkWarm",
         "ACME_hcAdj_herniation", "ACME_hcAdj_sodiumCeiling", "ACME_hcAdj_shockFloor", "ACME_hcAdj_pushDose")
NEUTRAL = dict(zip(NAMES, (15, 0, 1, 1, 1, 0, 0, 1)))
HARD = dict(zip(NAMES, (25, 0.35, 0.8, 0.6, 0.75, -5, -6, 0.6)))
SWITCH = {"ACME_hc_dp": NAMES[:1], "ACME_hc_chestSeal": NAMES[1:3], "ACME_hc_hpmk": NAMES[3:4], "ACME_hc_tbi": NAMES[4:6], "ACME_hc_circ": NAMES[6:]}


def apply(steps):
    """Runs the real fn_applyHardcore after each step and returns the adjustments after each run."""
    others = sorted(set(re.findall(r"^ +ACME_hcBase_\w+ += (ACME_\w+);", APPLY, re.M)))
    start = "".join(f"{name} = 1;" for name in others) + "ACME_DP_clotHoldSec = 15; ACME_hcReady = true;"
    show = "diag_log (['ROW'," + ",".join(f"str {name}" for name in NAMES) + "] joinString '~');"
    out = run(f"ACME_fnc_x = {{{APPLY}}};{start}" + "".join(f"{step} [] call ACME_fnc_x; {show}" for step in steps))
    rows = re.findall(r"ROW~([-\d.e~]+)", out)
    assert len(rows) == len(steps), out[-600:]
    return [dict(zip(NAMES, map(float, row.split("~")))) for row in rows]


def test_all_neutral_while_the_options_are_off_and_again_after_they_were_on():
    every = "".join(f"{name} = true;" for name in SWITCH)
    none = "".join(f"{name} = false;" for name in SWITCH)
    off, on, twice, again = apply(["", every, "", none])
    assert off == NEUTRAL and again == NEUTRAL
    assert on == pytest.approx(HARD) and twice == on  # applied from the base each time: a second run changes nothing


@pytest.mark.parametrize("option", sorted(SWITCH))
def test_an_option_changes_its_own_numbers_only(option):
    (values,) = apply([f"{option} = true;"])
    for name in NAMES:
        assert values[name] == pytest.approx(HARD[name] if name in SWITCH[option] else NEUTRAL[name]), name


def test_a_mission_can_set_the_sizes():
    (values,) = apply(["ACME_hc_dp = true; ACME_hc_circ = true; ACME_hcNum_dpClotHoldSec = 40; ACME_hcNum_shockFloor = -10;"])
    assert values["ACME_DP_clotHoldSec"] == 40 and values["ACME_hcAdj_shockFloor"] == -10


READERS = {
    "directPressureTick": 'if (_held < (missionNamespace getVariable ["ACME_DP_clotHoldSec", 15])) exitWith {};',
    "chestSealInit": '_findRadiusCfg = _findRadiusCfg * (((missionNamespace getVariable ["ACME_hcAdj_csFindRadius", 1]) max 0.3) min 1);',
    "chestSealGenHoles": 'random 1 < (missionNamespace getVariable ["ACME_hcAdj_csSecondHole", 0])',
    "hpmkTick": '(missionNamespace getVariable ["ACME_hpmk_warmRatePerMin", 0.6]) * (((missionNamespace getVariable ["ACME_hcAdj_hpmkWarm", 1]) max 0.1) min 1)',
    "tbiApplyOsmotherapy": '(missionNamespace getVariable ["ACME_tbi_sodiumCeiling", 160]) + (missionNamespace getVariable ["ACME_hcAdj_sodiumCeiling", 0])',
    "zeusTBIApplyLocal": '(missionNamespace getVariable ["ACME_tbi_herniationStageSeconds", 240]) * (missionNamespace getVariable ["ACME_hcAdj_herniation", 1])',
}


@pytest.mark.parametrize("name", sorted(READERS))
def test_the_adjustment_is_used_where_the_base_value_is_read(name):
    assert READERS[name] in code(F / f"fn_{name}.sqf")


def test_every_read_of_the_herniation_times_is_adjusted():
    tbi = code(F / "fn_tbiHandle.sqf")
    adjusted = ' * (missionNamespace getVariable ["ACME_hcAdj_herniation", 1])'
    for base, times in (('(missionNamespace getVariable ["ACME_tbi_herniationStageSeconds", 240])', 3),
                        ('(missionNamespace getVariable ["ACME_tbi_herniationMinSeconds", 600])', 1)):
        assert tbi.count(base + adjusted) == times
    assert len(re.findall(r'"ACME_tbi_herniation(?:Stage|Min)Seconds"', tbi)) == 4


def test_the_shock_numbers_are_read_by_the_circulation():
    circ = code(F / "fn_circHandle.sqf")
    assert '(missionNamespace getVariable ["ACME_circ_shockFloorMAP", 38]) + (missionNamespace getVariable ["ACME_hcAdj_shockFloor", 0])' in circ
    assert '* _hoistTimingScale * (missionNamespace getVariable ["ACME_hcAdj_pushDose", 1])' in circ


ACID = '''
    if (_acidDt > 0 && {missionNamespace getVariable ["ACME_hcEff_circ", false]}) then {
        _metabolicAcidosis = _metabolicAcidosis max (((((_patient getVariable ["ACME_hc_pressorDebt", 0]) / 100) max 0) min 1) * (missionNamespace getVariable ["ACME_hcCirc_acidMax", 0.5]));
    };
'''


@pytest.mark.parametrize("on, debt, before, after", [
    ("true", 0, 0.1, 0.1), ("true", 50, 0.1, 0.25), ("true", 100, 0.1, 0.5), ("true", 400, 0.1, 0.5),
    ("true", 100, 0.8, 0.8),  # it never lowers the acid that is there for another reason
    ("false", 100, 0.1, 0.1),  # the option is off
])
def test_the_pressor_debt_shows_as_acid(on, debt, before, after):
    # the real lines of fn_circHandle.sqf
    assert ACID.strip() in code(F / "fn_circHandle.sqf")
    execute(f"""
        missionNamespace setVariable ["ACME_hcEff_circ", {on}]; _patient setVariable ["ACME_hc_pressorDebt", {debt}];
        private _acidDt = 1; private _metabolicAcidosis = {before};
        {ACID}
        [abs (_metabolicAcidosis - {after}) < 0.0001, str _metabolicAcidosis] call _check;
    """)


def test_the_debt_ends_with_the_blood_back_and_with_a_full_heal_and_both_readers_of_the_floor_agree():
    tick = code(F / "fn_hcCircTick.sqf")
    full = tick.split('if (_deficit < (missionNamespace getVariable ["ACME_hcCirc_safeDeficit", 0.15])) exitWith {', 1)[1].split("\n};", 1)[0]
    assert '((_d - (0.15 * _dt)) max 0), 0.05, 2] call ACME_fnc_setVarNetApprox' in full and "if (_d > 0) then {" in full
    heal = code(F / "fn_clearAllAilments.sqf")
    assert '"ACME_hc_pressorDebt"' in heal.split('"ACME_pressorResistAdd"', 1)[1].split("];", 1)[0]
    floor = '(missionNamespace getVariable ["ACME_circ_shockFloorMAP", 38]) + (missionNamespace getVariable ["ACME_hcAdj_shockFloor", 0])'
    assert floor in code(F / "fn_toggleShock.sqf") and floor in code(F / "fn_circHandle.sqf")


def test_the_debt_is_sent_once():
    tick = code(F / "fn_hcCircTick.sqf")
    assert "ACME_acidosis_pressorDebt" not in tick and '"ACME_hc_pressorDebt"' in tick
    for path in list(F.parents[1].rglob("*.sqf")) + list((F.parents[2] / "tools/qa/missions").rglob("*.sqf")):
        assert "acidosis_pressordebt" not in path.read_text(encoding="utf-8", errors="replace").lower(), path


def test_a_second_hole_only_from_a_new_wound_and_within_the_limit():
    holes = code(F / "fn_chestSealGenHoles.sqf")
    assert ('if (!_historical && {_frontCount < _maxPerSide} && {random 1 < (missionNamespace getVariable ["ACME_hcAdj_csSecondHole", 0])}) then {'
            in holes)
    # the smaller radius no longer hides in a default that never counts
    assert "ACME_hcEff_cs" not in code(F / "fn_chestSealInit.sqf")


def text(option):
    return re.search(r'\["' + option + r'",\s*"CHECKBOX", \["\[HARDCORE\] [^"]+", "([^"]*)"\]', OPTIONS)[1]


def test_the_texts_say_what_the_options_do():
    n = "{:g}".format
    assert f"{n(HARD['ACME_DP_clotHoldSec'])} seconds instead of {n(NEUTRAL['ACME_DP_clotHoldSec'])}" in text("ACME_hc_dp")
    assert "2 times as long instead of 1.6 times" in text("ACME_hc_dp")  # what it did before stays
    for part in ("a second hole", "harder to find", "exit wound in the back is more likely", "clogs almost three times as fast"):
        assert part in text("ACME_hc_chestSeal")
    assert f"{n(HARD['ACME_hcAdj_hpmkWarm'] * 100)}% of the usual speed" in text("ACME_hc_hpmk") and "[HARDCORE] Hypothermia" in text("ACME_hc_hpmk")
    # (the number shortens the time of each step: a quarter less time, which is not "a quarter faster")
    assert "8 minutes instead of 10" in text("ACME_hc_tbi") and "takes a quarter less time" in text("ACME_hc_tbi")
    assert HARD["ACME_hcAdj_herniation"] == 0.75
    assert f"{n(-HARD['ACME_hcAdj_sodiumCeiling'])} mEq/L below the sodium ceiling" in text("ACME_hc_tbi")
    assert f"{n(-HARD['ACME_hcAdj_shockFloor'])} mmHg lower than the shock floor" in text("ACME_hc_circ")
    assert f"wears off in {n(HARD['ACME_hcAdj_pushDose'] * 100)}% of the time" in text("ACME_hc_circ")
    assert "builds up acid" in text("ACME_hc_circ")
    for option in SWITCH:
        assert "no effect" not in text(option).lower() and "as fast as without" not in text(option)
