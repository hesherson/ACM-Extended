"""B262: execute NRB donor selection; ensure zero-charge reserve never masks a kit."""
from pathlib import Path

from test_menu_death_lifecycle import adapt, execute

F = Path(__file__).resolve().parents[1] / "functions"
B = F.parents[1] / "breathing" / "functions"


def source(name):
    return (F / ("fn_" + name + ".sqf")).read_text(encoding="utf-8-sig")


def test_nrb_donor_selection_executes_with_kit_and_loose_cylinders():
    # B408: the donor test reads either tank through ACME_fnc_oxygenTankCarried, which holds the
    # worn-container/cargo read. Only that engine read is substituted. Donor selection, tank choice,
    # short-circuit evaluation and treatment-supply order remain production SQF.
    donor = source("nrbOxygenSource")
    original = source("oxygenTankCarried")
    assert "[uniformContainer _unit, vestContainer _unit, backpackContainer _unit]" in original
    assert "ACME_fnc_oxygenTankCarried" in donor
    adapted = original.replace(
        "[uniformContainer _unit, vestContainer _unit, backpackContainer _unit]",
        "([_unit] call ACME_test_containers)"
    ).replace("magazinesAmmoCargo _x", "_x")
    execute("ACME_fnc_oxygenTankTypes = {" + adapt(source("oxygenTankTypes")) + "};"
        + "ACME_fnc_oxygenTankCarried = {" + adapt(adapted) + "};" + r"""
        ACME_test_kitMedic = 1;
        ACME_test_kitPatient = 0;
        ACME_test_cargoMedic = [];
        ACME_test_cargoPatient = [];
        ACME_fnc_treatmentSupplyOrder = {[_medic, _patient]};
        ACME_test_containers = {
            if ((_this select 0) isEqualTo _medic)
            then {ACME_test_cargoMedic}
            else {ACME_test_cargoPatient}
        };
        ACME_fnc_itemCount = {
            if ((_this select 0) isEqualTo _medic)
            then {ACME_test_kitMedic}
            else {ACME_test_kitPatient}
        };
    """ + "ACME_fnc_nrbOxygenSource = {" + adapt(donor) + "};" + r"""
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo objNull,
            "no-EFAK kit count incorrectly authorizes oxygen"] call _check;
        efak_medical_fnc_drawCharge = {1};
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo _medic,
            "EFAK kit-only cylinder missing as oxygen source"] call _check;
        ACME_test_kitMedic = 0;
        ACME_test_kitPatient = 1;
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo _patient,
            "patient's EFAK kit oxygen missing"] call _check;
        ACME_test_kitMedic = 1;
        ACME_test_cargoPatient = [[["ACME_OxygenTank_425", 9]]];
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo _medic,
            "medic's kit must take donor priority over patient's loose tank"] call _check;
        ACME_test_kitMedic = 0;
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo _patient,
            "loose oxygen donor not selected when kit unavailable"] call _check;
        ACME_test_cargoPatient = [[["ACME_OxygenTank_425", 0]]];
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo _patient,
            "patient's valid EFAK kit was ignored after zero-charge loose cylinder"] call _check;
        ACME_test_kitPatient = 0;
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo objNull,
            "zero-charge tank incorrectly accepted as oxygen"] call _check;
        ACME_test_cargoMedic = [[["ACME_OxygenTank_425", 6]]];
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo _medic,
            "positive loose reserve rejected"] call _check;
        ACME_test_cargoMedic = [[["ACME_OxygenTank_255", 4]]];
        [([_medic, _patient] call ACME_fnc_nrbOxygenSource) isEqualTo _medic,
            "loose M9 reserve rejected"] call _check;
        ACME_test_cargoMedic = [[["ACME_OxygenTank_425", 9]], [["ACME_OxygenTank_255", 9]], [["ACME_OxygenTank_425", 3]]];
        [([_medic] call ACME_fnc_oxygenTankCarried) == "D", "least-charge tank not chosen first"] call _check;
        [(([_medic, true] call ACME_fnc_oxygenTankCarried) select 3) == 2, "chosen tank's container lost"] call _check;
        ACME_test_cargoMedic = [[["ACME_OxygenTank_425", 9]], [["ACME_OxygenTank_255", 9]]];
        [([_medic] call ACME_fnc_oxygenTankCarried) == "M9", "equal charge must take the M9 before the D"] call _check;
    """)


def test_kit_eligibility_and_owner_local_reserve_debit_agree():
    # B408: donor eligibility, the kit fallback and the owner-local debit all go through the one tank rule,
    # so a donor accepted here is the donor whose own tank (M9 or D) is debited.
    source_code = source("nrbOxygenSource")
    carried = source("oxygenTankCarried")
    draw = source("nrbOxygenDraw")
    native = (B / "fnc_useOxygenTankReserve.sqf").read_text(encoding="utf-8-sig")
    count = source("itemCount")
    assert '([_x] call ACME_fnc_oxygenTankCarried) != ""' in source_code
    assert 'OxygenTank_425' not in source_code
    assert 'if (!_hand && {count _best == 0} && {!isNil "efak_medical_fnc_drawCharge"}) then {' in carried
    assert '([_unit, _x select 0] call ACME_fnc_itemCount) > 0' in carried
    assert 'efak_medical_fnc_countItem' in count
    assert '_source' in draw and '[_source] call ACM_breathing_fnc_useOxygenTankReserve' in draw
    assert 'private _tank = [_unit, true] call ACME_fnc_oxygenTankCarried;' in native
    assert 'if (_containerIndex >= 0) then {' in native
    assert 'if (!isNil "efak_medical_fnc_drawCharge") then {' in native
    assert 'private _left = [_unit, _packedClass] call efak_medical_fnc_drawCharge;' in native
    assert 'if (_left == 0) then {' in native
    assert '[_unit, _packedEmpty] call ACEFUNC(common,addToInventory);' in native
