"""B400: remaining upstream clot bugs (failed-roll retry, guards, setting, locality, minor-first internal)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
A = ROOT / "addons"


def read(rel):
    return (A / rel).read_text(encoding="utf-8")


def test_failed_spontaneous_roll_does_not_retry():
    s = read("damage/functions/fnc_clotWoundsOnBodyPart.sqf")
    i = s.index("if (!_clotSuccess && {_unstable}) exitWith {")
    assert i < s.index("if (_woundsToClot > 0) then { // Clot more wounds if able")


def test_cache_clear_only_after_real_closure():
    s = read("damage/functions/fnc_clotWoundsOnBodyPart.sqf")
    assert '["_clearedEarlier", false]' in s
    assert "[_patient, _bodyPart, true] call _fnc_finalUpdate" not in s


def test_guards_use_local_pfh_ids_and_internal_follows_setting():
    s = read("core/overrides/fnc_updateWoundBloodLoss.sqf")
    assert "QGVAR(IBCoagulation_Active)" not in s and "QGVAR(Coagulation_Active)" not in s
    assert "QEGVAR(damage,IBCoagulation_PFH)" in s and "QEGVAR(damage,Coagulation_PFH)" in s
    ib = s.index("handleIBCoagulationPFH")
    assert "coagulationClotting" in s[ib - 700:ib]


def test_loops_retire_and_hand_over_on_locality_change():
    for rel in ("damage/functions/fnc_handleCoagulationPFH.sqf",
                "damage/functions/fnc_handleIBCoagulationPFH.sqf",
                "breathing/functions/fnc_handleHemothorax.sqf",
                "acm_extended/functions/fn_rebleedWatch.sqf"):
        s = read(rel)
        assert "local _patient" in s, rel
        assert '"ACME_hemo_resumeLoops"' in s, rel
    assert '["ACME_hemo_resumeLoops", {' in read("damage/XEH_postInit.sqf")


def test_internal_tries_minor_first_and_external_waits_when_blocked():
    s = read("damage/functions/fnc_handleIBCoagulationPFH.sqf")
    assert "} forEach [1, 2];" in s
    e = read("damage/functions/fnc_handleCoagulationPFH.sqf")
    assert "if (IS_BLEEDING(_patient)) then {_patient setVariable [QGVAR(Coagulation_LastClotTime), CBA_missionTime];};" in e
