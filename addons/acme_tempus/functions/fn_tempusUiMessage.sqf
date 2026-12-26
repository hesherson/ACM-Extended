params ["_c", "", "_msg"];
if (isNull _c || {!(_msg isEqualType "")} || {(_msg select [0, 3]) != "TP|"}) exitWith {};
private _p = _msg splitString "|";
private _mode = _c getVariable ["acme_tempus_mode", ""];
private _o = _c getVariable ["acme_tempus_obj", objNull];
// A long text comes in pieces, as character codes. Gives the whole text with its last piece, "" before that.
private _whole = {
	params ["_key"];
	private _i = parseNumber (_p param [2, "0"]);
	private _n = parseNumber (_p param [3, "1"]);
	private _buf = if (_i == 0) then { [] } else { _c getVariable [_key, []] };
	_buf set [_i, toString (((_p param [4, ""]) splitString ".") apply { parseNumber _x })];
	_c setVariable [_key, _buf];
	if (_i != _n - 1 || {count _buf != _n}) exitWith {""};
	_c setVariable [_key, []];
	private _s = _buf joinString "";
	["", _s] select (count _s < 60000)
};
switch (_p param [1, ""]) do {
	case "hello": {
		_c ctrlWebBrowserAction ["ExecJS", format ["tp.mode('%1');tp.lcd(%2)", _mode, ["false", "true"] select (_mode isEqualTo "dialog")]];
		_c setVariable ["acme_tempus_ready", true];
		if (_mode isEqualTo "mirror") then {
			private _w = parseNumber (_p param [2, "0"]);
			private _h = parseNumber (_p param [3, "0"]);
			_c setVariable ["acme_tempus_size", [_w, _h]];
			if (abs (_w - 1024) > 8 || {abs (_h - 1024) > 8}) then {
				_c ctrlSetPosition [0, 0, 1, 1];
				_c ctrlCommit 0;
			};
		};
		[_c, _o, true] call ACME_fnc_tempusPush;
	};
	case "size": {
		_c setVariable ["acme_tempus_size", [parseNumber (_p param [2, "0"]), parseNumber (_p param [3, "0"])]];
	};
	case "mon": {
		if (_mode isEqualTo "dialog" && {!isNull _o} && {(_p param [2, "0"]) isEqualTo "1"}) then {
			private _pw = _o getVariable ["acme_tempus_pw", [false, 0, false]];
			if ((_pw select 0) && {!(_pw param [2, false])}) then { _o setVariable ["acme_tempus_pw", [true, _pw select 1, true], true] };
		};
	};
	case "nibp": {
		if (_mode isEqualTo "dialog" && {!isNull _o}) then {
			_c setVariable ["acme_tempus_sNb", CBA_missionTime];
			_o setVariable ["acme_tempus_nibp", CBA_missionTime, true];
		};
	};
	case "nibpstop": {
		if (_mode isEqualTo "dialog" && {!isNull _o}) then {
			_c setVariable ["acme_tempus_sNbStop", CBA_missionTime];
			_o setVariable ["acme_tempus_nibpStop", CBA_missionTime, true];
		};
	};
	case "state": {
		if (_mode isEqualTo "dialog" && {!isNull _o}) then {
			private _s = ["acme_tempus_buf"] call _whole;
			if (_s isEqualTo "") exitWith {};
			// (its own press is not sent back to it)
			_c setVariable ["acme_tempus_sSt", _s];
			_o setVariable ["acme_tempus_st", _s, true];
		};
	};
	case "hist": {
		if (_mode isEqualTo "dialog" && {!isNull _o}) then {
			private _s = ["acme_tempus_histBuf"] call _whole;
			if (_s isEqualTo "") exitWith {};
			_c setVariable ["acme_tempus_sHist", _s];
			_o setVariable ["acme_tempus_hist", _s, true];
		};
	};
	case "fill": {
		// B452, "Update from patient" on the TC3 card: what the game knows of the casualty on this monitor, read now.
		if (_mode isEqualTo "dialog" && {!isNull _o}) then {
			// (joined with +: format cuts its result at about 8 kB, and a long record of drugs and fluids would arrive broken)
			_c ctrlWebBrowserAction ["ExecJS", "tp.fill(" + str ([_o getVariable ["acme_tempus_pat", objNull]] call ACME_fnc_tempusFill) + ")"];
		};
	};
	case "send": {
		if (_mode isEqualTo "dialog" && {!isNull _o}) then {
			private _s = ["acme_tempus_sendBuf"] call _whole;
			if (_s isNotEqualTo "") then { [_c, _o, _s] call ACME_fnc_tempusSend };
		};
	};
};
