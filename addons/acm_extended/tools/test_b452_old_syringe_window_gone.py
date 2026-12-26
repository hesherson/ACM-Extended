"""B452, choice 22, first half: the old syringe window is removed.

No menu entry, key or other code opened it any more (the Narc Box draws syringes in its own window, 84000). With it go
its ten functions, its window class (idd 86300), the leftover copy of that class in ui/items, and the code that put the
window back after the flashlight menu. Players see nothing of it.
"""
import re
from pathlib import Path

from test_b451_hands_free import code
from test_menu_death_lifecycle import F

ADDONS = F.parents[1]
CONFIG = (F.parent / "config.cpp").read_text(encoding="utf-8")


def sources():
    for path in ADDONS.rglob("*"):
        if path.suffix.lower() in (".sqf", ".hpp", ".cpp", ".h", ".inc") and path.is_file():
            yield path, path.read_text(encoding="utf-8", errors="replace")


def test_its_files_are_gone():
    assert not list(F.glob("fn_syringeKit*.sqf"))
    assert not (F.parent / "ui" / "items" / "SyringeKit_dialog.hpp").exists()


def test_nothing_names_the_window_or_its_functions():
    names = re.compile(r"ACME_SyringeKit_Dialog|ACME_fnc_syringeKit|class syringeKit|ACME_SK_DLG|ACME_SK_snap|ACME_SK_PFH"
                       r"|ACME_SK_InitDisplay", re.I)
    hits = [(str(path.relative_to(ADDONS)), m.group(0)) for path, text in sources() for m in [names.search(text)] if m]
    assert not hits, hits
    assert not re.search(r"\bidd\s*=\s*86300\b", CONFIG)


def test_the_windows_that_come_back_after_the_flashlight_menu_are_the_four_that_exist():
    light = code(F / "fn_installLightKey.sqf")
    reopen = code(F / "fn_minigameReopen.sqf")
    for window, handle in (("ACME_IVMinigame_Dialog", "ACME_IV_DLG"), ("ACME_ChestSeal_Dialog", "ACME_CS_DLG"),
                           ("ACME_Thoracostomy_Dialog", "ACME_Thora_DLG"), ("ACME_Laryngoscopy_Dialog", "ACME_laryngo_dlg")):
        assert f'_reopen = "{window}";' in light, window
        assert f'uiNamespace getVariable ["{handle}", displayNull]' in reopen, handle
        assert re.search(rf"class {window}\b", CONFIG), window
    assert reopen.count("[_c] call ACME_fnc_minigameOpen;") == 1
    assert "86300" not in code(F / "fn_initMinigameInteractionRuntime.sqf")


def test_the_narc_box_is_untouched():
    # its menu entry, its draw action and its own functions keep their old names, which start the same way
    for piece in ("class ACME_SyringeKit {", "class ACME_SyringeKit_PushEpi {", "class ACME_SyringeKit_DrawPatient: CheckPulse {",
                  "class skOpenDraw {};", "class skUiTick {};", "class skInject {};"):
        assert piece in CONFIG, piece
    for name in ("fn_skOpenDraw.sqf", "fn_skUiTick.sqf", "fn_skInject.sqf", "fn_skClose.sqf"):
        assert (F / name).exists(), name
    assert '"ACME_SK_Shade"] call ACME_fnc_darknessShade;' in code(F / "fn_skUiTick.sqf")
    # the two epinephrine helpers the old window shared are still used by the Narc Box
    assert "ACME_fnc_epinephrinePrepare" in code(F / "fn_salineFlush.sqf")
    assert "ACME_fnc_epinephrineRecipe" in code(F / "fn_skFlushSave.sqf")


def test_the_config_still_closes_every_class_it_opens():
    text = re.sub(r"//[^\n]*|/\*.*?\*/", "", re.sub(r'"(?:[^"]|"")*"', '""', CONFIG), flags=re.S)
    assert text.count("{") == text.count("}"), (text.count("{"), text.count("}"))
