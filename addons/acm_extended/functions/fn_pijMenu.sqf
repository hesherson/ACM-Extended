/* Both body maps use the same independent head access buttons. Each is
   bound to one catheter and placed on the patient's side of the map.
   Return all occupied rectangles so bag labels can avoid these controls. */
disableSerialization;
params ["_display","_patient","_rect","_medication","_show","_selected",["_enabled",true]];
private _visible = _show && {!isNull _patient};
private _line = if (_visible) then {[_patient] call ACME_fnc_pijLine} else {[]};
private _placed = [];

private _onClick = {
    params ["_ctrl"];
    if (!ctrlShown _ctrl || {!ctrlEnabled _ctrl}) exitWith {};
    private _binding = _ctrl getVariable ["ACME_NeckBinding",[]];
    if (_binding isEqualTo []) exitWith {};
    _binding params ["_target","_identity","_uid","_epoch","_syringe"];
    if (isNull _target || {([_target] call ACME_fnc_clinicalEpoch) isNotEqualTo _epoch}) exitWith {};
    private _slot = _identity select 0;
    if (([_target,"head",_slot] call ACME_fnc_medicationLineIdentity) isNotEqualTo _identity) exitWith {};
    if (_slot == 2 && {(([_target] call ACME_fnc_pijLine) param [0,""]) isNotEqualTo _uid}) exitWith {};
    private _parent = ctrlParent _ctrl;
    if (_syringe) then {
        private _shown = _parent getVariable ["ACME_SK_ReturnPatient",objNull];
        if (isNull _shown) then {_shown = ACE_player;};
        if (_shown isEqualTo _target) then {[_ctrl] call ACME_fnc_skSiteClick;};
    } else {
        if (_parent isEqualTo findDisplay 86000 &&
            {(missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target",objNull]) isEqualTo _target}) then {
            _parent setVariable ["ACME_txDismantleArm",""];
            (_ctrl getVariable "ACME_TX_Access") call ACME_fnc_selectTransfusionAccess;
        };
    };
};

private _renderSite = {
    params ["_key","_site"];
    private _button = _display getVariable [_key,controlNull];
    private _ij = _site == 2;
    private _identity = if (!_visible) then {[]} else {
        if (_ij) then {_line param [4,[]]} else {[_patient,"head",_site] call ACME_fnc_medicationLineIdentity}
    };
    if (_identity isEqualTo []) exitWith {
        if (!isNull _button) then {
            _button setVariable ["ACME_NeckBinding",[]];
            [_button,"enable",false] call ACME_fnc_transfusionUiSet;
            [_button,"show",false] call ACME_fnc_transfusionUiSet;
        };
    };
    if (isNull _button) then {
        _button = _display ctrlCreate ["ACME_NeckAccessButton",-1];
        _button setVariable ["ACME_SK_Target",["head",_site,-1,true]];
        _button setVariable ["ACME_TX_Access",["head",true,_site]];
        _button ctrlAddEventHandler ["ButtonClick",_onClick];
        _display setVariable [_key,_button];
    };
    private _uid = if (_ij) then {_line select 0} else {""};
    private _side = if (_ij) then {_line select 1} else {["left","right"] select _site};
    private _gauge = if (_ij) then {_line select 2} else {
        switch (_identity select 2) do {case 2:{14}; case 5:{18}; case 6:{20}; default {16};}
    };
    _button setVariable ["ACME_NeckBinding",[_patient,_identity,_uid,[_patient] call ACME_fnc_clinicalEpoch,_medication]];
    private _bags = (_patient getVariable ["ACM_circulation_IV_Bags",createHashMap]) getOrDefault ["head",[]];
    private _bag = [_bags,_patient getVariable ["ACME_infusion_BagMedications",[]],true,_site] call ACME_fnc_transfusionAccessLabel;
    private _flush = ((_patient getVariable ["ACME_pendingFlush",[]]) findIf {
        (_x param [0,""]) == "head" && {(_x param [5,-2]) == _site} && {(_x param [6,[]]) isEqualTo _identity}
    }) >= 0;
    private _label = format ["%1 %2  %3G",["R","L"] select (_side == "left"),["EJ","IJ"] select _ij,_gauge];
    private _tip = format ["%1 %2G",["head",_site,false,_side] call ACME_fnc_skSiteName,_gauge];
    if (_bag != "") then {_tip = _tip + " - " + _bag;};
    if (_flush) then {_tip = _tip + " - Medication awaiting flush";};
    private _status = if (_flush) then {"Flush"} else {_bag};
    if (count _status > 7) then {_status = (_status select [0,6]) + "+";};
    if (_status != "") then {_label = _label + "  " + _status;};
    if ((_button getVariable ["ACME_NeckTip",""]) != _tip) then {
        _button ctrlSetTooltip _tip;
        _button setVariable ["ACME_NeckTip",_tip];
    };
    private _color = if (_selected == _site) then {["success",0.94] call ACME_fnc_a11yColor} else {[0.09,0.21,0.26,0.95]};
    if (_flush) then {_color = ["warning",0.94] call ACME_fnc_a11yColor;};
    if ((_button getVariable ["ACME_NeckColor",[]]) isNotEqualTo _color) then {
        _button ctrlSetBackgroundColor _color;
        _button setVariable ["ACME_NeckColor",_color];
    };

    _rect params ["_bx","_by","_bw","_bh"];
    private _w = 0.285 * _bw;
    private _h = 0.055 * _bh;
    private _u = [0.115,0.60] select (_side == "left");
    // Leave room for the humeral IO hit areas and their six-pixel margins.
    private _v = [0.12,0.055] select _ij;
    private _pos = [_bx+_u*_bw,_by+_v*_bh,_w,_h];
    [_button,"position",_pos] call ACME_fnc_transfusionUiSet;
    [_button,"text",_label] call ACME_fnc_transfusionUiSet;
    if ((_button getVariable ["ACME_NeckSize",[]]) isNotEqualTo [_w,_h,_label]) then {
        _button ctrlSetFontHeight (_h*0.61);
        private _width = ctrlTextWidth _button;
        if (_width > 0.94*_w) then {_button ctrlSetFontHeight (_h*0.61*0.94*_w/_width);};
        _button setVariable ["ACME_NeckSize",[_w,_h,_label]];
    };
    [_button,"enable",_enabled] call ACME_fnc_transfusionUiSet;
    [_button,"show",true] call ACME_fnc_transfusionUiSet;
    _placed pushBack _pos;
};
{[_x,_forEachIndex] call _renderSite} forEach ["ACME_EJ_LeftButton","ACME_EJ_RightButton","ACME_PIJ_Button"];
_placed
