/* B417: the men an IV stand's menus look through for casualties (fn_ivStandCandidates.sqf, fn_ivStandInit.sqf).
 * An IV pole: the men within _radius of it, as before. A clip of a 550 cord: those, and every man within the
 * cord's reach of the nearest point of its span (fn_ivCordReach.sqf), so a casualty lying under the far end of the
 * cord is found from any of its clips.
 * [stand or clip, radius in metres] call ACME_fnc_ivStandMen -> [man, ...] */
params [["_stand", objNull, [objNull]], ["_radius", 3, [0]]];
if (isNull _stand) exitWith {[]};
private _men = _stand nearEntities ["CAManBase", _radius];
private _nodes = ((_stand getVariable ["ACME_ivRigRoot", objNull]) getVariable ["ACME_ivRigNodes", []]) select {!isNull _x};
if (count _nodes < 2) exitWith {_men};
private _first = getPosWorld (_nodes select 0);
private _last = getPosWorld (_nodes select (count _nodes - 1));
private _around = (_first vectorDistance _last) / 2
    + ((missionNamespace getVariable ["ACME_hang_cordLeash", 4]) max (missionNamespace getVariable ["ACME_hang_leash", 3]));
{
    if ([_stand, _x] call ACME_fnc_ivCordReach) then {_men pushBackUnique _x;};
} forEach ((ASLToAGL ((_first vectorAdd _last) vectorMultiply 0.5)) nearEntities ["CAManBase", _around]);
_men
