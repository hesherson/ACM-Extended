"""Exercise independent neck buttons in both body maps with simulated engine controls."""
import pytest
from test_menu_death_lifecycle import adapt, execute, read
from test_bounded_normal_push_lifetime import setup as push_setup
from test_bounded_flush_patient_context import source as click_source


def lines(side="left", gauge=18):
    iv_type = {14: 2, 16: 1, 18: 5, 20: 6}[gauge]
    functions = ("pijLine","medicationLineIdentity","transfusionAccessValid","skSiteName","transfusionFluidShorthand","transfusionAccessLabel")
    return "\n".join("ACME_fnc_"+name+"={"+adapt(read(name))+"};" for name in functions) + f'''
    private _verifiedPIJ = ["pij-a","{side}",{gauge},0,[2,16,{iv_type}]];
    _patient setVariable ["ACME_pijLine",_verifiedPIJ];
    _patient setVariable ["ACM_circulation_IV_Placement",[[2,1,{iv_type}],[0,0,0]]];
    ''' + r'''
    _patient setVariable ["ACME_medicationLineGenerations",createHashMapFromArray [["head:2",16]]];
    private _replaceEJ = {
        private _slots = +(_patient getVariable "ACM_circulation_IV_Placement");
        (_slots select 0) set [1,0];
        _patient setVariable ["ACM_circulation_IV_Placement",_slots];
    };
    private _replacePIJ = {
        private _next = +_verifiedPIJ;
        _next set [0,"pij-b"];
        _patient setVariable ["ACME_pijLine",_next];
    };
    '''


def menu(side, gauge):
    body = read("pijMenu")
    # Replace the native UI commands. The actual click closure and data bindings run as shipped.
    for old, new in [
        ('_display ctrlCreate ["ACME_NeckAccessButton",-1]', '([uiNamespace,missionNamespace,parsingNamespace] select _site)'),
        ('_button ctrlAddEventHandler ["ButtonClick",', '_button setVariable ["click",'),
        ('_button ctrlSetBackgroundColor _color;', ''),
        ('_button ctrlSetTooltip _tip;', ''),
        ('ctrlTextWidth _button', '0'),
        ('_button ctrlSetFontHeight (_h*0.61);', ''),
        ('ctrlParent _ctrl', '_canvas'),
        ('findDisplay 86000', '_canvas'),
        ('ctrlShown _ctrl', '(_ctrl getVariable ["show",false])'),
        ('ctrlEnabled _ctrl', '(_ctrl getVariable ["enable",false])'),
    ]:
        assert old in body
        body = body.replace(old, new)
    return lines(side, gauge) + 'private _menu={' + adapt(body) + '};' + r'''
    private _canvas = missionNamespace;
    _canvas setVariable ["ACME_SK_ReturnPatient",_patient];
    ACM_circulation_TransfusionMenu_Target = _patient;
    ACME_fnc_transfusionUiSet = {params ["_c","_key","_value"];_c setVariable [_key,_value];};
    ACME_fnc_a11yColor = {[1,1,1,1]};
    private _selected = [];
    ACME_fnc_selectTransfusionAccess = {_selected pushBack +_this;};
    ACME_fnc_skSiteClick = {_selected pushBack ((_this select 0) getVariable "ACME_SK_Target");};
    private _click = {private _button=_canvas getVariable "ACME_PIJ_Button";
        [_button] call (_button getVariable "click");};
    '''


@pytest.mark.parametrize("hc", [True, False])
def test_independent_routes_and_names(hc):
    execute(lines() + f"ACME_hc_descriptors={str(hc).lower()};" + r'''
        ACM_circulation_fnc_hasIV={true}; ACM_circulation_fnc_hasIO={true};
        { [[_patient,"head",true,_x] call ACME_fnc_transfusionAccessValid,"head IV"] call _check; } forEach [0,1,2];
        [(["head",0,false] call ACME_fnc_skSiteName)=="Left EJ","left EJ"] call _check;
        [(["head",1,false] call ACME_fnc_skSiteName)=="Right EJ","right EJ"] call _check;
        [(["head",2,false] call ACME_fnc_skSiteName)=="Peripheral IJ","IJ"] call _check;
        [(["head",2,false,"left"] call ACME_fnc_skSiteName)=="Left peripheral IJ","IJ side"] call _check;

        (_patient getVariable "ACME_medicationLineGenerations") set ["head:2",17];
        [!([_patient,"head",true,2] call ACME_fnc_transfusionAccessValid),"stale IJ"] call _check;
        [[_patient,"head",true,1] call ACME_fnc_transfusionAccessValid,"EJ lost"] call _check;

        [[_patient,"body",false,0] call ACME_fnc_transfusionAccessValid,"IO lost"] call _check;
    ''')


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("gauge", [14, 16, 18, 20])
@pytest.mark.parametrize("medication", [True, False])
def test_independent_neck_buttons_and_replacement(side, gauge, medication):
    execute(menu(side, gauge) + f'''
        private _med = {str(medication).lower()};
        private _name = "{side[0].upper()} IJ  {gauge}G";
    ''' + r'''
        _patient setVariable ["ACM_circulation_IV_Bags",createHashMapFromArray [["head",[
            ["Plasma",250,1,1,true],["Saline",250,5,2,true]
        ]]]];
        _patient setVariable ["ACME_pendingFlush",[["head",0,0,0,0,2,[2,15,5]]]];
        private _render = [_canvas,_patient,[0,0,1,1],_med,true,-1];
        private _panel = _render call _menu;
        [count _panel == 3,"missing lines"] call _check;
        _panel params ["_left","_right","_ij"];
        [((_right select 0)+(_right select 2)) < 0.45 && {(_left select 0) > 0.55},"EJ overlaps neck"] call _check;
        [((_ij select 1)+(_ij select 3)) < (_left select 1),"IJ overlaps EJ"] call _check;
        [(_ij select 0) == (([_right,_left] select ((_verifiedPIJ select 1) == "left")) select 0),"IJ on wrong side"] call _check;
        private _l = _canvas getVariable "ACME_EJ_LeftButton";
        private _r = _canvas getVariable "ACME_EJ_RightButton";
        [(_l getVariable "text") == "L EJ  14G","left gauge or incorrect bag"] call _check;
        [(_r getVariable "text") == "R EJ  16G  P","right gauge or missing bag"] call _check;
        [_l] call (_l getVariable "click");
        [_r] call (_r getVariable "click");
        private _routes = if (_med) then {[["head",0,-1,true],["head",1,-1,true]]} else {[["head",true,0],["head",true,1]]};
        [_selected isEqualTo _routes,"wrong EJ target"] call _check;
        (_patient getVariable "ACME_medicationLineGenerations") set ["head:0",1];
        [_l] call (_l getVariable "click");
        call _replaceEJ;
        [_r] call (_r getVariable "click");
        [_selected isEqualTo _routes,"stale EJ click"] call _check;
        _selected = [];
        [count (_render call _menu) == 2 && {!(_r getVariable "show")} && {_l getVariable "show"},"EJ removal"] call _check;
        private _ctrl = _canvas getVariable "ACME_PIJ_Button";
        [(_ctrl getVariable "text") == _name+"  NS","wrong gauge, bag or side"] call _check;
        _patient setVariable ["ACME_pendingFlush",[["head",0,0,0,0,2,_verifiedPIJ select 4]]];
        _render call _menu;
        [(_ctrl getVariable "text") == _name+"  Flush","missing flush"] call _check;
        call _click;
        private _expected = [if (_med) then {["head",2,-1,true]} else {["head",true,2]}];
        [_selected isEqualTo _expected,"wrong click"] call _check;
        call _replacePIJ; call _click;
        _render set [4,false]; _render call _menu; call _click;
        _render set [4,true]; _render set [6,false]; _render call _menu; call _click;
        _patient setVariable ["ACME_pijLine",[]]; _render call _menu; call _click;
        [(_selected isEqualTo _expected) && {!(_ctrl getVariable "show")},"stale or hidden click"] call _check;
        [(_l getVariable "show") && {!(_l getVariable "enable")},"EJ label missing while disabled"] call _check;
        _render set [6,true];
        [count (_render call _menu) == 1,"unverified IJ visible"] call _check;
        _patient setVariable ["ACME_clinicalEpoch",42];
        [_l] call (_l getVariable "click");
        [_selected isEqualTo _expected,"button survived patient reset"] call _check;
    ''')


@pytest.mark.parametrize("medication", [True, False])
def test_refresh_shows_only_existing_lines_and_moves_ij_to_the_new_side(medication):
    execute(menu("left", 20) + f"private _med = {str(medication).lower()};" + r'''
        private _render = [_canvas,_patient,[0,0,1,1],_med,true,-1];
        private _keys = ["ACME_EJ_LeftButton","ACME_EJ_RightButton","ACME_PIJ_Button"];
        _render call _menu;
        {
            private _head = _x;
            _patient setVariable ["ACM_circulation_IV_Placement",[_head]];
            private _rects = _render call _menu;
            [count _rects == ({_x>0} count _head),"wrong number of active buttons"] call _check;
            {
                private _ctrl = _canvas getVariable _x;
                private _present = (_head select _forEachIndex) > 0;
                [(_ctrl getVariable "show") isEqualTo _present,"stale label"] call _check;
                [(_ctrl getVariable "enable") isEqualTo _present,"stale click target"] call _check;
            } forEach _keys;
        } forEach [[0,0,0],[2,0,0],[0,1,0],[0,0,6],[2,0,6],[0,1,6],[2,1,0],[2,1,6]];
        private _next = +_verifiedPIJ;
        _next set [0,"right-ij"];
        _next set [1,"right"];
        _patient setVariable ["ACME_pijLine",_next];
        private _rects = _render call _menu;
        private _ij = _canvas getVariable "ACME_PIJ_Button";
        [(_ij getVariable "text") == "R IJ  20G","stale side"] call _check;
        [((_rects select 2) select 0) == ((_rects select 1) select 0),"stale position"] call _check;
    ''')


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("site", [0, 1, 2])
def test_button_stages_and_confirms_the_requested_neck_line(side, site):
    # Only the final handoff to skInjectSite is recorded. Use the actual button
    # handler, route selection, confirmation and scheduled push callbacks.
    execute(push_setup() + menu(side, 20)
            + "ACME_fnc_skSiteClick={" + click_source("skSiteClick") + "};"
            + f"private _slot={site};" + r'''
        private _clickedDisplay = _drawDisplay;
        [_canvas,_patient,[0,0,1,1],true,true,-1] call _menu;
        private _key = ["ACME_EJ_LeftButton","ACME_EJ_RightButton","ACME_PIJ_Button"] select _slot;
        private _control = _canvas getVariable _key;
        [_control] call (_control getVariable "click");
        [(uiNamespace getVariable "ACME_SK_PendingInjection") isEqualTo ["head",_slot,"vascular"],"staged wrong site"] call _check;
        [call ACME_fnc_skConfirmInjection,"push rejected"] call _check;
        0 call _runWait;
        1 call _runWait;
        [count _delivered == 1 && {((_delivered select 0) select 4) == _slot},"wrong line at handoff"] call _check;
    ''')
