/*
 * Where a rescuer is local: he lets go of everything this mod has put into his hands, each with its own way to let go:
 * what he drags or pushes, the foot end of a Talon, what he carries in front of him, a litter's handle or side. His CPR
 * ends too (its controller reads the cancel flag, as when the casualty is moved). For one who was handcuffed or
 * surrendered (XEH_postInit.sqf, "ace_captiveStatusChanged"). Safe to call when he holds nothing.
 * Arguments: 0: rescuer.
 */
params [["_unit", objNull]];
if (isNull _unit || {!local _unit}) exitWith {};
if (!isNil {_unit getVariable "acme_drag_state"}) then {[_unit, true] call acme_sked_fnc_dragStop;};
if (!isNil {_unit getVariable "acme_carry_pfh"}) then {[_unit, true] call acme_sked_fnc_carryRearStop;};
private _front = _unit getVariable ["acme_frontObject", objNull];
if (!isNull _front) then {[_unit, "frontPlace", _front] call acme_sked_fnc_request;};
if (!isNull (_unit getVariable ["acme_sked_bearing", objNull])) then {[_unit, "letGo"] call acme_sked_fnc_request;};
if (((missionNamespace getVariable ["ACM_circulation_CPR_LocalSession", []]) param [0, objNull]) isEqualTo _unit) then {
    _unit setVariable ["ACM_circulation_CPR_Cancel", true];
};
