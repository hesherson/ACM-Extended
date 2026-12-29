"""B408: two portable oxygen tanks, the D (425 L) and the M9 (C, 255 L), each with its real amount.

Every consumer reads the tanks from ACME_fnc_oxygenTankTypes and draws by the one rule in
ACME_fnc_oxygenTankCarried: the charged tank with the least charge left first, M9 before D on a tie.
"""
from pathlib import Path
import re

from test_menu_death_lifecycle import adapt, execute

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / "addons/acm_extended"
F = EXT / "functions"
BREATHING = ROOT / "addons/breathing"


def text(path):
    return Path(path).read_text(encoding="utf-8-sig")


def fn(name):
    return text(F / ("fn_" + name + ".sqf"))


def block(source, name):
    match = re.search(r"\bclass\s+" + re.escape(name) + r"\s*(?::[^{;]+)?\{", source)
    assert match, "missing class " + name
    depth = 1
    for index in range(match.end(), len(source)):
        depth += (source[index] == "{") - (source[index] == "}")
        if depth == 0:
            return source[match.end():index]
    raise AssertionError("unclosed class " + name)


def value(source, name, prop):
    match = re.search(r"\b" + prop + r"\s*=\s*([^;]+);", block(source, name))
    assert match, "missing " + prop + " in " + name
    return match[1].strip()


# 1. Items: the M9 next to the D, same litres per unit, its own masses and picture.
def test_m9_tank_items_hold_their_real_amount():
    mags = text(BREATHING / "CfgMagazines.hpp")
    weapons = text(BREATHING / "CfgWeapons.hpp")
    assert value(mags, "ACME_OxygenTank_425", "count") == "283"
    assert value(mags, "ACME_OxygenTank_255", "count") == "170"
    assert abs(255 / 170 - 425 / 283) < 0.01
    for litres, cylinder_kg in ((255, 1.7), (425, 2.6)):
        empty = float(value(weapons, f"ACME_OxygenTank_{litres}_Empty", "mass"))
        filled = float(value(mags, f"ACME_OxygenTank_{litres}", "mass"))
        assert abs(empty - (cylinder_kg + 0.4) * 22.046) < 0.06  # regulator stays on the cylinder
        assert abs(filled - empty - litres * 0.001429 * 22.046) < 0.06
    # each tank has its own inventory picture, drawn from its model (tools/build_o2_tanks.py): the M9 is the shorter
    for source, name in ((mags, "ACME_OxygenTank_255"), (weapons, "ACME_OxygenTank_255_Empty")):
        assert value(source, name, "picture") == "QPATHTOF(ui\\oxygentank_m9_ca.paa)"
    assert value(mags, "ACME_OxygenTank_425", "picture") == "QPATHTOF(ui\\oxygentank_ca.paa)"
    assert value(mags, "ACME_OxygenTank_255", "ACE_isMedicalItem") == "1"
    assert value(mags, "ACME_OxygenTank_255", "scope") == "2"
    assert value(weapons, "ACME_OxygenTank_255_Empty", "scope") == "1"
    assert value(mags, "ACME_OxygenTank_255", "displayName") == "CSTRING(OxygenTank_255)"
    assert value(weapons, "ACME_OxygenTank_255_Empty", "displayName") == "CSTRING(OxygenTank_255_Empty)"
    # Items exist once under ACME_: no alias class for an old name.
    assert "ACM_OxygenTank" not in mags and "ACM_OxygenTank" not in weapons


# 2. Names and descriptions say the size and the real amount.
def test_tank_names_and_descriptions():
    table = text(BREATHING / "stringtable.xml")
    english = dict(re.findall(r'<Key ID="(STR_ACM_Breathing_OxygenTank_[^"]+)">\s*<English>([^<]*)</English>', table))
    assert english["STR_ACM_Breathing_OxygenTank_425"] == "Oxygen Tank (D)"
    assert english["STR_ACM_Breathing_OxygenTank_425_Empty"] == "Oxygen Tank (D, Empty)"
    assert english["STR_ACM_Breathing_OxygenTank_425_Desc"] == "D cylinder (M15) of medical oxygen with regulator. 425 L."
    assert english["STR_ACM_Breathing_OxygenTank_255"] == "Oxygen Tank (M9)"
    assert english["STR_ACM_Breathing_OxygenTank_255_Empty"] == "Oxygen Tank (M9, Empty)"
    assert english["STR_ACM_Breathing_OxygenTank_255_Desc"] == "M9 cylinder (C) of medical oxygen with regulator. 255 L."
    ids = re.findall(r'<Key ID="(STR_ACM_Breathing_OxygenTank_[^"]+)">', table)
    assert ids == sorted(ids)


# 3. One table and one rule, registered as functions.
def test_tank_table_and_carried_helper_are_registered():
    config = text(EXT / "config.cpp")
    assert "class bvmBreathNote {};\n            class oxygenTankTypes {};\n            class oxygenTankFamily {};\n            class oxygenTankCarried {};" in config.replace("\r\n", "\n")
    table = fn("oxygenTankTypes")
    assert '["ACME_OxygenTank_255", "ACME_OxygenTank_255_Empty", 170, 255, "M9"]' in table
    assert '["ACME_OxygenTank_425", "ACME_OxygenTank_425_Empty", 283, 425, "D"]' in table
    assert table.index('"M9"]') < table.index('"D"]')
    carried = fn("oxygenTankCarried")
    # Only container contents are read, so the answer is the same on every machine.
    assert "magazinesAmmoCargo" in carried and "local" not in carried.split("*/", 1)[1]
    assert "|| {_charge < (_best select 0)}" in carried
    assert "|| {_charge == (_best select 0) && {_row < (_best select 1)}}" in carried
    assert "call ACME_fnc_oxygenTankTypes" in carried


def test_carried_rule_executes():
    carried = fn("oxygenTankCarried").replace(
        "[uniformContainer _unit, vestContainer _unit, backpackContainer _unit]",
        "(_unit getVariable ['fixtureCargo', [[], [], []]])"
    ).replace("magazinesAmmoCargo _x", "_x")
    execute("ACME_fnc_oxygenTankTypes = {" + adapt(fn("oxygenTankTypes")) + "};"
        + "ACME_fnc_oxygenTankCarried = {" + adapt(carried) + "};" + r"""
        ACME_fnc_itemCount = {0};
        private _u = _medic;
        [([_u] call ACME_fnc_oxygenTankCarried) == "", "no tank must answer empty"] call _check;
        _u setVariable ["fixtureCargo", [[["ACME_OxygenTank_425", 0]], [], []]];
        [([_u] call ACME_fnc_oxygenTankCarried) == "", "a zero-charge tank is not a charged tank"] call _check;
        _u setVariable ["fixtureCargo", [[["ACME_OxygenTank_425", 283]], [["ACME_OxygenTank_255", 170]], []]];
        [([_u] call ACME_fnc_oxygenTankCarried) == "M9", "the M9 has less charge and goes first"] call _check;
        _u setVariable ["fixtureCargo", [[["ACME_OxygenTank_255", 170]], [], [["ACME_OxygenTank_425", 40]]]];
        [([_u] call ACME_fnc_oxygenTankCarried) == "D", "a started D is finished before a full M9"] call _check;
        [([_u, true] call ACME_fnc_oxygenTankCarried) isEqualTo ["D", "ACME_OxygenTank_425", "ACME_OxygenTank_425_Empty", 2, 40, 425, 283],
            "detail must name the debited tank and its container"] call _check;
        _u setVariable ["fixtureCargo", [[["ACME_OxygenTank_425", 50]], [["ACME_OxygenTank_255", 50]], []]];
        [([_u] call ACME_fnc_oxygenTankCarried) == "M9", "tie must go to the M9"] call _check;
    """)


# 4. Every draw path uses the rule and empties into the tank's own empty class.
def test_every_draw_path_accepts_either_tank():
    reserve = text(BREATHING / "functions/fnc_useOxygenTankReserve.sqf")
    assert "OxygenTank_425" not in reserve
    assert "private _tank = [_unit, true] call ACME_fnc_oxygenTankCarried;" in reserve
    assert '_tank params ["", "_fullClass", "_emptyClass", "_containerIndex", "_charge"];' in reserve
    assert "[_unit, _emptyClass, " in reserve
    assert "_container addMagazineAmmoCargo [_fullClass, 1, _newCount];" in reserve
    assert "[_unit, _packedEmpty] call ACEFUNC(common,addToInventory);" in reserve
    for name in ("nrbOxygenSource", "ventOxygenReserve", "ventOxygenDraw", "ventOxygenAck", "ventOxygenState",
                 "nrbTick", "nrbOxygenAck", "bvmOxygenSourceAllowed"):
        source = fn(name)
        assert "OxygenTank_425" not in source.split("*/", 1)[-1], name
        assert "425/283" not in source, name
    assert "[_source] call ACM_breathing_fnc_useOxygenTankReserve" in fn("nrbOxygenDraw")
    draw = fn("ventOxygenDraw")
    assert "[_source] call ACM_breathing_fnc_useOxygenTankReserve" in draw
    assert "[_source,_packedEmpty] call ace_common_fnc_addToInventory" in draw
    assert "_ledger set [_session,[_sequence,_kind,_ok,_remaining,_patient,_tankName,_remainingL]];" in draw
    ack = fn("ventOxygenAck")
    assert "count _receipt==7" in ack and "(_fullLitres/_fullUnits)" in ack
    # The tick opens each NRB request against the unit size of the tank the source will draw.
    tick = fn("nrbTick")
    assert "_request = [_u getVariable [\"ACME_nrb_session\", \"\"], _sequence, _now, _unitL];" in tick
    assert "_pending param [3," in fn("nrbOxygenAck")


# 5. Portable BVM oxygen: either charged tank.
def test_bvm_portable_source_accepts_either_tank():
    allowed = fn("bvmOxygenSourceAllowed")
    assert 'case "portable": {([_medic] call ACME_fnc_oxygenTankCarried) != ""};' in allowed


# 6. Refill: each empty refills to its own full class.
def test_refill_restores_each_tank_to_its_own_class():
    can = text(BREATHING / "functions/fnc_canRefillOxygenTank.sqf")
    refill = text(BREATHING / "functions/fnc_refillOxygenTank.sqf")
    assert "(call ACME_fnc_oxygenTankTypes) findIf {([_unit, _x select 1] call ACME_fnc_itemCount) > 0}" in can
    assert "if ([_unit, _x select 1] call ACME_fnc_itemTake) exitWith {_tank = _x;};" in refill
    assert '_tank params ["_fullClass", "_emptyClass"];' in refill
    assert "[_unit, _fullClass] call ACEFUNC(common,addToInventory);" in refill
    assert "[_unit, _emptyClass] call ACEFUNC(common,addToInventory);" in refill
    assert "OxygenTank_425" not in can and "OxygenTank_425" not in refill
    action = text(ROOT / "addons/core/CfgVehicles.hpp")
    assert "call EFUNC(breathing,canRefillOxygenTank)" in action


# 7. Stock: the D counts stay, M9s alongside.
def test_stock_carries_m9_beside_d():
    chest = fn("medicalChestStock")
    assert '"ACME_OxygenTank_425", "ACME_OxygenTank_255",' in chest
    loadout = text(ROOT / "addons/mission/ACM_TestZone.VR/defaultLoadout.sqf")
    assert '["ACME_OxygenTank_425",1,283]' in loadout
    assert '["ACME_OxygenTank_255",1,170]' in loadout
    crate = text(ROOT / "addons/core/CfgVehicles.hpp")
    assert "ADDMAGAZINE(ACME_OxygenTank_425,2);" in crate and "ADDMAGAZINE(ACME_OxygenTank_255,2);" in crate


# 8. The ventilator names the tank in use and its real litres.
def test_ventilator_shows_tank_in_use():
    state = fn("ventOxygenState")
    assert "[_attached,_usable,_liters,_class,_text]" in state
    assert 'format ["Oxygen connected (%1)",_tankName]' in state
    refresh = fn("ventPanelOxygenRefresh")
    assert 'format ["OXYGEN (%1)", (_types select _row) select 4]' in refresh
    reserve = fn("ventOxygenReserve")
    assert "_litres=_litres+_charge*_size/_full;" in reserve
    for name in ("ventOxygenClear", "ventOxygenCommit"):
        assert '_patient setVariable ["ACME_vent_o2Tank","",true];' in fn(name)
