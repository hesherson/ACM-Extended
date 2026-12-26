if (!hasInterface) exitWith {};
if (isNil "ace_interact_menu_fnc_createAction") exitWith {};
ACME_tempus_cObj = objNull;
ACME_tempus_rObj = objNull;
ACME_tempus_pool = [];
ACME_tempus_scanAt = 0;
private _icon = "\acme_tempus\data\tempus_icon_ca.paa";
private _free = { isNull (uiNamespace getVariable ["ACME_Tempus_dlg", displayNull]) };
private _on = { (_target getVariable ["acme_tempus_pw", [false]]) select 0 };
private _use = ["ACME_tempus_use", "Use Screen", "\acm_extended\ui\actions\screen_ca.paa", {[_target] call ACME_fnc_tempusUse}, {[_target] call ACME_fnc_tempusCanUse}] call ace_interact_menu_fnc_createAction;
private _pwOn = ["ACME_tempus_on", "Turn On", "\acm_extended\ui\actions\power_ca.paa", {[_target, true] call ACME_fnc_tempusPower}, {!((_target getVariable ["acme_tempus_pw", [false]]) select 0)}] call ace_interact_menu_fnc_createAction;
private _pwOff = ["ACME_tempus_off", "Turn Off", "\acm_extended\ui\actions\power_off_ca.paa", {[_target, false] call ACME_fnc_tempusPower}, _on] call ace_interact_menu_fnc_createAction;
private _pick = ["ACME_tempus_pick", "Take Tempus Pro", "\acm_extended\ui\actions\pickup_ca.paa", {[_target] call ACME_fnc_tempusPick}, _free] call ace_interact_menu_fnc_createAction;
private _place = ["ACME_tempus_place", "Place", "\acm_extended\ui\actions\set_down_ca.paa", {call ACME_fnc_tempusPlace}, {isNull objectParent _player && {isNull (uiNamespace getVariable ["ACME_Tempus_dlg", displayNull])}}] call ace_interact_menu_fnc_createAction;
private _root = ["ACME_tempus_root", "Tempus Pro", "\acm_extended\ui\actions\screen_ca.paa", {}, {alive player}, {}, [], [0, 0, 0.12], 2.5] call ace_interact_menu_fnc_createAction;
private _self = ["ACME_tempus_self", "Tempus Pro", "\acm_extended\ui\actions\screen_ca.paa", {}, {([_player, "ACME_TempusPro_Item", false] call ACME_fnc_itemCount) > 0 && {[_player, _target, ["isNotInside", "notOnMap", "isNotSitting"]] call ace_common_fnc_canInteractWith}}] call ace_interact_menu_fnc_createAction;
["ACME_TempusPro", 0, [], _root, true] call ace_interact_menu_fnc_addActionToClass;
{
	["ACME_TempusPro", 0, ["ACME_tempus_root"], _x, true] call ace_interact_menu_fnc_addActionToClass;
} forEach [_use, _pwOn, _pwOff, _pick];
// v1.4.1.2: under the ACME self category. The canInteractWith check above keeps ACE_Equipment's old exceptions.
["CAManBase", 1, ["ACE_SelfActions", "ACM_Equipment", "ACME_Cat_Monitors"], _self, true] call ace_interact_menu_fnc_addActionToClass;
{
	["CAManBase", 1, ["ACE_SelfActions", "ACM_Equipment", "ACME_Cat_Monitors", "ACME_tempus_self"], _x, true] call ace_interact_menu_fnc_addActionToClass;
} forEach [_pwOn, _pwOff, _place];
["loadout", {
	params ["_unit"];
	if (([_unit, "ACME_TempusPro_Item", false] call ACME_fnc_itemCount) > 0) exitWith {};
	if (((_unit getVariable ["acme_tempus_pw", [false]]) select 0) || {!isNull (_unit getVariable ["acme_tempus_pat", objNull])}) then {
		_unit setVariable ["acme_tempus_pw", [false, 0, false], true];
		_unit setVariable ["acme_tempus_pat", objNull, true];
		_unit setVariable ["acme_tempus_v", [], true];
	};
	// The monitor is gone, and what was stored on it with it. The next one starts empty. (Not while one is being set down: a
	// spot that does not work gives it back, and fn_equipmentAck.sqf moves the state when it does. And not while his kit is
	// kept aside on a litter or in the HPMK-I: he gets it back with the monitor in it.)
	if ((_unit getVariable ["ACME_equipmentWorldPending", ""]) isNotEqualTo ""
		|| {(_unit getVariable ["acme_sked_gear", []]) isNotEqualTo []}) exitWith {};
	{
		if (!isNil {_unit getVariable _x}) then {_unit setVariable [_x, nil, true];};
	} forEach ["acme_tempus_st", "acme_tempus_hist", "acme_tempus_trend", "acme_tempus_hb", "acme_tempus_lsShocks",
		"acme_tempus_bp", "acme_tempus_nibp", "acme_tempus_nibpStop", "ACME_eq_nibpRequest", "acme_tempus_sensors"];
}] call CBA_fnc_addPlayerEventHandler;
if (!isNil "ACME_tempus_pfh") then { [ACME_tempus_pfh] call CBA_fnc_removePerFrameHandler };
ACME_tempus_pfh = [{ call ACME_fnc_tempusMirror }, 0] call CBA_fnc_addPerFrameHandler;
