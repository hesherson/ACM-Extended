/* One row a minute for the Trends screen, an hour at most. Written where the casualty is local, by fn_tempusFeed.sqf, so it
 * goes on with every screen closed. A row is [time, HR, systolic, diastolic, SpO2, breaths, ETCO2, temperature in C];
 * -1 = that sensor was not on. The pressure is the last cuff reading, and only in the row after it was taken.
 * _this is [_device, _casualty, _vitals]. */
params ["_o", "_u", "_v"];
private _rows = (_o getVariable ["acme_tempus_trend", [_u, []]]) param [1, []];
private _last = if (_rows isEqualTo []) then {-1} else {(_rows select (count _rows - 1)) select 0};
if (_last >= 0 && {CBA_missionTime - _last < 60}) exitWith {};
private _sensors = _o getVariable ["acme_tempus_sensors", [true, false, false, false, false]];
if (_sensors findIf {_x} < 0) exitWith {};
_sensors params ["_ecg", "_ox", "_cuff", "_capno", "_probe"];
private _bp = _o getVariable ["acme_tempus_bp", []];
private _fresh = _cuff && {count _bp == 4} && {(_bp select 3) isEqualTo _u} && {(_bp select 2) >= _last} && {(_bp select 1) >= 1};
_rows = +_rows;
_rows pushBack [
	round CBA_missionTime,
	if (_ecg) then {_v select 1} else {[-1, _v select 0] select (_ox && {(_v select 5) >= 0})},
	if (_fresh) then {_bp select 0} else {-1},
	if (_fresh) then {_bp select 1} else {-1},
	[-1, _v select 5] select _ox,
	[-1, _v select 6] select (_ecg || {_capno}),
	[-1, _v select 7] select _capno,
	if (_probe) then {(round ((_v select 8) * 10)) / 10} else {-1}
];
if (count _rows > 60) then {_rows deleteAt 0;};
_o setVariable ["acme_tempus_trend", [_u, _rows], true];
