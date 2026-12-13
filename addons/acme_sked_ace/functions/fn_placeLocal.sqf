/*
 * Where the casualty is local: put them on a laid out litter when the timer of the strap action starts. They get
 * the pose of the litter and are set down on its bed at once; nobody has to move them there by hand. The place
 * is the one fn_align gives, so nothing moves when the occupied litter takes the place of the laid out one at
 * the end of the timer.
 * Arguments: 0: casualty, 1: laid out litter.
 */
params ["_patient", "_litter"];
if (!local _patient || {isNull _litter}) exitWith {};
if ((_patient getVariable ["acme_sked_placing", objNull]) isNotEqualTo _litter) exitWith {};
if (!isNull objectParent _patient || {_patient getVariable ["acme_sked_loading", false]}) exitWith {};
private _settle = (_patient getVariable ["acme_sked_fallUntil", 0]) - serverTime;
if (alive _patient && {_settle > 0}) exitWith {
    [acme_sked_fnc_placeLocal, [_patient,_litter], _settle] call CBA_fnc_waitAndExecute;
};
private _token = (_patient getVariable ["acme_sked_placeToken", 0]) + 1;
_patient setVariable ["acme_sked_placeToken", _token];
// Lower supported Semi-Fowler first, including its existing carrier custody and collision cleanup.
if (_patient getVariable ["ACME_headElevated", false]) then {
    ["ACME_headElev_transportDown", [_patient]] call CBA_fnc_localEvent;
};
private _pose = [_patient, _litter] call acme_sked_fnc_patientPose;
if (alive _patient) then {
    [_patient, _pose, 2, true] call ace_common_fnc_doAnimation;
};
// B434: he hangs on the laid out litter at once (where that pose lies on such a litter if this machine has measured it,
// fn_attachLocal.sqf, else where his body gives now): lying free on its spot for that quarter of a second, the game
// pushed him up out of it and let him sink back (mavis 2026-12-11: "float up and down while adjusting").
if (isNil "acme_sked_alignCache") then {acme_sked_alignCache = createHashMap;};
private _cacheKey = format ["%1|%2", typeOf _litter, toLowerANSI _pose];
private _first = acme_sked_alignCache getOrDefault [_cacheKey, []];
if (count _first != 3) then {_first = [_patient, _litter, false, true] call acme_sked_fnc_align;};
if (count _first == 3 && {(attachedTo _patient) isNotEqualTo _litter}) then {
    _first params ["_off", "_dir", "_up"];
    if (!isNull attachedTo _patient) then {detach _patient;};
    _patient attachTo [_litter, _off];
    _patient setVectorDirAndUp [_dir, _up];
};
// The place is measured once the pose is on the body: a quarter of a second later.
[{
    params ["_patient", "_litter", "_token", "_cacheKey", "_pose"];
    if (!local _patient || {isNull _litter} || {!isNull objectParent _patient}
        || {(_patient getVariable ["acme_sked_placeToken", 0]) != _token}
        || {(_patient getVariable ["acme_sked_placing", objNull]) isNotEqualTo _litter}) exitWith {};
    ([_patient, _litter, false, true] call acme_sked_fnc_align) params ["_off", "_dir", "_up"];
    if (!isNull attachedTo _patient) then {detach _patient;};
    _patient attachTo [_litter, _off];
    _patient setVectorDirAndUp [_dir, _up];
    // every machine turns him so itself: the turn of an attached unit does not reliably reach them
    ["acme_sked_laidTurn", [_patient, _litter, _dir, _up]] call CBA_fnc_globalEvent;
    if (alive _patient && {(toLowerANSI animationState _patient) == toLowerANSI _pose}) then {acme_sked_alignCache set [_cacheKey, [_off, _dir, _up]];};
    ["placed", _litter, _patient, [_off]] call acme_sked_fnc_traceTransport;
}, [_patient, _litter, _token, _cacheKey, _pose], 0.25] call CBA_fnc_waitAndExecute;
