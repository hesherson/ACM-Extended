/* The screen shows the time of the mission. The page runs on from the last time it was told, so it is told again only when
 * the two are half a minute apart (time skipped, days that run faster or slower).
 * _this is [_browser, _force]. */
params ["_c", ["_force", false]];
private _rate = timeMultiplier * accTime;
private _seconds = dayTime * 3600;
private _sent = _c getVariable ["acme_tempus_sClock", []];
if (!_force && {count _sent == 3} && {(_sent select 2) == _rate} && {
	private _off = (abs (_seconds - (_sent select 0) - (diag_tickTime - (_sent select 1)) * _rate)) mod 86400;
	(_off min (86400 - _off)) < 30
}) exitWith {};
_c setVariable ["acme_tempus_sClock", [_seconds, diag_tickTime, _rate]];
date params ["_year", "_month", "_day"];
_c ctrlWebBrowserAction ["ExecJS", format ["tp.clock(%1,%2,%3,%4,%5,%6,%7)", _year, _month, _day,
	floor (_seconds / 3600), floor ((_seconds mod 3600) / 60), floor (_seconds mod 60), _rate]];
