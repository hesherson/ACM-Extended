"""A fluid warmer packed in an EFAK kit can be fitted: it is counted and taken from the same stock."""
from pathlib import Path

FUNCTIONS = Path(__file__).resolve().parents[1] / "addons/acm_extended/functions"


def read(name):
    return (FUNCTIONS / f"{name}.sqf").read_text(encoding="utf-8")


def test_count_and_take_use_the_same_stock():
    state = read("fn_lineWarmerActionState")
    request = read("fn_lineWarmerRequest")
    # itemCount: loose and EFAK contents, no IV Start Kits. Worn only: the medic's own, EFAK first, never the patient's.
    assert '[_medic, "ACME_BloodWarmer", false] call ACME_fnc_itemCount' in state
    assert "getCountOfItem" not in state
    assert '["ACME_BloodWarmer"], false, true] call ACME_fnc_treatmentSupplyTake' in request
    take = read("fn_treatmentSupplyTake")
    worn = take[take.index("if (_personalOnly || {_wornOnly}) then {"):take.index("private _efakAvailable")]
    assert "if (_wornOnly && {!isNil \"efak_medical_fnc_takeItem\"}" in worn
    assert "[_medic,_x] call efak_medical_fnc_takeItem" in worn


if __name__ == "__main__":
    test_count_and_take_use_the_same_stock()
    print("PASS line warmer: counted and taken loose or from an EFAK kit")
