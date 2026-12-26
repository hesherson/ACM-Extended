params ["_o", "_energy", "_sync", ["_ptype", "Adult"], ["_page", controlNull]];
if (isNull _o) exitWith {};
private _pat = _o getVariable ["acme_tempusls_pat", objNull];
private _medic = call ACME_fnc_controlledProvider;
// The page has counted the shock when it gets here. Told that none was given, it takes it back.
if (isNull _pat || {isNull _medic} || {!([_o] call ACME_fnc_tempusLsArmed)}) exitWith {
	if (!isNull _page) then { _page ctrlWebBrowserAction ["ExecJS", "tls.noShock()"] };
	["The charge was gone. No shock was given.", 2] call ace_common_fnc_displayTextStructured;
};
private _seq = (missionNamespace getVariable ["ACME_tempusls_seq", 0]) + 1;
missionNamespace setVariable ["ACME_tempusls_seq", _seq];
private _id = format ["tls:%1:%2:%3", clientOwner, _seq, netId _o];
private _chargeId = (_o getVariable ["acme_tempusls_charge", []]) param [0, ""];
[_o, _medic, _pat, _energy, _sync, _ptype, _id, [_pat] call ACME_fnc_clinicalEpoch, serverTime, _chargeId]
    remoteExecCall ["ACME_fnc_tempusLsShock", _pat];
// The machine of the casualty decides and answers (fn_tempusLsShock.sqf). Without an answer the request is void after 15 s.
private _refused = {
	params ["_o", "_id", "_chargeId", "_page"];
	if (isNull _o) exitWith {};
	if (((_o getVariable ["acme_tempusls_charge", []]) param [0, ""]) isEqualTo _chargeId) then { [_o] call ACME_fnc_tempusLsChargeClear };
	if (!isNull _page) then { _page ctrlWebBrowserAction ["ExecJS", "tls.noShock()"] };
};
[{
	params ["_o", "_id"];
	isNull _o || {((_o getVariable ["acme_tempusls_result", []]) param [0, ""]) isEqualTo _id}
}, {
	params ["_o"];
	if !(!isNull _o && {(_o getVariable ["acme_tempusls_result", []]) param [1, false]}) then { _this call (_this select 4) };
}, [_o, _id, _chargeId, _page, _refused], 16, {
	_this call (_this select 4);
	["No answer. No shock was given.", 2] call ace_common_fnc_displayTextStructured;
}] call CBA_fnc_waitUntilAndExecute;
