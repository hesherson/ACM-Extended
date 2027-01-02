/* Optional left-hand instrument. No controls are created for ineligible providers.
   Packaging changes the local constant only in the isolated build mirror. */
disableSerialization;
params ["_d"];
private _ACME_IV_US_VARIANT = 2;
_d setVariable ["ACME_IV_USVariant",_ACME_IV_US_VARIANT];
private _unit = safeZoneH;
private _aspect = pixelW / (pixelH max 1e-9);
private _w = (0.315 * _unit * _aspect) min (safeZoneW * 0.22);
private _h = _w / _aspect;
private _x0 = safeZoneX + 0.025 * safeZoneW;
private _y0 = safeZoneY + 0.157 * _unit;
private _camY = _y0 + 0.248 * _h;
private _footY = _camY + 1.30 * _h;
private _ink = [0.94,0.96,0.97,1];
private _accent = [0.47,0.82,0.94,1];
private _make = {
    params ["_class","_pos"];
    private _ctrl = _d ctrlCreate [_class,-1];
    _ctrl ctrlSetPosition _pos;
    _ctrl ctrlCommit 0;
    _ctrl ctrlEnable false;
    _ctrl
};
private _box = {
    params ["_pos","_color",["_caption",""],["_font",0.060],["_fg",[0.94,0.96,0.97,1]]];
    private _c = ["ACME_IV_ToolLabel",_pos] call _make;
    _c ctrlSetBackgroundColor _color;
    _c ctrlSetTextColor _fg;
    _c ctrlSetFont "RobotoCondensed";
    _c ctrlSetFontHeight (_font * _h);
    _c ctrlSetText _caption;
    _c
};
private _button = {
    params ["_pos","_tip"];
    private _b = ["ACME_IV_ToolButton",_pos] call _make;
    _b ctrlEnable true;
    _b ctrlSetTooltip _tip;
    _b ctrlAddEventHandler ["MouseButtonDown",{_this call ACME_fnc_ivMinigameClick}];
    _b ctrlAddEventHandler ["MouseButtonUp",{_this call ACME_fnc_ivMinigameRelease}];
    _b
};
private _slotRect = [_x0,_y0,_w,0.218 * _h];
private _back = [_slotRect,[0.067,0.075,0.09,0.97]] call _box;
private _edge = [[_x0,_y0,0.009 * _w,0.218 * _h],_accent] call _box;
private _icon = ["RscPictureKeepAspect",[_x0+0.018*_w,_y0+0.01*_h,0.198*_w,0.198*_h]] call _make;
_icon ctrlSetText (getText (configFile >> "CfgWeapons" >> "ACME_HandheldUltrasound" >> "picture"));
private _name = [[_x0+0.212*_w,_y0+0.024*_h,0.77*_w,0.083*_h],[0,0,0,0],"ULTRASOUND   /   IV " + (["A","B4.8"] select (_ACME_IV_US_VARIANT == 2)),0.065,_ink] call _box;
private _state = [[_x0+0.212*_w,_y0+0.104*_h,0.77*_w,0.08*_h],[0,0,0,0],"Pick up probe",0.055,_accent] call _box;
private _slot = [_slotRect,"Pick up the ultrasound probe with an empty hand"] call _button;
_d setVariable ["ACME_IV_USTile",[_back,_edge,_icon,_name,_state,_slot]];
_d setVariable ["ACME_IV_USSlot",_slot];
_d setVariable ["ACME_IV_USStatus",_state];

private _screenRect = [_x0,_camY,_w,1.30*_h];
private _screen = [_screenRect,[0.047,0.051,0.058,1],"Starting ultrasound...",0.054,_ink] call _box;
private _lineRect = [_x0,_footY+0.012*_h,_w,0.115*_h];
private _line = [_lineRect,[0.09,0.115,0.14,0.98],"CENTERLINE    OFF",0.053,_accent] call _box;
private _toggle = [_lineRect,"Toggle the vertical reference line"] call _button;
private _hint = [[_x0,_footY+0.139*_h,_w,0.105*_h],[0.067,0.075,0.09,0.96],"Click skin to lock",0.052] call _box;
private _probe = ["RscPictureKeepAspect",[0,0,0.1,0.1]] call _make;
private _neck = uiNamespace getVariable ["ACME_IV_EJMode", false];
_probe ctrlSetText (["\acm_extended\ui\iv\iv_us_probe_ca.paa","\acm_extended\ui\iv\iv_us_probe_ej_ca.paa"] select _neck);
[_probe] call ACME_fnc_ivMinigameHookCtrl;
_d setVariable ["ACME_IV_USScreen",_screen];
_d setVariable ["ACME_IV_USLine",_line];
_d setVariable ["ACME_IV_USToggle",_toggle];
_d setVariable ["ACME_IV_USHint",_hint];
_d setVariable ["ACME_IV_USProbe",_probe];
_d setVariable ["ACME_IV_USPanel",[_screen,_line,_toggle,_hint,_probe]];
_d setVariable ["ACME_IV_USCenter",false];
_d setVariable ["ACME_IV_USReady",false];
[_d] call ACME_fnc_ivUSReset;
