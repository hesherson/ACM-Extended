/* Snapshot the synchronized difficulty for this IV display. Changing the
   setting during a puncture must never change its insertion controls. */
disableSerialization;
params ["_d"];
private _hardcore = missionNamespace getVariable ["ACME_hc_pocusIV",false];
_d setVariable ["ACME_IV_USVariant",[1,2] select _hardcore];
private _neck = uiNamespace getVariable ["ACME_IV_EJMode",false];
_d setVariable ["ACME_IV_USCenter",!_hardcore];
private _unit = safeZoneH;
private _aspect = pixelW / (pixelH max 1e-9);
// The phone stays clear of the lower-left view controls at every UI scale.
private _w = (0.35 * _unit * _aspect) min (safeZoneW * 0.22);
private _h = 1.92 * _w / _aspect;
private _x0 = safeZoneX + 0.025 * safeZoneW;
private _y0 = safeZoneY + 0.46 * _unit - 0.5 * _h;
private _make = {
    params ["_class","_pos"];
    private _ctrl = _d ctrlCreate [_class,-1];
    _ctrl ctrlSetPosition _pos;
    _ctrl ctrlCommit 0;
    _ctrl ctrlEnable false;
    _ctrl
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
// Reuse the exact bounds, background, label and hover behavior of the IV tray.
(_d getVariable "ACME_IV_USTray") params ["_left","_top","_sw","_sh","_labelH","_surface"];
private _slotRect = [_left,_top,_sw,_sh];
private _back = ["RscText",_slotRect] call _make;
_back ctrlSetBackgroundColor _surface;
private _icon = ["RscPictureKeepAspect",[_left+0.08*_sw,_top+0.08*_sh,0.84*_sw,0.84*_sh]] call _make;
_icon ctrlSetText "\acm_extended\ui\iv\iv_us_probe_ca.paa";
private _label = ["ACME_IV_ToolLabel",[_left,_top+_sh,_sw,_labelH]] call _make;
_label ctrlSetText "POCUS";
private _slot = [_slotRect,"Pick up the ultrasound probe. Click to place it, right-click the grip to remove it."] call _button;
_d setVariable ["ACME_IV_USTile",[_back,_icon,_label,_slot]];
_d setVariable ["ACME_IV_USSlot",_slot];

private _screen = ["ACME_IV_ToolLabel",[_x0,_y0,_w,_h]] call _make;
_screen ctrlSetText "Starting ultrasound...";
// Match the touch area drawn in iv_ultrasound.html. The disabled browser
// displays its state while native controls handle the mouse.
private _toggle = [[_x0+0.08*_w,_y0+0.825*_h,0.84*_w,0.09*_h],"Toggle centerline"] call _button;
private _probe = ["RscPictureKeepAspect",[0,0,0.1,0.1]] call _make;
_probe ctrlSetText (["\acm_extended\ui\iv\iv_us_probe_ca.paa","\acm_extended\ui\iv\iv_us_probe_ej_ca.paa"] select _neck);
[_probe] call ACME_fnc_ivMinigameHookCtrl;
_d setVariable ["ACME_IV_USScreen",_screen];
_d setVariable ["ACME_IV_USToggle",_toggle];
_d setVariable ["ACME_IV_USProbe",_probe];
_d setVariable ["ACME_IV_USPanel",[_screen,_toggle,_probe]];
_d setVariable ["ACME_IV_USReady",false];
[_d] call ACME_fnc_ivUSReset;
