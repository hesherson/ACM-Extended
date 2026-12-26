uiNamespace setVariable ["ACME_TempusLS_dlg", displayNull];
private _o = ACME_tempusls_cObj;
if (!isNull _o && {(_o getVariable ["acme_tempusls_openBy", objNull]) isEqualTo player}) then {
	_o setVariable ["acme_tempusls_openBy", objNull, true];
	// The page that was charging is gone, so nobody could finish it. A full charge stays until its 20 s are over, as on the real one.
	if ((_o getVariable ["acme_tempusls_charging", []]) isNotEqualTo []) then { [_o] call ACME_fnc_tempusLsChargeClear };
};
if (ACME_tempusls_rObj isNotEqualTo ACME_tempusls_cObj) then { deleteVehicle ACME_tempusls_rObj };
ACME_tempusls_cObj = objNull;
ACME_tempusls_rObj = objNull;
ACME_tempusls_scanAt = 0; // it is one of the devices nearby again at once, or its alarm stopped for a moment
private _cam = missionNamespace getVariable ["ACME_tempusls_cam", objNull];
if (!isNull _cam) then {
	_cam cameraEffect ["terminate", "back"];
	camDestroy _cam;
};
ACME_tempusls_cam = objNull;
deleteVehicle (missionNamespace getVariable ["ACME_tempusls_light", objNull]);
ACME_tempusls_light = objNull;
// B452: whoever stood between the eye and the monitor is drawn again
["restore"] call ACME_fnc_tempusViewClear;
