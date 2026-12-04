/* B417: "increase the distance detection of applicable bags on the 550 cords" (2026-12-04).
 * A 550 cord is one thing to hang on, strung over a casualty collection point. Whether a casualty is near enough
 * for the cord's bags and clips to be offered was measured from one clip (the clip that was clicked, or the clip a
 * staged bag hangs on), 3 m in a straight line from a clip that hangs at head height (ACME_hang_leash), which is
 * 2.2 m along the ground. It is now measured from the casualty to the nearest point of the cord's whole span, pin
 * to pin through its clips, and may be ACME_hang_cordLeash metres (4).
 * Why 4 and no more: the tubing is 3 m (ACME_hang_lineLength), the bag's outlet hangs about 0.45 m under the cord
 * and the line starts on a limb up to about 0.8 m from where the casualty lies. Past 4 m no clip's line can reach,
 * and fn_ivStandServer.sqf refuses the bag ("The line doesn't reach that stand."). A mission that lengthens the
 * tubing should raise ACME_hang_cordLeash with it.
 * [clip or pin of a cord, casualty] call ACME_fnc_ivCordReach -> true when the casualty lies within that reach of
 * the cord. False for anything that is not part of a cord: an IV pole keeps its own test. */
params [["_stand", objNull, [objNull]], ["_patient", objNull, [objNull]]];
if (isNull _stand || {isNull _patient}) exitWith {false};
private _nodes = ((_stand getVariable ["ACME_ivRigRoot", objNull]) getVariable ["ACME_ivRigNodes", []]) select {!isNull _x};
if (count _nodes < 2) exitWith {false};
private _at = getPosASL _patient;
private _near = 1e9;
for "_i" from 1 to (count _nodes - 1) do {
    private _start = getPosWorld (_nodes select (_i - 1));
    private _run = (getPosWorld (_nodes select _i)) vectorDiff _start;
    private _square = _run vectorDotProduct _run;
    // two nodes on one spot: measure to the spot, never divide by a length near nothing
    private _share = if (_square < 0.0001) then {0} else {((((_at vectorDiff _start) vectorDotProduct _run) / _square) max 0) min 1};
    _near = _near min (_at vectorDistance (_start vectorAdd (_run vectorMultiply _share)));
};
_near <= ((missionNamespace getVariable ["ACME_hang_cordLeash", 4]) max (missionNamespace getVariable ["ACME_hang_leash", 3]))
