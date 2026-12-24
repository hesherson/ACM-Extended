"""Regressions for litter transfer and the medical menu after unstrapping."""
from pathlib import Path

ADDONS = Path(__file__).resolve().parents[1] / "addons"
LITTER = ADDONS / "acme_sked_ace"
MEDICAL = ADDONS / "acm_extended"


def test_transfer_opens_selector_without_submenu():
    cfg = (LITTER / "config.cpp").read_text()
    action = cfg.split("class acme_sked_transfer {", 1)[1].split("\n                };", 1)[0]
    assert 'statement = "[_player,_target] call acme_sked_fnc_transferSelect";' in action
    assert "insertChildren" not in action
    assert "canUnstrapLitter" in action and "carrierParked" in action
    assert "class ACME_Talon_Occupied: ACME_SKED_Wrapped" in (LITTER / "Talon.hpp").read_text()


def test_replace_available_with_any_body_selection():
    cfg = (MEDICAL / "config.cpp").read_text()
    action = cfg.split("class ACME_ManualReplacePlateCarrier:", 1)[1].split("\n    };", 1)[0]
    for selection in ("Head", "Body", "LeftArm", "RightArm", "LeftLeg", "RightLeg"):
        assert f'"{selection}"' in action
    assert "[_medic, _patient, true] call ACME_fnc_manualPlateCarrierCanToggle" in action


def test_only_missing_vest_is_offered_for_replacement():
    show = (LITTER / "functions/fn_gearShow.sqf").read_text()
    branch = show.split("private _slot = _back select 4;", 1)[1].split("if (!_done)", 1)[0]
    assert "_done &&" in branch and "(_after select 4) isEqualTo []" in branch
    assert "_slot isNotEqualTo []" in branch and "in _hpmk" in branch
    assert "[_patient, _slot] call ACME_fnc_manualPlateCarrierRecover" in branch
    recover = (MEDICAL / "functions/fn_manualPlateCarrierRecover.sqf").read_text()
    guards = recover.split("exitWith {false}", 1)[0]
    for guard in ("!local _patient", "vest _patient", "ACME_carrierCargo", "ACME_chestAccess_leases",
                  "ACME_chestAccess_vestLoadout", "ACME_manualPlateCarrierState", "carrierLegacySnapshot"):
        assert guard in guards
    assert '["ACME_chestAccess_vestLoadout", +_slot, true]' in recover
    assert '["ACME_manualPlateCarrierState", "off", true]' in recover
