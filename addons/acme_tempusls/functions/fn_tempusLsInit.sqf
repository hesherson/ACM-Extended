if (!hasInterface) exitWith {};
if (isNil "ace_interact_menu_fnc_createAction") exitWith {};
ACME_tempusls_cObj = objNull;
ACME_tempusls_rObj = objNull;
ACME_tempusls_pool = [];
ACME_tempusls_scanAt = 0;
ACME_tempusls_near = [];
ACME_tempusls_worn = [];
ACME_tempusls_ticks = createHashMap;
private _icon = "\acme_tempusls\data\tempusls_icon_ca.paa";
private _free = { isNull (uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull]) };
private _on = { (_target getVariable ["acme_tempusls_pw", [false]]) select 0 };
private _use = ["ACME_tempusls_use", "Use Screen", "\acm_extended\ui\actions\screen_ca.paa", {[_target] call ACME_fnc_tempusLsUse}, {[_target] call ACME_fnc_tempusLsCanUse}] call ace_interact_menu_fnc_createAction;
private _pwOn = ["ACME_tempusls_on", "Turn On", "\acm_extended\ui\actions\power_ca.paa", {[_target, true] call ACME_fnc_tempusLsPower}, {!((_target getVariable ["acme_tempusls_pw", [false]]) select 0)}] call ace_interact_menu_fnc_createAction;
private _pwOff = ["ACME_tempusls_off", "Turn Off", "\acm_extended\ui\actions\power_off_ca.paa", {[_target, false] call ACME_fnc_tempusLsPower}, _on] call ace_interact_menu_fnc_createAction;
private _pick = ["ACME_tempusls_pick", "Take Tempus LS", "\acm_extended\ui\actions\pickup_ca.paa", {[_target] call ACME_fnc_tempusLsPick}, _free] call ace_interact_menu_fnc_createAction;
private _place = ["ACME_tempusls_place", "Place", "\acm_extended\ui\actions\set_down_ca.paa", {call ACME_fnc_tempusLsPlace}, {isNull objectParent _player && {isNull (uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull])}}] call ace_interact_menu_fnc_createAction;
private _root = ["ACME_tempusls_root", "Tempus LS", "\acm_extended\ui\actions\screen_ca.paa", {}, {alive player}, {}, [], [0, 0, 0.1], 2.5] call ace_interact_menu_fnc_createAction;
private _self = ["ACME_tempusls_self", "Tempus LS", "\acm_extended\ui\actions\screen_ca.paa", {}, {([_player, "ACME_TempusLS_Item", false] call ACME_fnc_itemCount) > 0 && {[_player, _target, ["isNotInside", "notOnMap", "isNotSitting"]] call ace_common_fnc_canInteractWith}}] call ace_interact_menu_fnc_createAction;
["ACME_TempusLS", 0, [], _root, true] call ace_interact_menu_fnc_addActionToClass;
{
	["ACME_TempusLS", 0, ["ACME_tempusls_root"], _x, true] call ace_interact_menu_fnc_addActionToClass;
} forEach [_use, _pwOn, _pwOff, _pick];
// v1.4.1.2: under the ACME self category. The canInteractWith check above keeps ACE_Equipment's old exceptions.
["CAManBase", 1, ["ACE_SelfActions", "ACM_Equipment", "ACME_Cat_Monitors"], _self, true] call ace_interact_menu_fnc_addActionToClass;
{
	["CAManBase", 1, ["ACE_SelfActions", "ACM_Equipment", "ACME_Cat_Monitors", "ACME_tempusls_self"], _x, true] call ace_interact_menu_fnc_addActionToClass;
} forEach [_pwOn, _pwOff, _place];
["loadout", {
	params ["_unit"];
	if (([_unit, "ACME_TempusLS_Item", false] call ACME_fnc_itemCount) > 0) exitWith {};
	private _pat = _unit getVariable ["acme_tempusls_pat", objNull];
	if (((_unit getVariable ["acme_tempusls_pw", [false]]) select 0) || {!isNull _pat}) then {
		if (!isNull _pat) then { [_unit, _pat, false] remoteExecCall ["ACME_fnc_tempusLsPace", _pat] };
		_unit setVariable ["acme_tempusls_pw", [false, 0], true];
		_unit setVariable ["acme_tempusls_pat", objNull, true];
		_unit setVariable ["acme_tempusls_v", [], true];
		[_unit] call ACME_fnc_tempusLsChargeClear;
		_unit setVariable ["acme_tempusls_metro", [false, ""], true];
		_unit setVariable ["acme_tempusls_pace", [false, 70, 0, false], true];
	};
}] call CBA_fnc_addPlayerEventHandler;
if (!isNil "ACME_tempusls_pfh") then { [ACME_tempusls_pfh] call CBA_fnc_removePerFrameHandler };
ACME_tempusls_pfh = [{ call ACME_fnc_tempusLsMirror }, 0] call CBA_fnc_addPerFrameHandler;
