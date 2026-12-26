"""B452: the step hints are on for a new player.

The option "Show step hints in procedure windows" started off. It starts on now; the three places that show a hint
line hide it only for a player who turned the option off, also before the options are loaded.
(That the option itself is registered as on is in test_b451_options_have_readers.py.)
"""
import re

from test_b451_hands_free import code
from test_menu_death_lifecycle import F

READERS = {"fn_hangBagHint.sqf": "_show = false;", "fn_ivMinigameInit.sqf": "(_display displayCtrl 86503) ctrlShow false;",
           "fn_laryngoInit.sqf": "(_display displayCtrl 87810) ctrlShow false;"}


def test_each_hint_line_is_hidden_only_when_the_option_is_off():
    for name, hide in READERS.items():
        text = code(F / name)
        reads = re.findall(r'getVariable \["ACME_ui_helpText", (\w+)\]', text)
        assert reads == ["true"], (name, reads)
        assert 'if (!(missionNamespace getVariable ["ACME_ui_helpText", true])) then { ' + hide + " }" in text, name


def test_nothing_else_reads_the_option_with_another_start_value():
    for path in sorted(F.glob("*.sqf")):
        if "ACME_ui_helpText" in (text := path.read_text(encoding="utf-8", errors="replace")):
            assert not re.search(r'"ACME_ui_helpText", false\]', text), path.name


def test_the_manual_and_the_readme_say_that_the_line_is_there():
    # (both said it could be switched on, from when it started off)
    table = (F.parent / "stringtable.xml").read_text(encoding="utf-8")
    tip = table.split('<Key ID="STR_ACME_Manual_Keys_Tip">', 1)[1].split("</Key>", 1)[0]
    assert tip.count("says what to do next. To hide it: Addon Options, ACME: Interface, Show step hints in procedure windows.") == 2
    assert "switched on" not in tip
    readme = (F.parents[2] / "README.md").read_text(encoding="utf-8")
    assert "To hide it: **Addon Options → ACME: Interface → Show step hints in procedure windows**." in readme
    assert "window is off by default" not in readme
