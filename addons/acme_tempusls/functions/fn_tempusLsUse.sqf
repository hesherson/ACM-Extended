params ["_o"];
// 3 m, because the shock and the pacer ask for it too: from further off the screen opened and its keys did nothing.
if (!isNull _o && {_o isNotEqualTo player} && {player distance _o > 3}) exitWith {["Stand closer to the Tempus LS", 1.5] call ace_common_fnc_displayTextStructured;};
if !([_o] call ACME_fnc_tempusLsCanUse) exitWith {};
private _by = [_o] call ACME_fnc_tempusLsUser;
if (!isNull _by) exitWith {[format ["In use by %1", [_by, false, true] call ace_common_fnc_getName], 2] call ace_common_fnc_displayTextStructured;};
private _r = _o;
if (_o isEqualTo player) then {
	private _d = getDir player;
	private _f = [sin _d, cos _d, 0];
	private _p = (eyePos player) vectorAdd (_f vectorMultiply 0.8) vectorAdd [0, 0, -0.3];
	_r = "ACME_TempusLS" createVehicleLocal [0, 0, 0];
	_r enableSimulation false;
	_r setDir (_d + 180);
	_r setPosASL _p;
	private _bl = _r selectionPosition ["scr_bl", "Memory"];
	private _n = ((_r selectionPosition ["scr_br", "Memory"]) vectorDiff _bl) vectorCrossProduct ((_r selectionPosition ["scr_tl", "Memory"]) vectorDiff _bl);
	if (((_r vectorModelToWorld _n) vectorDotProduct _f) > 0) then {
		_r setDir _d;
		_r setPosASL _p;
	};
};
ACME_tempusls_cObj = _o;
ACME_tempusls_rObj = _r;
createDialog "ACME_TempusLS_dlg";
