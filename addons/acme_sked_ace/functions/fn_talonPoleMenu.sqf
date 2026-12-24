params ["_litter"];
private _head = _litter getVariable ["acme_talon_pole",objNull];
private _icon = "\acm_extended\ui\actions\iv_hang_ca.paa";
if (isNull _head) exitWith {
    private _attach = ["poleAttach","Attach IV pole",_icon,{
        params ["_target","_player"];
        [_player,"poleAttach",_target] call acme_sked_fnc_request;
    },{true}] call ace_interact_menu_fnc_createAction;
    [[_attach,[],_litter]]
};
private _out = (missionNamespace getVariable ["ACME_litterStandActions",[]]) apply {[_x,[],_head]};
private _adjust = ["poleHeight","Adjust IV Pole Height",_icon,{
    params ["_target","_player","_head"];
    [_player,_target,_head] call acme_sked_fnc_adjustPole;
},{
    params ["_target","_player","_head"];
    !isNull _head && {isNull (_head getVariable ["acme_poleEditor",objNull])}
},{},_head] call ace_interact_menu_fnc_createAction;
_out pushBack [_adjust,[],_litter];
private _detach = ["poleDetach","Detach pole (lower bags, return staged sets)","\acm_extended\ui\actions\iv_lower_ca.paa",{
    params ["_target","_player","_head"];
    if (!isNull _head) then {[_player,"poleDetach",_target,_head] call acme_sked_fnc_request};
},{true},{},_head] call ace_interact_menu_fnc_createAction;
_out pushBack [_detach,[],_litter];
_out
