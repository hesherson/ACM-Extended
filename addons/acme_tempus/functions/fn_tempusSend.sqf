/* The Data Input/Output key and the Send button of the 12 lead: the card or the reading goes to the log that BATDOK keeps for
 * the casualty, on the server. The page writes one line for each entry, label and note with a tab between them. The first
 * line says what it is: "card" sends the readings that are on the screen as well. Only with acme_atak.
 * _this is [_browser, _device, _text]. */
params ["_c", "_o", "_text"];
if (isNil "ACME_fnc_batdokOp") exitWith {};
private _u = _o getVariable ["acme_tempus_pat", objNull];
private _medic = call ACME_fnc_controlledProvider;
if (isNull _u || {isNull _medic}) exitWith {};
private _lines = (_text splitString (toString [10])) select [0, 6];
private _kind = _lines deleteAt 0;
if (isNil "_kind") exitWith {};
{
	(_x splitString (toString [9])) params [["_label", ""], ["_note", ""]];
	if (_label isNotEqualTo "") then {
		[_u, "log", ["event", _label, ["note", _note select [0, 700]]], _medic] remoteExecCall ["ACME_fnc_batdokOp", 2];
	};
} forEach _lines;
// The readings as this screen has them: -1 where no sensor is on.
private _v = _c getVariable ["acme_tempus_sV", []];
if (_kind isEqualTo "card" && {count _v == 9} && {(_v findIf {_x >= 0}) >= 0}) then {
	_v params ["_hr", "_ehr", "", "", "", "_spo2", "_rr", "_co2", "_temp"];
	private _bp = _o getVariable ["acme_tempus_bp", []];
	if (count _bp != 4 || {(_bp select 3) isNotEqualTo _u} || {(_v select 3) < 0}) then {_bp = [-1, -1];};
	[_u, "vit", [[_hr, _ehr] select (_ehr >= 0), _spo2, _rr, _bp select 0, _bp select 1, _temp, _co2, ""], _medic] remoteExecCall ["ACME_fnc_batdokOp", 2];
};
// So that the medic finds him on his device.
if (_u isNotEqualTo _medic && {!isNil "ACME_batdok_roster"}) then {ACME_batdok_roster pushBackUnique _u;};
