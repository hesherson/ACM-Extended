/*
 * Left shoulder carry for the packed SKED. The existing inventory item is
 * retained for storage. Only the unit owner moves the bag into or out of gear.
 */
params ["_mode","_unit",["_target",objNull]];
if (isRemoteExecuted && {remoteExecutedOwner != 2 || {_mode != "Give"}}) exitWith {false};
if (isNull _unit || {!local _unit}) exitWith {false};
#define BAG "ACME_SKEDCarryBag"
#define ITEM "ACME_SKED_Item"
private _free = alive _unit && {isNull objectParent _unit} && {!(_unit getVariable ["ACE_isUnconscious",false])};
private _worn = secondaryWeapon _unit == BAG;
private _equip = {
    if (secondaryWeapon _unit != "") exitWith {false};
    private _current = currentWeapon _unit;
    _unit addWeapon BAG;
    if (_current != "") then {_unit selectWeapon _current};
    secondaryWeapon _unit == BAG
};
switch (_mode) do {
    case "canSling": {_free && {secondaryWeapon _unit == ""} && {([_unit,ITEM,false] call ACME_fnc_itemCount) > 0}};
    case "canStore": {_free && {_worn} && {_unit canAdd ITEM}};
    case "canGround": {_free && {secondaryWeapon _unit == ""} && {typeOf _target == "ACME_SKED_Pack"}
        && {_unit distance _target <= 3.5} && {[_unit,_target] call acme_sked_fnc_canHandleEmpty}};
    case "canSetDown": {_free && {_worn}};
    case "Give": {
        if (_free && {call _equip}) exitWith {};
        // The shoulder was occupied in transit. Return the packed object.
        ["ACME_SKED_Pack",_unit getRelPos [0.85,0],getDir _unit] call acme_sked_fnc_place;
    };
    case "Ground";
    case "Sling";
    case "Store";
    case "SetDown": {
        if !(["can"+_mode,_unit,_target] call acme_sked_fnc_skedBag) exitWith {};
        private _text = switch (_mode) do {
            case "Store": {"Stowing SKED..."};
            case "SetDown": {"Setting down SKED..."};
            default {"Slinging SKED..."};
        };
        [2.5,[_mode,_unit,_target],{
            (_this select 0) params ["_op","_unit","_target"];
            if !(["can"+_op,_unit,_target] call acme_sked_fnc_skedBag) exitWith {};
            if (_op == "Ground") exitWith {[_unit,"slingSked",_target] call acme_sked_fnc_request};
            if (_op == "SetDown") exitWith {
                private _pos = _unit getRelPos [1,0];
                private _feet = getPosASL _unit;
                ([_pos,(_feet select 2)+0.4,_unit,objNull] call acme_sked_fnc_dragSupport) params ["_z","_up"];
                _pos set [2,_z];
                if (abs (_z-(_feet select 2)) > 1 || {lineIntersects [_feet vectorAdd [0,0,.4],_pos vectorAdd [0,0,.4],_unit]}) exitWith {
                    ["Find a clear spot to set down the SKED."] call ace_common_fnc_displayTextStructured;
                };
                private _bag = ["ACME_SKED_Pack",ASLToATL _pos,getDir _unit,_up] call acme_sked_fnc_place;
                if (isNull _bag) exitWith {};
                _unit removeWeapon BAG;
                if (secondaryWeapon _unit == BAG) then {deleteVehicle _bag};
            };
            if (_op == "Sling") exitWith {
                // (a loose one first, else straight out of an EFAK kit)
                if ([_unit,ITEM] call ACME_fnc_itemTake) then {["Give",_unit] call acme_sked_fnc_skedBag};
            };
            _unit removeWeapon BAG;
            if (secondaryWeapon _unit == BAG) exitWith {};
            private _before = {_x == ITEM} count items _unit;
            _unit addItem ITEM;
            if (({_x == ITEM} count items _unit) != _before+1) then {["Give",_unit] call acme_sked_fnc_skedBag};
        },{},_text,{
            (_this select 0) params ["_op","_unit","_target"];
            ["can"+_op,_unit,_target] call acme_sked_fnc_skedBag
        }] call ace_common_fnc_progressBar;
    };
    default {false};
};

