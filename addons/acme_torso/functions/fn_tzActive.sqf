// ACME torso zones (dev only): the recorded torso hits that still have a wound on "Body" (open, bandaged,
// clotted, wrapped or stitched). [] once the torso has fully healed.
params [["_p", objNull, [objNull]]];
if (isNull _p) exitWith {[]};
private _hits = _p getVariable ["ACME_tz_hits", []];
if !(_hits isEqualType [] && {count _hits > 0}) exitWith {[]};
private _any = false;
{
    private _m = _p getVariable [_x, createHashMap];
    if (_m isEqualType createHashMap && {count (_m getOrDefault ["body", []]) > 0}) exitWith {_any = true;};
} forEach ["ace_medical_openWounds", "ace_medical_bandagedWounds", "ace_medical_stitchedWounds", "ACM_damage_ClottedWounds", "ACM_damage_WrappedWounds"];
if (!_any) exitWith {[]};
_hits select {_x isEqualType [] && {count _x >= 8}}
