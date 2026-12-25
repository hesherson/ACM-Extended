/* What the device says is state, not a sound over the network: every player near it plays it himself (fn_tempusLsHear.sqf),
   as loud as Volume and Tactical allow. Each entry is [number, sound, serverTime]. */
params ["_o", "_sound"];
if (isNull _o) exitWith {};
private _said = +(_o getVariable ["acme_tempusls_said", []]);
private _last = if (_said isEqualTo []) then {0} else {(_said select (count _said - 1)) select 0};
_said pushBack [_last + 1, _sound, serverTime];
if (count _said > 3) then {_said deleteAt 0};
_o setVariable ["acme_tempusls_said", _said, true];
