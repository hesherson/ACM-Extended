/* Nearby pole rows are read-only. The list key binds one hook occupancy,
 * including a new generation when the same token returns to the same hook. */
params ["_actor","_target",["_display",displayNull]];
// The paint path caches only the object search. Every row reads live hook
// custody. Action callers omit the display and always search again.
private _cache = if (isNull _display) then {[]} else {_display getVariable ["ACME_poleDiscovery",[]]};
private _stands = if (_cache isNotEqualTo [] && {(_cache select 0) isEqualTo _actor}
    && {diag_tickTime < (_cache select 1)}) then {_cache select 2} else {
    private _near = nearestObjects [_actor,["Land_IntravenStand_01_base_F","ACME_IVCarabiner"],9];
    if (!isNull _display) then {_display setVariable ["ACME_poleDiscovery",[_actor,diag_tickTime + 0.5,_near]];};
    _near
};
private _out = [];
private _seen = (_actor getVariable ["ACME_preparedIVSets",[]]) apply {_x select 0};
{
    private _stand = _x;
    if (isNull _stand || {!([_actor,_stand] call ACME_fnc_ivStandInReach)}) then {continue};
    private _slots = _stand getVariable ["ACME_ivStand_slots",[objNull,objNull]];
    private _staged = _stand getVariable ["ACME_ivStand_staged",[[],[]]];
    private _sourceTag = ["[P] ","[Cord] "] select (!isNil {_stand getVariable "ACME_ivRigRoot"});
    private _bound = _stand getVariable ["ACME_ivStand_bound",[[],[]]];
    {
        private _slot = _x;
        private _entry = _staged select _slot;
        if (_entry isNotEqualTo []) then {
            _entry params ["_sid","","_token","_label"];
            private _record = missionNamespace getVariable [format ["ACME_inventoryToken_%1",_token],[]];
            private _set = (_record param [2,[]]) param [1,[]];
            if (_sid in _seen || {_set isEqualTo []} || {(_set param [5,""]) != "" && {(_set select 5) != netId _target && {(_set select 5) != ([_target] call ACME_fnc_bloodRecipientKey)}}}
                // B417: a bag staged on a 550 cord also when the casualty lies near any other part of that cord
                || {_stand distance _target > (missionNamespace getVariable ["ACME_hang_leash",3]) && {!([_stand,_target] call ACME_fnc_ivCordReach)}}) exitWith {};
            private _stamp = _entry param [6,_sid];
            _seen pushBack _sid;
            private _pictures = ([_set] call ACME_fnc_ivPreparedContents) apply {_x select 2};
            _out pushBack ["pole:staged:" + _stamp,_sourceTag + _label,_stand,_slot,_stamp,objNull,"",[],_pictures];
        } else {
            private _patient = _slots select _slot;
            if (isNull _patient) exitWith {};
            (_bound select _slot) params [["_stamp",""],["_part",""],["_line",[]]];
            if (_stamp == "") exitWith {};
            private _match = [_patient,_part,_line] call ACME_fnc_ivRunningBag;
            if (_match isEqualTo []) exitWith {};
            private _bag = _match select 1;
            private _uid = _line param [2,""];
            if (_uid == "") then {_uid = _stamp;};
            if (_uid in _seen) exitWith {};
            _seen pushBack _uid;
            private _class = [_bag select 0,_bag param [9,_bag param [6,500]],_bag param [5,-1]] call ACM_circulation_fnc_formatFluidBagName;
            private _pictures = ([[_uid,_class,_bag select 0]] call ACME_fnc_ivPreparedContents) apply {_x select 2};
            private _second = [_patient,_part,_line] call ACME_fnc_ivCompanionBag;
            if (_second isNotEqualTo []) then {
                private _fluidClass = if ((_second select 0) == "blood") then {"ACE_bloodIV"} else {"ACE_salineIV"};
                _pictures pushBack getText (configFile >> "CfgWeapons" >> _fluidClass >> "picture");
            };
            _out pushBack ["pole:active:" + _stamp,_sourceTag + format ["%1 Ã‚Â· %2 (%3)",_bag select 0,name _patient,_part],
                _stand,_slot,_stamp,_patient,_part,_line,_pictures];
        };
    } forEach [0,1];
} forEach _stands;
_out
