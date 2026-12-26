"""B452: a blast is as strong as the real weight of its explosive, where ACE knows it.

The weight came from the game's damage number alone: a hand grenade counted as 40 g, the real one holds about 185 g.
ACE's fragmentation data (ace_frag_charge, grams) holds the real weight for most weapons. The function runs here in
SQF-VM; the game's config is a table here, with the numbers that ACE 3.21 and the game give these classes.
"""
import re

import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, execute

CHARGE = code(F / "fn_blastCharge.sqf")
SOLVE = code(F / "fn_blastSolve.sqf")
DETONATED = code(F / "fn_blastDetonated.sqf")

# class: [indirectHit, ace_frag_charge in grams (0: ACE has none)]
TABLE = {"GrenadeHand": (8, 185), "mini_Grenade": (4, 36), "G_40mm_HE": (8, 32), "Sh_155mm_AMOS": (125, 9979),
         "Bo_Mk82": (1100, 87000), "Mod_Shell": (60, 0), "Mod_Kilograms": (40, 0.5)}


def charge():
    body = CHARGE
    for old, new in (('configFile >> "CfgAmmo" >> _ammo', "_ammo"), ("!isClass _cfg", "!(_cfg in _classes)"),
                     ('getNumber (_cfg >> "indirectHit")', "((_table select (_classes find _cfg)) select 0)"),
                     ('getNumber (_cfg >> "ace_frag_charge")', "((_table select (_classes find _cfg)) select 1)")):
        assert old in body, old
        body = body.replace(old, new)
    assert "configFile" not in body and "getNumber" not in body
    names = ", ".join(f'"{name}"' for name in TABLE)
    rows = ", ".join(f"[{hit}, {grams}]" for hit, grams in TABLE.values())
    return f"private _classes = [{names}]; private _table = [{rows}]; ACME_fnc_blastCharge = {{{body}}};\n"


@pytest.mark.parametrize("name,kg", [
    ("GrenadeHand", 0.185),      # was 0.04
    ("mini_Grenade", 0.036),     # was 0.02
    ("G_40mm_HE", 0.04),         # the game's number gives more than the 32 g: no weapon is weaker than it was
    ("Sh_155mm_AMOS", 9.979),    # was 0.625
    ("Bo_Mk82", 87),             # was 5.5
    ("Mod_Shell", 0.3),          # ACE has nothing: as before
    ("Mod_Kilograms", 0.2),      # a mod that wrote kilograms: as before, not 0.5 g
    ("Unknown_Class", 0),        # the caller takes a hand grenade
    ("", 0),
])
def test_the_weight_of_what_went_off(name, kg):
    execute(charge() + f"""
        private _w = ["{name}"] call ACME_fnc_blastCharge;
        [abs (_w - {kg}) < 0.0005, str _w] call _check;
    """)


def test_a_mission_can_still_set_a_weight_and_can_have_the_old_weights():
    # (values are set back by hand: the VM keeps a cleared name as nothing instead of forgetting it)
    execute(charge() + """
        ACME_blast_tntOverride = createHashMapFromArray [["GrenadeHand", 0.5], ["Bo_Mk82", 0]];
        [(["GrenadeHand"] call ACME_fnc_blastCharge) == 0.5, "the override lost"] call _check;
        [(["Bo_Mk82"] call ACME_fnc_blastCharge) == 87, "an override of 0 counted"] call _check;
        ACME_blast_tntOverride = createHashMap;
        ACME_blast_useFillerWeight = false;
        [abs ((["GrenadeHand"] call ACME_fnc_blastCharge) - 0.04) < 0.0005, "the old weight"] call _check;
        ACME_blast_useFillerWeight = true; ACME_blast_tntPerFillerKg = 1.3;
        [abs ((["GrenadeHand"] call ACME_fnc_blastCharge) - 0.2405) < 0.0005, "the TNT factor"] call _check;
        ACME_blast_tntPerFillerKg = 1; ACME_blast_tntPerIndirectHit = 0.05;
        [abs ((["GrenadeHand"] call ACME_fnc_blastCharge) - 0.4) < 0.0005, "the game's number"] call _check;
        ACME_blast_tntPerIndirectHit = 0.005;
    """)


@pytest.mark.parametrize("away,doses", [(5, 1), (8, 1), (9, 0), (20, 0)])
def test_a_grenade_reaches_as_far_as_185_g_do(away, doses):
    """15 x the cube root of the weight: 8.5 m with 185 g, it was 5.1 m with 40 g."""
    source = re.sub(r"//[^\n]*", "", DETONATED)
    for old, new in (("local _u", "true"), ("alive _u", "true"), ('_u isKindOf "CAManBase"', "true"), ("getPosASL _u", f"[{away},0,0]"),
                     ('configFile >> "CfgAmmo" >> _ammo', "_ammo"), ("isClass _cfg", "true"),
                     ('getNumber (_cfg >> "indirectHitRange")', "6"), ("ASLToAGL _pos", "_pos")):
        assert old in source, old
        source = source.replace(old, new)
    source = re.sub(r'\(_pos\) nearEntities \["CAManBase", (.*?)\]\);', rf"(if ({away} <= (\1)) then {{[_man]}} else {{[]}}));", source)
    assert "nearEntities" not in source and "getNumber" not in source
    execute(charge() + 'ACME_sys_blastOverpressure = true; private _man = missionNamespace; private _doses = 0; CBA_missionTime = 100;'
            'ACME_fnc_blastSolve = {createHashMap}; ACME_fnc_blastApply = {_doses = _doses + 1;};'
            + f'[[0,0,0], "GrenadeHand"] call {{{source}}};'
            + f"[_doses == {doses}, str _doses] call _check;")


def test_the_search_and_the_pressure_use_the_same_weight():
    for text in (SOLVE, DETONATED):
        assert text.count("_wKg = [_ammo] call ACME_fnc_blastCharge;") == 1
        assert "ACME_blast_tntPerIndirectHit" not in text and "ACME_blast_tntOverride, createHashMap" not in text
        # a blast nobody can name is still a hand grenade
        assert "if (_wKg <= 0) then { _wKg = 0.18 };" in text
    assert "class blastCharge {};" in (F.parent / "config.cpp").read_text(encoding="utf-8")


def test_the_cost_note_names_the_wider_search():
    # (the first note said "nothing on the network": the men in the wider ring do get their values sent)
    charge = (F / "fn_blastCharge.sqf").read_text(encoding="utf-8")
    assert "nothing on the network" not in charge and "grows with the cube root of the weight" in charge
    blast = (F / "fn_blastDetonated.sqf").read_text(encoding="utf-8")
    assert 'private _radius = ((15 * (_wKg ^ (1/3))) min (missionNamespace getVariable ["ACME_blast_maxRadius", 150])) max 3;' in blast
    for kg, metres in ((0.04, "5.1 m"), (0.185, "8.5 m"), (0.625, "12.8 m"), (9.979, "32.3 m"), (5.5, "26.5 m"), (87, "66 m")):
        assert abs(15 * kg ** (1 / 3) - float(metres.split()[0])) < 0.6, (kg, 15 * kg ** (1 / 3))
        assert metres in charge, metres
