"""Exercise the medical menu's IV rows and shared neck controls in SQF-VM."""
from functools import cache
import re

import pytest

from paa import read_paa
from test_b159_body_icons import setup as body_controls
from test_menu_death_lifecycle import ROOT, adapt, execute, expand_macros, read


@cache
def menu():
    gui = ROOT / "addons/gui"
    injury = (gui / "overrides/fnc_updateInjuryList.sqf").read_text()
    color = re.search(r"private _circulationColor = [^;]+;", injury)[0]
    start = injury.index("private _bodyPartIV =")
    rows = injury[start:injury.index("// AED", start)]
    rows = expand_macros(rows, ("GET_IV", "ACM_IV_PLACEMENT_DEFAULT_0", "ACM_IV_P_SITE_DEFAULT_0",
                                "ACM_IV_16G_M", "ACM_IV_14G_M"))
    # Both the GUI macros and the later relabel hooks use the same string table.
    rows = re.sub(r"LELSTRING\(circulation,IV_(\d+g)\)", r'"\1 IV"', rows)
    rows = re.sub(r"LELSTRING\(circulation,IV_(\w+)\)", r'"STR_ACM_Circulation_IV_\1"', rows)
    bags = (gui / "functions/fnc_getBodyPartIVBags.sqf").read_text()
    bags = bags.replace("STR_ACM_Circulation_GUI_TransfusingVolume_Saline_Short", "NS")

    # SQF-VM lacks continue. Scope each gauge correction to just its current row.
    gauge = read("ivGaugeRelabel").replace("private _entryIndex =", "call { private _entryIndex =")
    gauge = gauge.replace("then {continue;}", "exitWith {}").replace("} forEach _entries;", "}; } forEach _entries;")
    runtime = read("registerClinicalMenuPresentationRuntime")
    handlers = re.findall(r'\["ace_medical_gui_updateInjuryListPart", (\{.*?\})\] call CBA_fnc_addEventHandler;', runtime, re.S)
    relabel = [h for h in handlers if "ACME_fnc_ivGaugeRelabel" in h or '"(EJ)"' in h]
    assert len(relabel) == 2

    # Keep the shared control registry, replacing its dummy palette and artwork.
    return body_controls() + f"""
        ACME_fnc_ejTexturePath = {{{adapt(read("ejTexturePath"))}}};
        ACME_fnc_a11yColor = {{{adapt(read("a11yColor"))}}};
        ACME_fnc_pijLine = {{{adapt(read("pijLine"))}}};
        ACME_fnc_ivGaugeRelabel = {{{adapt(gauge)}}};
        ACM_gui_fnc_getBodyPartIVBags = {{{adapt(bags)}}};
        private _relabel = [{adapt(",".join(relabel))}];
    """ + """
        private _draw = {
            params ["_target", ["_selectionN",0]];
            private _selectionBodyPart = ["head","body","leftarm"] select _selectionN;
            private _entries = [];
            """ + color + adapt(rows, "gui") + """
            { [1410,_target,_selectionN,_entries,_selectionBodyPart] call _x; } forEach _relabel;
            [uiNamespace,_target] call ACME_fnc_updateEJImage;
            _entries
        };
        private _visible = {
            ["7290020","7290021","7290022","7290023"] apply {
                _controlValues getOrDefault [_x+":ctrlShow",false]
            }
        };
        private _green = [0.2,0.6,0.2,1];
        private _seat = {
            params ["_side","_gauge","_type"];
            _patient setVariable ["ACM_circulation_IV_Placement", [[1,2,_type],[0,0,0],[0,0,1]]];
            _patient setVariable ["ACME_clinicalEpoch",3];
            _patient setVariable ["ACME_medicationLineGenerations",createHashMapFromArray [["head:2",7]]];
            _patient setVariable ["ACME_pijLine",["uid",_side,_gauge,3,[2,7,_type]]];
        };
        private _ejRows = [["16g IV (EJ)",_green],["14g IV (EJ)",_green]];
    """


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("gauge,kind", [(14, 2), (16, 1), (18, 5), (20, 6)])
def test_ij_label_and_icon_coexist_with_both_ejs(side, gauge, kind):
    execute(menu() + f'''
        ["{side}",{gauge},{kind}] call _seat;
        private _left = "{side}" == "left";
        private _label = "{gauge}g IV (IJ)";
        private _kind = {kind};
        private _art = "iv_ej_{side}_ca.paa";
    ''' + r'''
        private _rows = [_patient] call _draw;
        [_rows isEqualTo (_ejRows + [[_label,_green]]),"wrong gauge, site or row color"] call _check;
        [(call _visible) isEqualTo [true,true,_left,!_left],"wrong neck side"] call _check;
        private _id = ["7290023","7290022"] select _left;
        [(_controlValues get (_id+":ctrlSetText")) find _art >= 0,"wrong catheter image"] call _check;
        [(_controlValues get (_id+":ctrlSetTextColor")) isEqualTo [0.2,0.65,0.2,1],"missing IV tint"] call _check;
        _patient setVariable ["ACM_circulation_IV_Bags",createHashMapFromArray [["head",[["Saline",42,_kind,2,true]]]]];
        [([_patient] call _draw) isEqualTo (_ejRows + [[_label+" [NS: 42ml]",_green]]),"bag assigned to wrong line"] call _check;
        [([_patient,2] call _draw) isEqualTo [["16g IV (STR_ACM_Circulation_IV_Lower)",_green]],"limb slot became IJ"] call _check;
        [count _created == count (_created arrayIntersect _created),"duplicate neck controls"] call _check;
    ''')


@cache
def body_alpha():
    return read_paa(ROOT / "addons/gui/ui/body_background.paa")[1]


@pytest.mark.parametrize("side,ij_dx,ej_dx", [("left", 3, 7), ("right", -5, -9)])
def test_lateral_ij_and_same_side_ej_clear_each_other(side, ij_dx, ej_dx):
    # Check rendered pixels, not just the origins of the full-canvas controls.
    import numpy as np

    body = body_alpha()
    art = read_paa(ROOT / f"addons/acm_extended/ui/iv/iv_ej_{side}_ca.paa")[1]
    y, x = np.nonzero(art >= 32)
    x = (x + 0.5) * 1024 / art.shape[1]
    y = (y + 0.5) * 1024 / art.shape[0]
    ix, iy = x + ij_dx, y - 12
    ex, ey = x + ej_dx, y + 16
    assert np.min((ix - 512) * (1 if side == "left" else -1)) >= 9
    assert np.mean(body[(iy * body.shape[0] / 1024).astype(int),
                        (ix * body.shape[1] / 1024).astype(int)] >= 32) > 0.97
    assert np.min((ix[:, None] - ex) ** 2 + (iy[:, None] - ey) ** 2) >= 6 ** 2

    execute(menu() + f'''
        private _side = "{side}";
        private _ij = [{ij_dx}/1024,-12/1024,1,1];
        private _ej = [{ej_dx}/1024,16/1024,1,1];
    ''' + r'''
        private _left = _side == "left";
        private _ijKey = (["7290023","7290022"] select _left) + ":ctrlSetPosition";
        private _ejKey = (["7290021","7290020"] select _left) + ":ctrlSetPosition";
        private _other = (["7290020","7290021"] select _left) + ":ctrlSetPosition";
        private _base = [0,0,1,1];
        _patient setVariable ["ACM_circulation_IV_Placement",[[1,2,0]]];
        [_patient] call _draw;
        [(_controlValues get _ejKey) isEqualTo _base,"unpaired EJ moved"] call _check;
        [_side,18,5] call _seat;
        [_patient] call _draw;
        [(_controlValues get _ijKey) isEqualTo _ij,"wrong IJ offset"] call _check;
        [(_controlValues get _ejKey) isEqualTo _ej,"paired EJ overlaps IJ"] call _check;
        [(_controlValues get _other) isEqualTo _base,"opposite EJ moved"] call _check;
        _patient setVariable ["ACME_pijLine",[]];
        [_patient] call _draw;
        [(_controlValues get _ejKey) isEqualTo _base,"EJ failed to reset after IJ removal"] call _check;
    ''')


def test_invalid_or_removed_ij_clears_both_views_without_hiding_ej():
    execute(menu() + r'''
        ["left",18,5] call _seat;
        private _checkCleared = {
            [([_patient] call _draw) isEqualTo _ejRows,"stale IJ row or missing EJ"] call _check;
            [(call _visible) isEqualTo [true,true,false,false],"stale IJ icon or missing EJ"] call _check;
        };
        private _expected = _ejRows + [["18g IV (IJ)",_green]];
        [([_patient] call _draw) isEqualTo _expected,"initial IJ missing"] call _check;
        (_patient getVariable "ACME_medicationLineGenerations") set ["head:2",8];
        call _checkCleared;
        _patient setVariable ["ACME_pijLine",["new","right",18,3,[2,8,5]]];
        [([_patient] call _draw) isEqualTo _expected,"replacement IJ missing"] call _check;
        [(call _visible) isEqualTo [true,true,false,true],"old side retained"] call _check;
        [([missionNamespace] call _draw) isEqualTo [],"patient switch retained line"] call _check;
        [(call _visible) isEqualTo [false,false,false,false],"patient switch retained icon"] call _check;
        [([_patient] call _draw) isEqualTo _expected,"IJ lost after returning"] call _check;
        _patient setVariable ["ACME_pijLine",[]];
        call _checkCleared;
        _patient setVariable ["ACM_circulation_IV_Placement",[[1,2,0]]];
        call _checkCleared;
        ["left",18,5] call _seat;
        _patient setVariable ["ACM_circulation_IV_Placement",[[0,0,5]]];
        [([_patient] call _draw) isEqualTo [["18g IV (IJ)",_green]],"IJ alone lost its label"] call _check;
        [(call _visible) isEqualTo [false,false,true,false],"IJ alone lost its icon"] call _check;
        _patient setVariable ["ACME_clinicalEpoch",4];
        [([_patient] call _draw) isEqualTo [],"prior episode retained row"] call _check;
        [(call _visible) isEqualTo [false,false,false,false],"prior episode retained icon"] call _check;
        [count _events == 0,"menu emitted network writes"] call _check;
    ''')
