/* Volume from the menu of the device. In Tactical it only whispers to whoever kneels beside it. Returns [factor, metres]. */
params ["_o"];
private _st = _o getVariable ["acme_tempusls_st", ""];
private _factor = [1, 0.4] select ((_st find """vol"":""Low""") >= 0);
if ((_st find """vol"":""High""") >= 0) then {_factor = 1.6;};
if ((_st find """tactical"":true") >= 0) exitWith {[_factor * 0.25, 3]};
[_factor, 15]
