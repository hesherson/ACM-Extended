/* Automatic blood pressures, picked on the NIBP page of the screen. The game starts them where the casualty is local, by
 * fn_tempusFeed.sqf, so they go on with the screen closed and never run twice with two medics at the screen. A start is the
 * same request as the one from the medical menu, so every open screen shows the cycle.
 * _this is [_device]. */
params ["_o"];
if !((_o getVariable ["acme_tempus_sensors", [true, false, false, false, false]]) param [2, false]) exitWith {};
private _plan = _o getVariable ["acme_tempus_nibpPlan", [-1, -1, true]];
if !(_plan select 2) exitWith {};
// (the page writes its settings as one JSON text; a text that a player typed has its quotes escaped, so it never matches)
private _st = _o getVariable ["acme_tempus_st", ""];
private _rapid = (_st find """nibpMode"":""Rapid Cuff""") >= 0;
if (!_rapid && {(_st find """nibpMode"":""Auto""") < 0}) exitWith {};
// Not before the screen can show a reading: a patient is picked, or the choice ran out (fn_tempusPush.sqf, 71 s).
(_o getVariable ["acme_tempus_pw", [false, 0, false]]) params ["_on", "_t0", ["_admitted", false]];
if (!_on || {!_admitted && {CBA_missionTime - _t0 < 71}}) exitWith {};
private _stopped = _o getVariable ["acme_tempus_nibpStop", -1];
private _start = (_o getVariable ["acme_tempus_nibp", -1]) max (_o getVariable ["ACME_eq_nibpRequest", -1]);
private _due = if (_rapid) then {
	// 30 s of rest for the arm after each cycle
	30 + (((_o getVariable ["acme_tempus_bp", []]) param [2, -1]) max _start max _stopped)
} else {
	private _at = _st find """nibpInterval"":";
	private _minutes = if (_at < 0) then {3} else {parseNumber (((_st select [_at + 15, 4]) splitString ",}") param [0, "3"])};
	((_minutes max 1) min 60) * 60 + (_start max _stopped)
};
if (CBA_missionTime < _due && {(_start max _stopped) >= 0}) exitWith {};
_o setVariable ["ACME_eq_nibpRequest", CBA_missionTime, true];
