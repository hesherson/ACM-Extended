// The point selector and the nearby vehicle list share one Transfer menu.
params ["_target","_player"];
private _icon = "\acm_extended\ui\actions\vehicle_load_ca.paa";
private _aim = ["aim","Aim at destination","\acm_extended\ui\actions\transfer_ca.paa",{
    params ["_target","_player"];
    [_player,_target] call acme_sked_fnc_transferSelect;
},{true}] call ace_interact_menu_fnc_createAction;
private _out = [[_aim,[],_target]];
if ([_target] call acme_sked_fnc_carrierParked) exitWith {
    private _help = ["parked","Vehicle loading (release clamps first)",_icon,{
        ["Release clamps and lift Talon. Set it down beside the vehicle.",4] call ace_common_fnc_displayTextStructured;
    },{true}] call ace_interact_menu_fnc_createAction;
    _out pushBack [_help,[],_target];
    _out
};
private _patient = _target getVariable ["acme_sked_patient",objNull];
{
    _x params ["_vehicle","_kinds"];
    private _name = format ["%1 (%2 m)",getText (configOf _vehicle >> "displayName"),(_player distance _vehicle) toFixed 1];
    private _both = count _kinds > 1;
    private _id = format ["vehicle_%1",_forEachIndex];
    private _options = _kinds apply {
        private _text = [_target,_x] call acme_sked_fnc_transferLabel;
        if (!_both) then {_text = _name + " - " + _text};
        private _action = [_id + _x,_text,_icon,{
            params ["_target","_player","_args"];
            _args params ["_vehicle","_kind","_patient"];
            [_player,_target,_vehicle,_kind,_patient] call acme_sked_fnc_loadVehicle;
        },{true},{},[_vehicle,_x,_patient]] call ace_interact_menu_fnc_createAction;
        [_action,[],_target]
    };
    if (_both) then {
        private _group = [_id,_name,_icon,{},{true}] call ace_interact_menu_fnc_createAction;
        _out pushBack [_group,_options,_target];
    } else {_out append _options};
} forEach ([_target,_player] call acme_sked_fnc_vehicleChoices);
_out
