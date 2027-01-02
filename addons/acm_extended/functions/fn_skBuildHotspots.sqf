/* Reuse native patient artwork; tint only selectable IV/IO and IM overlays.
   The UI tick refreshes native clinical state separately and never publishes it. */
disableSerialization;
private _display = findDisplay 84000;
if (isNull _display) exitWith {};
private _group = _display displayCtrl 84140;
private _patient = _display getVariable ["ACME_SK_ReturnPatient", objNull];
if (isNull _patient) then {_patient = ACE_player;};
private _body = (uiNamespace getVariable ["ACME_SK_View", "syringe"]) == "body";
private _tagEditMode = uiNamespace getVariable ["ACME_SK_TagEditMode", false];
private _carouselBusy = uiNamespace getVariable ["ACME_SK_CarouselBusy", false];
private _layoutReady = diag_tickTime >= (_display getVariable ["ACME_SK_LayoutBusyUntil", 0]);
private _route = uiNamespace getVariable ["ACME_SK_Route", "vascular"];
private _flush = uiNamespace getVariable ["ACME_SK_SelFlush", ""];
if (_flush != "") then {_route = "vascular"; uiNamespace setVariable ["ACME_SK_Route", _route];};
private _syringeStore = [ACE_player] call ACME_fnc_skStoreEnsureIds;
// Resolve the same fallback selection the carousel uses. Requiring a pre-existing stable ID here could leave
// the route visually selected while every site stayed hidden until the carousel happened to repaint first.
private _syringeIndex = [_syringeStore] call ACME_fnc_skSelectedIndex;
private _deliveryReady = (_flush != "") || {_syringeIndex >= 0};
private _routeChanged = (_display getVariable ["ACME_SK_LastRoute", ""]) != _route;
_display setVariable ["ACME_SK_LastRoute", _route];
[_display, _routeChanged] call ACME_fnc_skUpdateBody;
private _rect = _display getVariable ["ACME_SK_BodyRect", [0,0,0,0]];
_rect params ["_bx", "_by", "_bw", "_bh"];
// fn_skUpdateBody owns group visibility. Never re-show it after applying patient masks.
// Split route selector: selected side green, unselected side grey. A selected flush is necessarily vascular, so
// the IM side is disabled until the flush is cleared.
private _ivBtn = _display displayCtrl 84151;
private _imBtn = _display displayCtrl 84154;
private _ivBack = _display displayCtrl 84155;
private _imBack = _display displayCtrl 84156;
private _green = [0.20,0.65,0.20,0.92];
private _gray = [0.20,0.20,0.20,0.72];
if (!isNull _ivBack) then {_ivBack ctrlSetBackgroundColor (if (_route == "vascular") then {_green} else {_gray});};
if (!isNull _imBack) then {_imBack ctrlSetBackgroundColor (if (_route == "im") then {_green} else {_gray});};
if (!isNull _ivBtn) then {
    _ivBtn ctrlSetText "IV / IO";
    _ivBtn ctrlEnable true;
    _ivBtn ctrlSetTextColor [1,1,1,1];
};
if (!isNull _imBtn) then {
    _imBtn ctrlSetText "IM";
    _imBtn ctrlEnable (_flush == "");
    _imBtn ctrlSetTextColor (if (_flush == "") then {[1,1,1,1]} else {[0.6,0.6,0.6,1]});
};
private _flushBtn = _display displayCtrl 84159;
private _flushBack = _display displayCtrl 84158;
private _showFlush = _body && {!_tagEditMode} && {(_display getVariable ["ACME_SK_Return",[]]) isEqualTo []};
_flushBtn ctrlShow _showFlush;
_flushBack ctrlShow _showFlush;
if (_showFlush) then {
    _flushBtn ctrlEnable (!_carouselBusy && {_layoutReady} && {!(uiNamespace getVariable ["ACME_SK_InjectionBusy",false])});
    if ((_flushBtn getVariable ["ACME_SK_FlushShown","?"]) != _flush) then {
        _flushBtn setVariable ["ACME_SK_FlushShown",_flush];
        _flushBtn ctrlSetText (if (_flush == "") then {"Flush 10 mL"} else {"Cancel Flush"});
        _flushBtn ctrlSetTooltip (if (_flush == "") then {
            "Select a 10 mL saline flush, then click the IV or IO used for the push."
        } else {
            "Click an IV or IO to flush that line. Click here to return to syringes."
        });
    };
    _flushBack ctrlSetBackgroundColor (if (_flush == "") then {_gray} else {["selected",0.95] call ACME_fnc_a11yColor});
};
[] call ACME_fnc_skEpinephrineDose;
private _imColor = +(missionNamespace getVariable ["ACME_SK_IMColor", [0.28, 0.60, 1, 0.42]]);
// Match ACM's circulation/body-map green for selectable vascular access. IM keeps its existing blue aura.
private _vascularColor = [0.20, 0.65, 0.20, 0.42];
// A replacement catheter at the same site cannot deliver the previous catheter's dose.
private _pending = _patient getVariable ["ACME_pendingFlush",[]];
private _ij = if (_display getVariable ["ACME_SK_BodyVisible",false]) then {[_patient] call ACME_fnc_pijLine} else {[]};
private _ijSide = _ij param [1,""];
private _pairedEJ = ["left","right"] find _ijSide;
private _paired = _pairedEJ >= 0 && {[_patient,"head",0,_pairedEJ] call ACM_circulation_fnc_hasIV};
private _ijInput = _display displayCtrl 84199;
if (_ij isEqualTo []) then {
    // No IJ row will be visited below. Retire the previous side immediately.
    _ijInput ctrlShow false;
    _ijInput ctrlEnable false;
    _ijInput setVariable ["ACME_SK_Hover",false];
};
_ijInput setVariable ["ACME_SK_IJUid",_ij param [0,""]];
{
    _x params ["", "_part", "_site", "_imageID", "_inputID", "_uv"];
    private _input = _display displayCtrl _inputID;
    private _image = _group controlsGroupCtrl _imageID;
    private _have = if (_site < 0) then {[_patient, _part, 0] call ACM_circulation_fnc_hasIO} else {[_patient, _part, 0, _site] call ACM_circulation_fnc_hasIV};
    private _show = _body && {!_tagEditMode} && {!_carouselBusy} && {_layoutReady} && {_deliveryReady} && {_route == "vascular"} && {_have} && {!isNull _image} && {ctrlShown _image};
    _input ctrlShow _show;
    _input ctrlEnable _show;
    if (!_show) then {_input setVariable ["ACME_SK_Hover", false];};
    private _needsFlush = false;
    if (_have && {!isNull _image}) then {
        if !(_pending isEqualTo []) then {
            private _identity = [_patient,_part,_site] call ACME_fnc_medicationLineIdentity;
            _needsFlush = !(_identity isEqualTo []) && {(_pending findIf {
                (_x param [0,""]) == _part && {(_x param [5,-2]) == _site} && {(_x param [6,[]]) isEqualTo _identity}
            }) >= 0};
        };
        private _tint = if (_needsFlush) then {["warning",0.90] call ACME_fnc_a11yColor} else {+_vascularColor};
        if (_show && {_input getVariable ["ACME_SK_Hover", false]}) then {_tint set [3,1];};
        _image ctrlSetTextColor _tint;
    };
    _uv params ["_u", "_v", "_w", "_h"];
    // Two physical pixels of tolerance around the nontransparent artwork.
    private _left = _bx + _u * _bw - 2 * pixelW;
    private _top = _by + _v * _bh - 2 * pixelH;
    private _right = _left + _w * _bw + 4 * pixelW;
    private _bottom = _top + _h * _bh + 4 * pixelH;
    if (_part == "head") then {
        // Keep the padding from stealing the opposite side on small body maps.
        private _midline = _bx + 0.5 * _bw;
        if (_u >= 0.5) then {_left = _left max _midline;} else {_right = _right min _midline;};
        // Paired neck markers are 28 reference pixels apart. Divide the
        // overlapping texture bounds halfway between their centers.
        if (_paired && {_site in [_pairedEJ,2]}) then {
            private _center = _by + (_v + _h/2) * _bh;
            if (_site == 2) then {_bottom = _center + 14/1024 * _bh;} else {_top = _center - 14/1024 * _bh;};
        };
    };
    _input ctrlSetPosition [_left,_top,_right - _left,_bottom - _top];
    _input ctrlCommit 0;
    // B405 L5: a tooltip is only re-sent when its text changes (this pass runs about 10 times per second).
    private _tip = [_part, _site max 0, _site < 0, _ijSide] call ACME_fnc_skSiteName;
    if (_needsFlush) then {_tip = _tip + " - Medication awaiting flush";};
    if (_flush != "") then {_tip = "Flush 10 mL - " + _tip;};
    if ((_input getVariable ["ACME_SK_Tip", -1]) isNotEqualTo _tip) then {_input setVariable ["ACME_SK_Tip", _tip]; _input ctrlSetTooltip _tip;};
} forEach ([_ijSide] call ACME_fnc_neckSiteGeometry);
// Keep the neck buttons in the same free corners when the carousel expands.
private _target = uiNamespace getVariable ["ACME_SK_PendingInjection",[]];
private _showNeck = _body && {!_tagEditMode} && {_route == "vascular"} && {_display getVariable ["ACME_SK_BodyVisible",false]};
private _enableNeck = !_carouselBusy && {_layoutReady} && {_deliveryReady} && {!(uiNamespace getVariable ["ACME_SK_InjectionBusy",false])};
private _selectedNeck = if ((_target param [0,""]) == "head" && {(_target param [2,""]) == "vascular"}) then {_target param [1,-1]} else {-1};
[_display,_patient,_display getVariable ["ACME_SK_BodyRectCompact",_rect],true,_showNeck,_selectedNeck,_enableNeck] call ACME_fnc_pijMenu;
{
    _x params ["_part", "_imageID", "_inputID", "_uv"];
    private _image = _group controlsGroupCtrl _imageID;
    private _input = _display displayCtrl _inputID;
    // IM is an anatomical route, not an existing-access route. Selecting IM should always reveal its valid
    // muscle targets. The actual administration path still verifies that a prepared syringe exists before staging.
    private _show = _body && {!_tagEditMode} && {!_carouselBusy} && {_layoutReady} && {_route == "im"};
    if (!isNull _input) then {
        _input ctrlShow _show;
        _input ctrlEnable _show;
        if (!_show) then {_input setVariable ["ACME_SK_Hover", false];};
    };
    private _tint = +_imColor;
    _tint set [3, if (!isNull _input && {_input getVariable ["ACME_SK_Hover", false]}) then {1} else {0.42}];
    if (_show && {!isNull _image}) then {
        // updateBodyImage repaints the native limb colors every refresh. Reassert the IM blue after that repaint.
        _image ctrlShow true;
        _image ctrlSetTextColor _tint;
    };
    _uv params ["_u", "_v", "_w", "_h"];
    if (!isNull _input) then {
        _input ctrlSetPosition [_bx + _u * _bw, _by + _v * _bh, _w * _bw, _h * _bh];
        _input ctrlCommit 0;
        private _tip = format ["%1 (IM)", [_part, "short"] call ACME_fnc_bodyPartName];
        if ((_input getVariable ["ACME_SK_Tip", -1]) isNotEqualTo _tip) then {_input setVariable ["ACME_SK_Tip", _tip]; _input ctrlSetTooltip _tip;};
    };
} forEach (call ACME_fnc_skIMGeometry);
