"""The Talon II carry bag drawn by each machine on the wearer's spine (2026-12-13, fn_talonWorn.sqf).

The launcher slot's model is blank and the bag is a local object: no network traffic, no server work."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons" / "acme_sked_ace"
FN = ADDON / "functions" / "fn_talonWorn.sqf"


def code(path):
    """The file without its comments."""
    s = path.read_text(encoding="utf-8")
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def test_slot_model_is_blank_for_both_bags():
    cfg = (ADDON / "config.cpp").read_text(encoding="utf-8")
    bag = cfg[cfg.index("class ACME_TalonCarryBag: Launcher_Base_F"):cfg.index("class ACME_TestZone_Talon")]
    assert 'model = "\\A3\\Weapons_F\\empty.p3d";' in bag
    pack = bag[bag.index("class ACME_TalonCarryBag_Pack"):]
    assert "model" not in pack                       # inherits the blank model
    assert "class talonWorn {};" in cfg


def test_worn_bag_is_local_only():
    s = code(FN)
    assert s.count("createSimpleObject") == 2
    assert all(m.endswith("true]") for m in re.findall(r"createSimpleObject \[[^\n]*?\]", s))
    for word in ("publicVariable", "remoteExec", "createVehicle ", "setVariable [\"acme_sked_talonWornCopy\", _copy, true]",
                 "hideObjectGlobal", "CBA_fnc_globalEvent", "CBA_fnc_serverEvent"):
        assert word not in s, word
    # every setVariable is local (two arguments)
    for m in re.findall(r"setVariable \[([^\]]*)\]", s):
        assert m.count(",") == 1, m
    assert '"spine3"' in s and "attachTo [_unit, OFFSET, BONE, true]" in s


def test_started_on_machines_with_a_screen_only():
    post = code(ADDON / "XEH_postInit.sqf")
    i = post.index('["init"] call acme_sked_fnc_talonWorn')
    assert "if (hasInterface) then {" in post[max(0, i - 200):i]
    assert "if (!hasInterface" in code(FN)


def test_hidden_where_the_slot_would_be():
    s = code(FN)
    for cond in ("objectParent _unit", "isObjectHidden _unit", "cameraView in [\"INTERNAL\", \"GUNNER\"]"):
        assert cond in s, cond
