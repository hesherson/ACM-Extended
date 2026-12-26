/* A charge counts only until its own end. After a crash of the medic nobody is left to clear it, so the time decides. */
params ["_o"];
if (isNull _o) exitWith {false};
private _charge = _o getVariable ["acme_tempusls_charge", []];
(_o getVariable ["acme_tempusls_armed", false]) && {_o getVariable ["acme_tempusls_pads", true]} && {count _charge == 6} && {serverTime <= (_charge select 5)}
