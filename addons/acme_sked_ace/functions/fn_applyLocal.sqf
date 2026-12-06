/* Dispatch only from the authoritative server, on the unit's current owner. */
params [["_unit", objNull, [objNull]], ["_action", "", [""]], ["_args", [], [[]]]];
if (if (isRemoteExecuted) then {remoteExecutedOwner != 2} else {!isServer}) exitWith {};
if (isNull _unit || {!local _unit} || {(_args param [0, objNull]) isNotEqualTo _unit}) exitWith {};
switch (_action) do {
    case "frontControls": {
        if (!hasInterface || {_unit != player}) exitWith {};
        _args params ["_actor","_load"];
        private _previous = _actor getVariable ["acme_frontAction",-1];
        if (_previous >= 0) then {
            _actor removeAction _previous;
            [_actor,"acme_frontCarry",true] call acme_sked_fnc_dragPace;
        };
        private _id = _actor addAction ["Set down here", {
            params ["_actor","","","_load"];
            [_actor,"frontPlace",_load] call acme_sked_fnc_request;
        },_load,5,true,true,"","!isNull (_this getVariable ['acme_frontObject',objNull])"];
        _actor setVariable ["acme_frontAction",_id];
        [{
            params ["_actor","_load","_id","_grace"];
            if (!isNull _load && {(_actor getVariable ["acme_frontAction",-1]) == _id}
                && {(_actor getVariable ["acme_frontObject",objNull]) == _load}
                && {getText (configOf _load >> "acmeLitterOpen") != ""}) then {
                [_actor,"acme_frontCarry"] call acme_sked_fnc_dragPace;
            };
            isNull _actor || {!alive _actor} || {isNull _load} || {time > _grace && {(_actor getVariable ["acme_frontObject",objNull]) != _load}}
            || {(_actor getVariable ["acme_frontAction",-1]) != _id}
        },{
            params ["_actor","","_id"];
            if (!isNull _actor && {(_actor getVariable ["acme_frontAction",-1]) == _id}) then {
                [_actor,"acme_frontCarry",true] call acme_sked_fnc_dragPace;
                [_actor,"blockSprint","acme_frontCarry",false] call ace_common_fnc_statusEffect_set;
                _actor removeAction _id;
                _actor setVariable ["acme_frontAction",nil];
            };
        },[_actor,_load,_id,time+1]] call CBA_fnc_waitUntilAndExecute;
    };
    case "frontSeat": {
        _args params ["_object","_at","_dir","_up"];
        if (isNull attachedTo _object) then {_object setVectorDirAndUp [_dir,_up]; _object setPosWorld _at; _object setVelocity [0,0,0]};
    };
    case "carrierHeading": {
        _args params ["_litter","_cart","_dir"];
        if (attachedTo _litter isEqualTo _cart) then {_litter setVectorDirAndUp [_dir,[0,0,1]]};
    };
    case "cotSeatGear": {
        if (!isNull objectParent _unit && {!((_unit getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"])}) then {[_unit] call acme_sked_fnc_gearShow;};
    };
    case "attachLocal": {_args call acme_sked_fnc_attachLocal;};
    case "placeLocal": {_args call acme_sked_fnc_placeLocal;};
    case "dragLocal": {_args call acme_sked_fnc_dragLocal;};
    case "carryRearLocal": {_args call acme_sked_fnc_carryRearLocal;};
    case "carryRearStop": {_args call acme_sked_fnc_carryRearStop;};
    case "placeAbort": {_args call acme_sked_fnc_placeAbort;};
    case "reattach": {_args call acme_sked_fnc_reattach;};
    case "releaseLocal": {_args call acme_sked_fnc_releaseLocal;};
    case "hpmkSwap": {_args call acme_sked_fnc_hpmkSwap;};
    case "bearerLocal": {_args call acme_sked_fnc_bearerLocal;};
    case "bearerRelease": {_args call acme_sked_fnc_bearerRelease;};
    case "loadLocal": {_args call acme_sked_fnc_loadLocal;};
};
