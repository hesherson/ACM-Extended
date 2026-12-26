"""B452: very fast breathing of his own costs a casualty oxygen, gently, and never gains him any."""
import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

EFFECT = code(F / "fn_fastBreathingEffect.sqf")
STEP = code(F.parents[1] / "core/overrides/fnc_updateOxygen.sqf")


def effect(rate, bagged="false", before=""):
    return f'{before} private _f = [_patient, {rate}, {bagged}] call {{{adapt(EFFECT)}}};'


@pytest.mark.parametrize("rate, factor", [(0, 1), (12, 1), (18, 1), (24, 1), (30, 1), (34, 1), (36, 0.988), (39, 0.97), (44, 0.94), (60, 0.94), (80, 0.94)])
def test_nothing_up_to_34_a_minute_then_up_to_six_percent_less(rate, factor):
    execute('_patient setVariable ["ACME_vent_driving", false];' + effect(rate) + f'[abs (_f - {factor}) < 0.0005, str _f] call _check;')


def test_fast_breathing_never_gains_oxygen():
    # ACM's own line gave up to 1.3 between the target rate and 30 a minute: a casualty at 80 % would have gone to 95 %
    execute('_patient setVariable ["ACME_vent_driving", false]; private _most = 0;'
            + f'for "_r" from 0 to 80 do {{_most = _most max ([_patient, _r, false] call {{{adapt(EFFECT)}}});}};'
            + '[_most == 1, str _most] call _check;')


def test_not_for_breaths_from_a_bag_or_a_ventilator():
    execute('_patient setVariable ["ACME_vent_driving", false];' + effect(50, "true") + '[_f == 1, "bagged"] call _check;')
    execute('_patient setVariable ["ACME_vent_driving", true];' + effect(50) + '[_f == 1, "ventilated"] call _check;')


@pytest.mark.parametrize("numbers, rate, factor", [("[30, 40, 0.1]", 35, 0.95), ("[34, 44, 0]", 60, 1), ("[40, 40, 0.2]", 41, 0.8), ("[34, 44, 3]", 60, 0)])
def test_a_mission_can_set_its_own_numbers(numbers, rate, factor):
    execute(f'_patient setVariable ["ACME_vent_driving", false]; ACME_fastBreathingLoss = {numbers};' + effect(rate) + f'[abs (_f - {factor}) < 0.0005, str _f] call _check;')


def test_the_oxygen_step_uses_it():
    assert "_respirationEffect = [_patient, _respirationRate, _activeBVM, (_negativeChange - BASE_OXYGEN_USE) * -500] call ACME_fnc_fastBreathingEffect;" in STEP
    # what was worked out and thrown away is gone (it also divided by a target rate that can be 0)
    assert "select (_respirationRate > 30)" not in STEP
    assert "* _respirationEffect *" in STEP
    assert "class fastBreathingEffect {};" in (F.parent / "config.cpp").read_text()


def test_the_levels_the_tuning_promised():
    """The rate follows the missing oxygen (fnc_updateRespirationRate.sqf), so rate and oxygen settle together."""
    def lin(a, b, x, c, d):
        return c + (d - c) * max(0, min(1, (x - a) / (b - a)))

    def rate(spo2, desired, out_cold):
        missing = 99 - spo2
        target = desired + missing * lin(0, 20, missing, 1, 0.6)
        return min(60, min(desired + 16, target) if out_cold else target)

    def factor(r):
        return 1 if r <= 34 else 1 - 0.06 * min(1, (r - 34) / 10)

    def settles(level, desired=18, out_cold=False):
        spo2 = level
        for _ in range(400):
            spo2 += (min(99, level * factor(rate(spo2, desired, out_cold))) - spo2) * 0.2
        return spo2

    for level in (99, 95, 90, 85, 80, 75):
        assert abs(settles(level) - level) < 0.05  # no lung injury that drives the rate: unchanged down to 75 %
    assert 56 < settles(60) < 58 and 68.5 < settles(70) < 70
    for level in (90, 80, 70, 60):
        assert abs(settles(level, out_cold=True) - level) < 0.05  # out cold his rate stops at 34
    assert 86.5 < settles(90, desired=30, out_cold=True) < 88.5  # aspiration or blast lung
    assert 74.5 < settles(80, desired=30, out_cold=True) < 76


@pytest.mark.parametrize("exertion, rate, factor", [(0, 50, 0.94), (25, 50, 0.94), (34, 50, 0.94), (34.5, 50, 1), (50, 50, 1), (75, 75, 1), (50, 30, 1)])
def test_a_player_who_is_only_out_of_breath_loses_nothing(exertion, rate, factor):
    # ACE's fatigue raises a player's rate by itself (an empty stamina bar: 25 a minute, a long march under load: over 34).
    # While that alone would bring him over the start it is no lung injury; a casualty's own fast breathing still counts.
    execute('_patient setVariable ["ACME_vent_driving", false];'
            + f'private _f = [_patient, {rate}, false, {exertion}] call {{{adapt(EFFECT)}}};' + f'[abs (_f - {factor}) < 0.0005, str _f] call _check;')
    # the step hands over the rate that his exertion alone asks for, as the breathing rate itself is worked out from it
    assert "(_negativeChange - BASE_OXYGEN_USE), _respirationRateAdjustment" in STEP
    assert "[_patient, _respirationRate, _activeBVM, (_negativeChange - BASE_OXYGEN_USE) * -500] call ACME_fnc_fastBreathingEffect;" in STEP
    rate_step = code(F.parents[1] / "breathing/functions/fnc_updateRespirationRate.sqf")
    assert "_oxygenDemand * -500" in rate_step
