"""B398-B399: hemostasis during arrest, and TXA as an antifibrinolytic.

B398 found that B136 had reverted B135's arrest fix and that TXA raised ACM_circulation_* events nobody handles.
B399 replaces the heart-rate/blood-volume switches with a pressure-and-fibrinolysis model (ACME_fnc_hemostasis):
clots form at the wound without a heartbeat, hold more easily at low pressure, are broken down in shock unless TXA
blocks it, and can fail when pressure rises fast (ACME_fnc_rebleedWatch). TXA is timed from injury.

The text checks always run. The behaviour checks execute the real worker callbacks in SQF-VM (skipped without it).
"""
import re

import pytest

import test_b286_native_coagulation_performance as b286
from test_menu_death_lifecycle import ROOT

WORKERS = {
    "handleCoagulationPFH": "Coagulation",
    "handleIBCoagulationPFH": "IBCoagulation",
}
HEMOSTASIS_PARAMS = ('([_patient] call ACME_fnc_hemostasis) params ["_pressureF", "_pressureMaxSev", '
                     '"_fibrinolysis", "_txaStab", "_map", "_txaCount"];')


def text(rel):
    return (ROOT / rel).read_text()


@pytest.mark.parametrize("name", WORKERS)
def test_no_heart_rate_or_volume_switch_in_clot_workers(name):
    src = text(f"addons/damage/functions/fnc_{name}.sqf")
    assert "GET_HEART_RATE" not in src, "a heart-rate clot switch is back"
    assert "GET_EFF_BLOOD_VOLUME" not in src, "a blood-volume clot switch is back"
    assert HEMOSTASIS_PARAMS in src
    # TXA blocks breakdown; it no longer speeds attempts threefold or stands in for platelets.
    assert "(_txaCount * 3)" not in src
    assert "(_txaCount + _plateletCount)" in src
    assert "random 1 < (0.6 * _fibrinolysis)" in src


def test_external_clots_are_capped_by_pressure_and_wait_for_it_to_fall():
    src = text("addons/damage/functions/fnc_handleCoagulationPFH.sqf")
    assert "private _maximumWoundSeverity = _capacityMax min _pressureMaxSev;" in src
    assert "_capacityMax > _maximumWoundSeverity" in src


def test_hemothorax_uses_the_same_model_and_needs_a_tube_when_massive():
    src = text("addons/breathing/functions/fnc_handleHemothorax.sqf")
    assert "GET_HEART_RATE" not in src and "GET_EFF_BLOOD_VOLUME" not in src
    assert "call ACME_fnc_hemostasis" in src
    assert "_hemothoraxState >= 8 && {(_patient getVariable [QGVAR(Thoracostomy_State), 0]) < 2}" in src


def test_helpers_are_registered_and_rebleed_is_armed():
    cfg = text("addons/acm_extended/config.cpp")
    for fn in ("txaWindow", "hemostasis", "rebleedWatch"):
        assert f"class {fn} {{}};" in cfg
        assert (ROOT / f"addons/acm_extended/functions/fn_{fn}.sqf").exists()
    clot = text("addons/damage/functions/fnc_clotWoundsOnBodyPart.sqf")
    assert "[_patient] call ACME_fnc_rebleedWatch;" in clot
    wbl = text("addons/core/overrides/fnc_updateWoundBloodLoss.sqf")
    assert "[_unit] call ACME_fnc_rebleedWatch;" in wbl
    assert "[true] call ACME_fnc_clinicalClock" in wbl  # same clock as the medication records
    rb = text("addons/acm_extended/functions/fn_rebleedWatch.sqf")
    assert "ACME_fnc_popClots" in rb and "ACME_clotPop_nextServer" in rb
    assert "VAR_BANDAGED_WOUNDS" not in rb and "BandagedWounds" not in rb


def test_txa_window_and_clot_strength_use_it():
    win = text("addons/acm_extended/functions/fn_txaWindow.sqf")
    assert '"ACME_txa_fullWindow", 3600' in win and '"ACME_txa_lateWindow", 10800' in win
    tick = text("addons/acm_extended/functions/fn_coagulationTick.sqf")
    assert "private _txa = ([_u] call ACME_fnc_txaWindow) select 0;" in tick


def test_txa_raises_the_events_the_damage_workers_listen_on():
    src = text("addons/circulation/functions/fnc_handleMed_TXALocal.sqf")
    for name in WORKERS:
        assert f"[QEGVAR(damage,{name}), [_patient, true], _patient] call CBA_fnc_targetEvent;" in src
    listeners = text("addons/damage/XEH_postInit.sqf")
    for name in WORKERS:
        assert f"[QGVAR({name}), LINKFUNC({name})] call CBA_fnc_addEventHandler;" in listeners
    for path in (ROOT / "addons").rglob("*.sqf"):
        if "damage" in path.parts[-3:-1]:
            continue
        body = path.read_text(errors="ignore")
        for name in WORKERS:
            assert f"QGVAR({name})" not in body, f"{path} raises {name} in its own addon"


@pytest.mark.parametrize("name", WORKERS)
@pytest.mark.parametrize("hemo, clots", [
    ("[1,3,0,0,0,0]", 1),        # arrest, no pressure, no shock lysis: the clot forms
    ("[1,3,1,0,0,0]", None),     # full shock fibrinolysis, no TXA: 60% of attempts are lysed
    ("[1,3,0.15,0.85,0,2]", 1),  # TXA blocks most lysis
], ids=["arrest", "shock-lysis", "txa"])
def test_worker_in_arrest(name, hemo, clots):
    code = b286.setup(name, WORKERS[name])
    code += "ACME_fnc_hemostasis={%s};" % hemo
    if clots is None:
        code += """
        private _made=0;
        for "_i" from 1 to 200 do {CBA_missionTime=_patient getVariable _deadlineKey;_clots=0;call _tick;_made=_made+_clots;
            _patient setVariable ["ACM_damage_InternalWounds",createHashMapFromArray [["body",[[1,5,1]]]]];};
        [_made>40 && {_made<130},"shock lysis rate off: "+str _made] call _check;
        """
    else:
        code += f"""
        CBA_missionTime=_due;
        call _tick;
        [_clots=={clots},"arrest clot attempts: "+str _clots] call _check;
        """
    b286.execute(code)

