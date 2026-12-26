"""B452: a group of the medical menu that holds one row shows that row itself.

Runs the grouping of the real renderer (fnc_updateActions.sqf) in SQF-VM.
"""
import json
import re

import pytest
from test_menu_death_lifecycle import ROOT, execute

SOURCE = (ROOT / "addons/gui/overrides/fnc_updateActions.sqf").read_text(encoding="utf-8")


def grouping():
    part = SOURCE.split("private _out = [];", 1)[1].split("_menuActions = _out;", 1)[0]
    assert "ACME_fnc_menuDropdownState" in part and "count _live == 1" in part
    # the header's click handler is not what is tested here, and reads controls
    part = re.sub(r"params \['_button'\];.*?ACME_menuNextPaint', 0\];\s*\}, \[\]", "}, []", part, count=1, flags=re.S)
    # SQF-VM lacks getOrDefault on maps; only the names of the test's one group are looked up
    return part.replace("_nameKeys getOrDefault [_name, '']", "''")


@pytest.mark.parametrize("shown,is_open,expected", [
    ([True, False], False, ["Plain", "View Tempus Pro"]),
    ([True, False], True, ["Plain", "View Tempus Pro"]),
    ([False, True], True, ["Plain", "Disconnect"]),
    ([True, True], False, ["Plain", "[+]Tempus Pro"]),
    ([True, True], True, ["Plain", "[-]Tempus Pro", ">View Tempus Pro", ">Disconnect"]),
    ([False, False], True, ["Plain"]),
])
def test_rows(shown, is_open, expected):
    a, b = (str(v).lower() for v in shown)
    execute(f'''
        private _selectedCategory = "advanced"; private _clinicalDescriptors = false;
        private _asBool = {{params ["_v"]; _v}};
        private _markC = "[+]"; private _markO = "[-]"; private _indent = ">";
        private _open = {'["pro"]' if is_open else '[]'};
        private _groups = [["pro", "Tempus Pro", "advanced", []]];
        private _buckets = createHashMap; _buckets set ["pro", []]; private _nameKeys = createHashMap;
        private _menuActions = [
            ["View Tempus Pro", "advanced", {{{a}}}, {{}}, [], "", [], "", "view", "pro"],
            ["Plain", "advanced", {{true}}, {{}}, [], "", [], "", "plain", ""],
            ["Disconnect", "advanced", {{{b}}}, {{}}, [], "", [], "", "off", "pro"]
        ];
        private _out = [];
        {grouping()}
        private _names = _out apply {{_x select 0}};
        [_names isEqualTo {json.dumps(expected)}, format ["rows %1", _names]] call _check;
        [({{(_x param [7, ""]) != ""}} count _out) == {1 if all(shown) else 0}, "only a heading folds"] call _check;
    ''')
