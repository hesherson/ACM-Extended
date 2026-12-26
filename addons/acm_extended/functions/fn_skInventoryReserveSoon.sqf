/* Reserve a syringe whose push has already played, then go on with it.
 * The last change of the syringe (a new label, a part already pushed, a move in Gear) may still be on its way to the server and
 * back. For that moment it cannot be reserved, and the push gave nothing. It now waits for it, 3 s at most, and only then is the
 * medic told (B451). One wait for each syringe: a second press while the first one waits does nothing.
 * _this is [_owner, _row, _code, _args]; _code gets [_args, _request] once, and never when it could not be reserved.
 * Returns true only when it was reserved at once. */
params ["_owner","_row","_code",["_args",[]],["_until",-1]];
private _sid = _row param [11,"",[""]];
private _waiting = missionNamespace getVariable ["ACME_syringeReserveWaiting",[]];
if (_until < 0) then {
    if (_sid in _waiting) then {_until = -2;} else {_until = diag_tickTime + 3;};
};
if (_until < -1) exitWith {false};
private _last = diag_tickTime >= _until || {isNull _owner} || {!local _owner} || {!alive _owner};
private _request = [_owner,_row,!_last] call ACME_fnc_skInventoryReserve;
if (_request == "" && {!_last}) exitWith {
    _waiting pushBackUnique _sid;
    missionNamespace setVariable ["ACME_syringeReserveWaiting",_waiting];
    [{_this call ACME_fnc_skInventoryReserveSoon;},[_owner,_row,_code,_args,_until],0.1] call CBA_fnc_waitAndExecute;
    false
};
missionNamespace setVariable ["ACME_syringeReserveWaiting",_waiting - [_sid]];
if (_request == "") exitWith {false};
[_args,_request] call _code;
true
