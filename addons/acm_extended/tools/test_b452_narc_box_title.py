"""B452: the Narc Box names the picked drug at the top (it always said "No Medication Selected")."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
F = ROOT / "addons/acm_extended/functions"


def read(name):
    return (F / f"fn_{name}.sqf").read_text(encoding="utf-8")


def test_one_script_writes_the_title_of_the_preparation_page():
    title = read("skTitle")
    assert "displayCtrl 84001" in title and "ctrlText _title != _text" in title  # written only when it changes
    assert "[_display] call ACME_fnc_skTitle" in read("skSetView")
    assert "No Medication Selected" not in re.sub(r"/\*.*?\*/", "", read("skSetView") + title, flags=re.S)


def test_it_follows_the_highlighted_row():
    # the green row is lbCurSel of the hidden list (fn_skUiTick); the title reads the same list, right after its refresh
    assert "lbCurSel _list" in read("skTitle") and "displayCtrl 84006" in read("skTitle")
    tick = read("skUiTick")
    assert re.search(r"call ACME_fnc_skListRefresh;\s*\[_d\] call ACME_fnc_skTitle;", tick)


def test_the_body_map_and_a_bag_being_filled_keep_their_own_lines():
    title = read("skTitle")
    assert title.index('== "body") exitWith') < title.index("ctrlSetText")
    assert title.index("ACME_SK_Return") < title.index("ctrlSetText")


def test_the_words_exist_in_the_string_table():
    table = (ROOT / "addons/circulation/stringtable.xml").read_text(encoding="utf-8")
    for key in re.findall(r'localize "STR_ACM_Circulation_(\w+)"', read("skTitle")):
        assert f'ID="STR_ACM_Circulation_{key}"' in table
