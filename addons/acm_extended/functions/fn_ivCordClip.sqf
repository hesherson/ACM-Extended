/* B417: which clip of a 550 cord a casualty's running bag goes on (the server, fn_ivStandServer.sqf "request").
 * The casualty is offered when he lies near any part of the cord (fn_ivCordReach.sqf), so the bag cannot be tied
 * to the clip that was clicked or that held the staged bag: its 3 m of tubing may not reach from there. The clip
 * that was asked for is kept when it is free and its bag's line reaches with 15 cm to spare. Otherwise the bag
 * goes to the free clip, within the requester's reach, that needs the least line. The server's own reach test on
 * the drawn line (span against deployed length) still decides after this.
 * The line each clip needs is estimated from where it starts on the casualty (the site's bone,
 * fn_ivPatientEndpoint.sqf) to a point 0.45 m under the clip: the outlet of the bag hanging on it
 * (0.38 m for a 250 mL bag, 0.47 m for 500 mL, 0.56 m for 1000 mL; fn_ivRigBag.sqf, ACME_lineOutlet).
 * [clip, casualty, limb, site, iv (false: IO), requester] call ACME_fnc_ivCordClip -> clip
 * (the object it was given when that is not a clip of a cord, or no clip of the cord is free) */
params [["_stand", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_part", "", [""]], ["_site", -1, [0]],
    ["_iv", true, [true]], ["_requester", objNull, [objNull]]];
if (isNull _patient || {!(_stand isKindOf "ACME_IVCarabiner")}) exitWith {_stand};
private _length = missionNamespace getVariable ["ACME_hang_lineLength", 3];
// (a line cut to measure, ACME_hang_lineLength -1, reaches from any clip)
if (_length <= 0) exitWith {_stand};
private _clips = (((_stand getVariable ["ACME_ivRigRoot", objNull]) getVariable ["ACME_ivRigNodes", []]) select {
    !isNull _x && {_x isKindOf "ACME_IVCarabiner"}
}) select {
    private _slots = _x getVariable ["ACME_ivStand_slots", [objNull, objNull]];
    private _staged = _x getVariable ["ACME_ivStand_staged", [[], []]];
    ((_x getVariable ["ACME_ivStand_hookIndices", [0, 1]]) findIf {isNull (_slots select _x) && {(_staged select _x) isEqualTo []}}) >= 0
};
if (!isNull _requester) then {_clips = _clips select {[_requester, _x] call ACME_fnc_ivStandInReach};};
if (_clips isEqualTo []) exitWith {_stand};
([toLowerANSI _part, _site, _iv] call ACME_fnc_ivPatientEndpoint) params [["_bone", ""]];
// (a bone the casualty's shape does not name gives [0,0,0]: then the line is measured from where he lies)
private _on = if (_bone == "") then {[0, 0, 0]} else {_patient selectionPosition [_bone, "FireGeometry", "AveragePoint"]};
private _from = _patient modelToWorldVisualWorld _on;
private _need = {((getPosWorld _this) vectorDiff [0, 0, 0.45]) vectorDistance _from};
if (_stand in _clips && {(_stand call _need) <= _length - 0.15}) exitWith {_stand};
private _best = _stand;
private _least = 1e9;
{
    private _line = _x call _need;
    if (_line < _least) then {_least = _line; _best = _x;};
} forEach _clips;
_best
