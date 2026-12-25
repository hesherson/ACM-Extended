params ["_c", "_o", ["_force", false]];
if (isNull _c || {isNull _o} || {!(_c getVariable ["acme_tempus_ready", false])}) exitWith {};
[_c, _force] call ACME_fnc_tempusClock;
// The settings, the card and the earlier cards first: a screen that is opened late picks its patient by itself, and it must
// know the card that is on the device before it does. Every open screen follows what another medic changes.
private _st = _o getVariable ["acme_tempus_st", ""];
if (_st isNotEqualTo "" && {_force || {_st isNotEqualTo (_c getVariable ["acme_tempus_sSt", ""])}}) then {
	_c setVariable ["acme_tempus_sSt", _st];
	_c ctrlWebBrowserAction ["ExecJS", "tp.load(JSON.stringify(" + _st + "))"];
};
private _hist = _o getVariable ["acme_tempus_hist", ""];
if (_hist isNotEqualTo "" && {_force || {_hist isNotEqualTo (_c getVariable ["acme_tempus_sHist", ""])}}) then {
	_c setVariable ["acme_tempus_sHist", _hist];
	_c ctrlWebBrowserAction ["ExecJS", "tp.hist(" + _hist + ")"];
};
// Whose monitor it is now. The page gives a new casualty a new record and forgets the last pressure of the one before.
// (before the power: a screen that picks its patient by itself has to know whose card that is)
private _pat = _o getVariable ["acme_tempus_pat", objNull];
if (_force || {_pat isNotEqualTo (_c getVariable ["acme_tempus_sPat", objNull])}) then {
	_c setVariable ["acme_tempus_sPat", _pat];
	_c setVariable ["acme_tempus_sBp", []];
	_c setVariable ["acme_tempus_sTrend", [0]];
	// (the page watches for a lead that comes off this casualty, so it has to hear what is on him, also if it is the same)
	_c setVariable ["acme_tempus_sSensors", []];
	_c ctrlWebBrowserAction ["ExecJS", format ["tp.casualty('%1')", if (isNull _pat) then {""} else {[_pat] call BIS_fnc_netId}]];
};
private _pw = _o getVariable ["acme_tempus_pw", [false, 0, false]];
private _pwKey = str _pw;
if (_force || {_pwKey isNotEqualTo (_c getVariable ["acme_tempus_sPw", ""])}) then {
	_c setVariable ["acme_tempus_sPw", _pwKey];
	_pw params [["_on", false], ["_t0", 0], ["_adm", false]];
	_c ctrlWebBrowserAction ["ExecJS", format ["tp.power(%1,%2,%3)", ["false", "true"] select _on, (round ((CBA_missionTime - _t0) * 1000)) max 0, ["false", "true"] select _adm]];
};
private _sensors = _o getVariable ["acme_tempus_sensors", [true, false, false, false, false]];
if (_force || {_sensors isNotEqualTo (_c getVariable ["acme_tempus_sSensors", []])}) then {
	_c setVariable ["acme_tempus_sSensors", +_sensors];
	_c ctrlWebBrowserAction ["ExecJS", format ["tp.sensors(%1)", _sensors]];
};
private _trend = _o getVariable ["acme_tempus_trend", []];
if (_trend isNotEqualTo (_c getVariable ["acme_tempus_sTrend", [0]])) then {
	_c setVariable ["acme_tempus_sTrend", _trend];
	private _rows = if ((_trend param [0, objNull]) isEqualTo _pat) then {_trend param [1, []]} else {[]};
	_c ctrlWebBrowserAction ["ExecJS", format ["tp.trend(%1,%2)", _rows, round CBA_missionTime]];
};
// The shocks of a paired Tempus LS (fn_tempusLsShock.sqf), as [seconds ago, joules, synchronized].
private _shocks = _o getVariable ["acme_tempus_lsShocks", []];
if (_force || {_shocks isNotEqualTo (_c getVariable ["acme_tempus_sLs", []])}) then {
	_c setVariable ["acme_tempus_sLs", +_shocks];
	_c ctrlWebBrowserAction ["ExecJS", format ["tp.ls(%1)", _shocks apply {[round (serverTime - (_x select 0)), _x select 1, _x select 2]}]];
};
if (_force) then {_c ctrlWebBrowserAction ["ExecJS", format ["tp.batdok(%1)", !isNil "ACME_fnc_batdokOp"]];};
private _request = _o getVariable ["ACME_eq_nibpRequest",-1];
private _nb = _o getVariable ["acme_tempus_nibp", -1];
// A cuff that another medic starts or stops runs or stops on every screen, or an open one shows a reading that nobody took.
// (his own start and stop are not sent back to him: fn_tempusUiMessage.sqf)
private _mirror = (_c getVariable ["acme_tempus_mode",""]) == "mirror";
if (_nb isNotEqualTo (_c getVariable ["acme_tempus_sNb", -1])) then {
	_c setVariable ["acme_tempus_sNb", _nb];
	if (_nb >= 0 && {CBA_missionTime-_nb < 6}) then { _c ctrlWebBrowserAction ["ExecJS", ["tp.nibp(0,1)", "tp.nibp()"] select _mirror] };
};
private _nbStop = _o getVariable ["acme_tempus_nibpStop", -1];
if (_nbStop isNotEqualTo (_c getVariable ["acme_tempus_sNbStop", -1])) then {
	_c setVariable ["acme_tempus_sNbStop", _nbStop];
	if (_nbStop >= 0 && {CBA_missionTime-_nbStop < 6}) then { _c ctrlWebBrowserAction ["ExecJS", "tp.nibpStop()"] };
};
// A menu request only starts a cycle. It never stops one that is already running.
if (_request isNotEqualTo (_c getVariable ["ACME_eq_nibpSeen",-1])) then {
    _c setVariable ["ACME_eq_nibpSeen",_request];
    if (_request >= 0 && {CBA_missionTime-_request < 6}) then {_c ctrlWebBrowserAction ["ExecJS","tp.nibp(0)"];};
};
// The last finished cycle of this power-on, so a reopened screen keeps showing it with its time.
private _lastBp = _o getVariable ["acme_tempus_bp", []];
if (count _lastBp == 4 && {(_lastBp select 3) isEqualTo (_o getVariable ["acme_tempus_pat", objNull])}
    && {(_lastBp select 2) >= (_pw param [1, 0])}
    && {_force || {_lastBp isNotEqualTo (_c getVariable ["acme_tempus_sBp", []])}}) then {
    _c setVariable ["acme_tempus_sBp", _lastBp];
    _c ctrlWebBrowserAction ["ExecJS", format ["tp.lastBp(%1,%2,%3)", _lastBp select 0, _lastBp select 1, round ((CBA_missionTime - (_lastBp select 2)) * 1000)]];
};
private _v = +(_o getVariable ["acme_tempus_v", []]);
if (isNull _pat) then {_v = [];} else {
    if (_v isEqualTo [] && {_o distance _pat <= 6} && {(_pw select 0)}) then {_v = [_pat] call ACME_fnc_tempusVitals;};
};
private _liveSys = _v param [3, 0];
if (count _v==9) then {
    if !(_sensors select 0) then {_v set [1,-1];if !(_sensors select 1) then {_v set [0,-1];};};
    if (!(_sensors select 0) && {!(_sensors select 3)}) then {_v set [6,-1];};
    if !(_sensors select 1) then {_v set [5,-1];};
    // (no pulse at the probe: no pulse rate from it either)
    if (!(_sensors select 0) && {(_v select 5) < 0}) then {_v set [0,-1];};
    if !(_sensors select 2) then {{_v set [_x,-1];} forEach [3,4];};
    if !(_sensors select 3) then {_v set [7,-1];};
    if !(_sensors select 4) then {_v set [8,-1];};
};
// The rhythm that the monitor may name. -1: compressions or the shock itself hide it.
private _code = if (_v isEqualTo []) then {0} else {
	if (alive (_pat getVariable ["ace_medical_CPR_provider", objNull])
		|| {!isNil "ACM_circulation_fnc_recentAEDShock" && {[_pat] call ACM_circulation_fnc_recentAEDShock}}) then {-1} else {_v select 2}
};
// (a flat line on the leads is an asystole to the monitor, whatever stopped the heart)
if (_code == 0 && {(_v param [1, -1]) == 0}) then {_code = 1};
private _hb = if (_sensors select 1) then {_o getVariable ["acme_tempus_hb", -1]} else {-1};
if (_force || {_v isNotEqualTo (_c getVariable ["acme_tempus_sV", []])} || {[_code, _hb] isNotEqualTo (_c getVariable ["acme_tempus_sX", []])} || {diag_tickTime - (_c getVariable ["acme_tempus_vAt", 0]) > 5}) then {
	_c setVariable ["acme_tempus_sV", _v];
	_c setVariable ["acme_tempus_sX", [_code, _hb]];
	_c setVariable ["acme_tempus_vAt", diag_tickTime];
	private _js = if (_v isEqualTo []) then {
		"tp.vitals({hr:null,electricalHR:null,rhythm:1,spo2:null,resp:null,etco2:null,sys:null,dia:null,mean:null,t1:null,t2:null,pi:null,sphb:null,code:0})"
	} else {
		_v params ["_hr", "_ehr", "_rh", "_sys", "_dia", "_spo2", "_rr", "_co2", "_tc"];
		private _r = switch (true) do {
			case (_rh in [0, 1, 2, 3, 4, 5]): {_rh};
			case (_rh == 102): {4};
			default {0};
		};
		private _n = { if (_this < 0) then {"null"} else {str _this} };
		private _mean = round (_dia + (_sys - _dia) / 3);
		// (the live pressure, not the cuff: the perfusion index needs only the SpO2 sensor)
		private _pi = if (_spo2 > 0) then {
			private _sys = _liveSys;
			(round (linearConversion [60, 120, _sys, 4, 60, true])) / 10
		} else { "null" };
		private _t = if (_tc < 0) then {"null"} else { str ((round ((_tc * 9 / 5 + 32) * 10)) / 10) };
		format ["tp.vitals({hr:%1,electricalHR:%2,rhythm:%3,spo2:%4,resp:%5,etco2:%6,sys:%7,dia:%8,mean:%9,t1:%10,t2:null,pi:%11,sphb:%12,code:%13})",
			_hr call _n, _ehr call _n, _r, _spo2 call _n, _rr call _n, _co2 call _n, _sys call _n, _dia call _n, _mean call _n, _t, _pi, _hb call _n, _code]
	};
	_c ctrlWebBrowserAction ["ExecJS", _js];
};

[_c, _o, false, _force] call ACME_fnc_tempusWaveforms;
