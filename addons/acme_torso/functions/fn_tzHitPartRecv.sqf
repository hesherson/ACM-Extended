// ACME torso zones (dev only): the exact point of impact reached the casualty's owner.
// If the wound was already tagged from an estimate (the damage arrived first), the tag is corrected in place;
// otherwise the point waits briefly for the damage event (ACME_fnc_tzCapture).
params [["_unit", objNull, [objNull]], ["_th", 0, [0]], ["_dcm", 0, [0]], ["_face", "", [""]]];
if (isNull _unit || {!local _unit} || {!finite _th} || {!finite _dcm}) exitWith {};
private _hits = _unit getVariable ["ACME_tz_hits", []];
private _i = (count _hits) - 1;
private _done = false;
if (_i >= 0) then {
    private _h = _hits select _i;
    if (_h isEqualType [] && {count _h >= 11} && {!(_h select 8)} && {(CBA_missionTime - (_h select 6)) <= 0.8}) then {
        [_unit, _i, _th, _dcm] call ACME_fnc_tzRefine;
        _done = true;
    };
};
if (!_done) then {
    _unit setVariable ["ACME_tz_part", [diag_tickTime, _th, _dcm, _face]];
};
