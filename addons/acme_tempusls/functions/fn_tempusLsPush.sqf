params ["_c", "_o", ["_force", false]];
if (isNull _c || {isNull _o} || {!(_c getVariable ["acme_tempusls_ready", false])}) exitWith {};
private _mode = _c getVariable ["acme_tempusls_mode", ""];
private _pw = (_o getVariable ["acme_tempusls_pw", [false]]) select 0;
if (_force || {_pw isNotEqualTo (_c getVariable ["acme_tempusls_sPw", -1])}) then {
	_c setVariable ["acme_tempusls_sPw", _pw];
	_c ctrlWebBrowserAction ["ExecJS", format ["tls.power(%1)", _pw]];
};
// The pacer stopped by itself (out of reach, pads off): the open screen, which nobody loads again, has to say so.
if (_mode isEqualTo "dialog" && {(_c getVariable ["acme_tempusls_sPace", [false]]) select 0} && {!((_o getVariable ["acme_tempusls_pace", [false]]) select 0)}) then {
	_c setVariable ["acme_tempusls_sPace", [false]];
	_c ctrlWebBrowserAction ["ExecJS", "tls.paceOff()"];
};
private _minute = floor (dayTime * 60);
if (_force || {_minute != (_c getVariable ["acme_tempusls_sMinute", -1])}) then {
	_c setVariable ["acme_tempusls_sMinute", _minute];
	private _hours = floor (_minute / 60);
	private _rest = _minute - 60 * _hours;
	_c ctrlWebBrowserAction ["ExecJS", format ["tls.clock('%1%2:%3%4')", ["", "0"] select (_hours < 10), _hours, ["", "0"] select (_rest < 10), _rest]];
};
private _pat = _o getVariable ["acme_tempusls_pat", objNull];
private _pads=_o getVariable ["acme_tempusls_pads",true];
private _leads=_o getVariable ["acme_tempusls_ecg",false];
private _ecg=_pads || {_leads};
private _v = [_o getVariable ["acme_tempusls_v", []], []] select (isNull _pat || {!_ecg});
if (_v isEqualTo [] && {!isNull _pat} && {_ecg} && {_pw} && {_o distance _pat <= 6}) then {
    _v = [_pat] call ACME_fnc_tempusLsVitals;
};
if (count _v == 5) then {
    // The rest comes once a second. Hands on the chest and a captured beat are read at once: the first one stops a shock.
    _v = +_v;
    _v set [3, alive (_pat getVariable ["ace_medical_CPR_provider", objNull])];
    _v set [4, _pat getVariable ["acme_tempusls_capture", false]];
};
if (_force || {[_pads,_leads] isNotEqualTo (_c getVariable ["ACME_eq_sSignals",[]])} || {_v isNotEqualTo (_c getVariable ["acme_tempusls_sV", -1])} || {diag_tickTime - (_c getVariable ["acme_tempusls_vAt", 0]) > 5}) then {
	_c setVariable ["ACME_eq_sSignals",[_pads,_leads]];
	_c setVariable ["acme_tempusls_sV", _v];
	_c setVariable ["acme_tempusls_vAt", diag_tickTime];
	private _js = if (_v isEqualTo []) then {
		"tls.vitals({hr:0,rhythm:'asystole',pads:false,ecg:false,leads:false,shockable:false,cpr:false,capture:false})"
	} else {
		_v params ["_hr", "_rh", "_shock", "_cpr", "_cap"];
		format ["tls.vitals({hr:%1,rhythm:'%2',pads:%6,ecg:%7,leads:%8,shockable:%3,cpr:%4,capture:%5})", _hr, _rh, _shock && _pads, _cpr, _cap && _pads,_pads,_ecg,_leads]
	};
	_c ctrlWebBrowserAction ["ExecJS", _js];
};
// After the signals: a new page takes its first "pads on" for pads just put on, and that would drop the charge and stop the pacer.
private _st = _o getVariable ["acme_tempusls_st", ""];
if (_st isNotEqualTo "" && {_force || {_mode isEqualTo "mirror" && {_st isNotEqualTo (_c getVariable ["acme_tempusls_sSt", ""])}}}) then {
	_c setVariable ["acme_tempusls_sSt", _st];
	// The age moves every timer on, and pacing that the game has stopped since does not start again from an old state.
	private _age = (serverTime - (_o getVariable ["acme_tempusls_stAt", serverTime])) max 0;
	private _paced = _mode isNotEqualTo "dialog" || {(_o getVariable ["acme_tempusls_pace", [false]]) select 0};
	_c ctrlWebBrowserAction ["ExecJS", "tls.load(" + _st + format [",%1,%2)", _age toFixed 2, _paced]];
};
// Native pad/clinical identity invalidates stale browser charge and pacer presentation.
private _episode = if (isNull _pat) then {-1} else {[_pat] call ACME_fnc_clinicalEpoch};
// (netId is the same for everybody in singleplayer: two casualties there shared their shocks and timers)
private _session = format ["%1:%2", if (isNull _pat) then {""} else {[_pat] call BIS_fnc_netId}, _episode];
private _charging = _o getVariable ["acme_tempusls_charging", []];
private _armed = [_o] call ACME_fnc_tempusLsArmed;
private _authorized = _armed || {count _charging == 6 && {serverTime - (_charging select 5) <= 15}};
_c ctrlWebBrowserAction ["ExecJS", format ["tls.therapy('%1',%2,%3)", _session, _authorized, _armed]];
private _link = !isNull (_o getVariable ["acme_tempusls_link", objNull]);
if (_force || {_link isNotEqualTo (_c getVariable ["acme_tempusls_sLink", -1])}) then {
	_c setVariable ["acme_tempusls_sLink", _link];
	_c ctrlWebBrowserAction ["ExecJS", format ["tls.link(%1)", _link]];
};

[_c, _o, true, _force] call ACME_fnc_tempusWaveforms;
