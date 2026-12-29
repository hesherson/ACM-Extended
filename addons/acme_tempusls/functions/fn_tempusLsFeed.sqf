/* Each local feed owns a generation. Retired callbacks cannot clear a newer feed. */
params ["_o", "_u"];
if (isNull _o || {isNull _u}
    || {(_o getVariable ["acme_tempusls_pat", objNull]) isNotEqualTo _u}) exitWith {};
if (!local _u) exitWith { [_o, _u] remoteExecCall ["ACME_fnc_tempusLsFeed", _u] };
_o setVariable ["ACME_eq_feedOwner", [_u, clientOwner], true];
private _current = _o getVariable ["acme_tempusls_feeding", []];
if (count _current == 2 && {(_current select 0) isEqualTo _u}) exitWith {};
private _generation = (_o getVariable ["acme_tempusls_feedGeneration", 0]) + 1;
_o setVariable ["acme_tempusls_feedGeneration", _generation];
_o setVariable ["acme_tempusls_feeding", [_u, _generation]];
// He changed hands while he was paced: it goes on here, or the device would say PACING and his heart go its own way.
// (a frame later: called from here it would still count as sent by another machine)
[{
    params ["_o", "_u"];
    if (isNull _o || {isNull _u} || {!local _u} || {(_o getVariable ["acme_tempusls_pat", objNull]) isNotEqualTo _u}) exitWith {};
    private _pace = _o getVariable ["acme_tempusls_pace", [false, 70, 0, false]];
    if (_pace select 0) then {([_o, _u] + (_pace select [0, 4]) + [true]) call ACME_fnc_tempusLsPace;};
}, [_o, _u]] call CBA_fnc_execNextFrame;
[{
    params ["_args", "_id"];
    _args params ["_o", "_u", "_generation"];
    private _ownsFeed = !isNull _o && {
        (_o getVariable ["acme_tempusls_feeding", []]) isEqualTo [_u, _generation]
    };
    private _stop = {
        if (_ownsFeed) then { _o setVariable ["acme_tempusls_feeding", []] };
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    if (!_ownsFeed || {isNull _u}
        || {(_o getVariable ["acme_tempusls_pat", objNull]) isNotEqualTo _u}) exitWith { call _stop };
    if (!local _u) exitWith {
        call _stop;
        [_o, _u] remoteExecCall ["ACME_fnc_tempusLsFeed", _u];
    };
    // (v1.4.1.2 smoke G6: and not while he rides in a vehicle on his litter: the litter is put away while he rides,
    // so a monitor on it was left more than 6 m off, every lead came off and it stayed unlinked after the unload. Kept
    // linked, it is put on his new litter when he is unloaded, fn_equipmentTick.sqf. In the vehicle with a litter too:
    // he is in it a moment before his litter is put away, and one tick then was enough to unlink it. Without a litter
    // it is unlinked at 6 m as ever, and so is one that a medic picked up.)
    // (and for 5 s after: he is unloaded a moment before his new litter is made and the monitor put back on it)
    if (!(_o isKindOf "CAManBase") && {(_u getVariable ["acme_sked_stowed", false])
        || {!isNull objectParent _u && {!isNull (_u getVariable ["acme_sked_litter", objNull])}}}) then {_o setVariable ["acme_tempusls_rideT", CBA_missionTime];};
    if (_u distance _o > 6 && {CBA_missionTime - (_o getVariable ["acme_tempusls_rideT", -10]) > 5}) exitWith {
        call _stop;
        [_o, _u, false] call ACME_fnc_tempusLsPace;
        [_o] call ACME_fnc_tempusLsChargeClear;
        _o setVariable ["acme_tempusls_pat", objNull, true];
        _o setVariable ["acme_tempusls_v", [], true];
    };
    if !((_o getVariable ["acme_tempusls_pw", [false]]) select 0) exitWith {};
    private _v = if ((_o getVariable ["acme_tempusls_pads",true]) || {_o getVariable ["acme_tempusls_ecg",false]}) then {[_u, true] call ACME_fnc_tempusLsVitals} else {[]};
    if (_v isNotEqualTo (_o getVariable ["acme_tempusls_v", []])) then { _o setVariable ["acme_tempusls_v", _v, true] };
}, 1, [_o, _u, _generation]] call CBA_fnc_addPerFrameHandler;
