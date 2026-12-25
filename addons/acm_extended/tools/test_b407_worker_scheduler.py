"""B407: the registry workers are sliced over the frames and far AI casualties tick at a slower cadence.

Measured on a dedicated server with 100 AI casualties (B406): one pass of the circulation worker took 150 ms,
four times a second, and unchanged zeros were republished every second (about 1800 public variable messages
a second). These checks pin the structure that removed both.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FN = ROOT / "functions"


def src(name):
    return (FN / f"fn_{name}.sqf").read_text(encoding="utf-8")


def test_scheduler_functions_are_registered():
    config = (ROOT / "config.cpp").read_text(encoding="utf-8")
    for name in ("sliceDue", "sliceRun", "sliceHotSweep"):
        assert f"class {name} {{}};" in config
        assert (FN / f"fn_{name}.sqf").is_file()


def test_scheduler_bounds_a_frame_and_never_starves():
    s = src("sliceDue")
    # one shared budget per frame, turned into a patient count by the measured cost
    assert 'missionNamespace getVariable ["ACME_perf_sliceBudgetMs", 1.5]' in s
    assert "ACME_slice_spent = ACME_slice_spent + (count _out) * _cost;" in s
    assert "private _cap = 1 max floor ((_budget - ACME_slice_spent) / _cost);" in s
    # a patient that has waited too long is taken regardless of the budget, up to a hard count
    assert "if (count _out >= _cap && {count _out >= _late || {_now - _due < _tooLate}}) exitWith {};" in s
    # a mass enrolment is spread over one period instead of landing in one frame
    assert "_due = _now + random ([_coldPeriod, _hotPeriod] select _isHot);" in s
    # the registry is rebuilt at most four times a second, not every frame
    assert "_st set [0, _now + 0.25];" in s
    # players, units a player is near and ventilated patients keep the full cadence
    assert 'isPlayer _x' in s and '"ACME_perf_hotUntil"' in s and '"ACME_vent_connected"' in s
    # the level of detail can be switched off
    assert 'missionNamespace getVariable ["ACME_perf_aiLod", true]' in s


def test_run_wrapper_does_not_leak_its_arguments_into_the_worker():
    # `call _code` would hand the worker ["key", code] as _this (coagulationTick has params)
    s = src("sliceRun")
    assert "[] call _code;" in s
    assert "\ncall _code;" not in s


def test_hot_sweep_marks_owned_units_near_players():
    s = src("sliceHotSweep")
    assert 'missionNamespace getVariable ["ACME_perf_hotRadius", 50]' in s
    assert 'nearEntities [["CAManBase", "LandVehicle", "Air", "Ship"], _radius]' in s
    assert 'forEach (crew _x)' in s
    assert '_x isKindOf "HeadlessClient_F"' in s
    circulation = src("registerCirculationRuntime")
    assert '["ACME_PFH_sliceHotSweep", {call ACME_fnc_sliceHotSweep}, 0.25]' in circulation


def test_workers_ask_the_scheduler_and_run_every_frame():
    circulation = src("registerCirculationRuntime")
    assert '["circ", {call ACME_fnc_circHandle}] call ACME_fnc_sliceRun;' in circulation
    assert '["flight", {call ACME_fnc_flightTick}] call ACME_fnc_sliceRun;' in circulation
    assert "}, 0]," in circulation
    expansion = src("expansionRegisterRuntime")
    for key, fn in (("shock", "shockPhenotypeTick"), ("coag", "coagulationTick"), ("aspiration", "aspirationTick")):
        assert f'["{key}", {{call ACME_fnc_{fn}}}] call ACME_fnc_sliceRun;' in expansion
    assert '["idle", {[_idleDue] call ACME_fnc_idlePhysDiscovery}] call ACME_fnc_sliceRun;' in expansion
    assert '[{["tbi", {call ACME_fnc_tbiHandle}] call ACME_fnc_sliceRun}, 0, []] call CBA_fnc_addPerFrameHandler;' in src("registerTbiRuntime")
    assert '[{["infusion", {call ACME_fnc_handleInfusions}] call ACME_fnc_sliceRun}, 0, []] call CBA_fnc_addPerFrameHandler;' in src("registerInfusionProcessingRuntime")
    for name, key, hot in (("circHandle", "circ", '[0.25, missionNamespace getVariable ["ACME_perf_hotPeriodCircAI", 0.5]]'), ("tbiHandle", "tbi", "0.25"), ("shockPhenotypeTick", "shock", "0.5"),
                           ("coagulationTick", "coag", "0.2"), ("flightTick", "flight", "0.25"), ("aspirationTick", "aspiration", "0.5"), ("handleInfusions", "infusion", "0.25")):
        assert f'["{key}", {hot}, missionNamespace getVariable ["ACME_perf_coldPeriod' in src(name)
        assert "call ACME_fnc_sliceDue;" in src(name) or "call ACME_fnc_sliceDue\n" in src(name).replace("\r\n", "\n")


def test_circulation_membership_survives_a_patient_that_is_not_due():
    s = src("circHandle")
    assert "_maintained arrayIntersect _all" in s.split("call ACME_fnc_sliceDue;")[0]
    assert "_completed = _previous + _completed;" in s


def test_flight_keeps_patients_that_were_not_ticked():
    s = src("flightTick")
    assert 'ACME_flight_activePatients = ((missionNamespace getVariable ["ACME_flight_activePatients", []]) - _patients) + _kept;' in s


def test_owner_audit_is_sliced():
    s = src("ownerInit")
    assert '["ownerRecover", 1, missionNamespace getVariable ["ACME_perf_coldPeriodOwner", 3]' in s
    assert "} forEach _due;" in s


def test_hypothermia_steps_each_casualty_once_per_tick_in_tenths():
    tick = src("hypothermiaTick")
    assert 'private _hypoSlice = ((missionNamespace getVariable ["ACME_hypo_slicePhase", 0]) + 1) % 10;' in tick
    assert "_mine == _hypoSlice" in tick
    assert '_x setVariable ["ACME_hypo_slice", _mine];' in tick
    assert "[{call ACME_fnc_hypothermiaTick}, ACME_hypo_coolTickSec / 10, []] call CBA_fnc_addPerFrameHandler;" in src("initHypothermiaRuntime")


def test_infection_worker_is_spread_over_two_seconds():
    s = (ROOT.parent / "infection" / "XEH_postInit.sqf").read_text(encoding="utf-8")
    active = s.split("private _kept = [];")[1].split("} forEach _active;")[0]
    assert active.index("if (local _x)") < active.index("_forEachIndex % 8 == _phase % 8")
    assert "if (_due) then {[_x] call FUNC(handleInfectionPFH);};" in active
    assert "if (_forEachIndex % 80 == _phase && {local _patient}" in s
    assert "}, 0.25, []] call CBA_fnc_addPerFrameHandler;" in s


def test_unchanged_value_is_not_republished_every_max_age():
    s = src("setVarNetApprox")
    assert '&& {_value != _lastValue || {_lastAt < 0} || {_now - _lastAt >= ((missionNamespace getVariable ["ACME_net_keepAliveSec", 120]) max _maxAge)}};' in s
