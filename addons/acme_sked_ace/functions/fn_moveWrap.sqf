/*
 * B439, server: before a casualty is moved (fn_moveStart.sqf), an HPMK laid out under him ("prepped": the open shell
 * spread on the ground) is wrapped, as the Wrap treatment does at its end, without its timer. Moved unwrapped, the
 * spread shell was left lying flat or dragged along splayed out. A casualty who would not be wrapped by the treatment
 * (awake and up) is left as he is. ACME_fnc_hpmkWrap runs where he is local.
 * Arguments: 0: the casualty
 */
params [["_patient", objNull, [objNull]]];
if (!isServer || {isNull _patient}) exitWith {};
if ((_patient getVariable ["ACME_hpmk_state", ""]) != "prepped") exitWith {};
[_patient getVariable ["ACME_hpmk_provider", objNull], _patient, true] call ACME_fnc_hpmkWrap;
