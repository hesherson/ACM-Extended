/* Who else works at this screen now, or objNull. He counts only while he really can: gone, dead, out cold or walked off
   frees it at once, without a word from his machine, so a crash never locks the device. */
params ["_o"];
if (isNull _o) exitWith {objNull};
private _by = _o getVariable ["acme_tempusls_openBy", objNull];
if (isNull _by || {_by isEqualTo player}) exitWith {objNull};
if (!isPlayer _by || {!alive _by} || {!([_by] call ace_common_fnc_isAwake)} || {_by distance _o > 4}) exitWith {objNull};
_by
