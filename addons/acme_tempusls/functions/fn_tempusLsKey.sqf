params ["_k", ["_edge", ""]];
private _d = ctrlParent _k;
private _name = _k getVariable ["acme_tempusls_key", ""];
private _o = ACME_tempusls_cObj;
private _b = _d displayCtrl 100;
if (isNull _o) exitWith {};
switch (_name) do {
	case "power": {}; // Hold events own power, not ButtonClick.
	case "shock": {
		// B452: a synchronized shock is given only while the key is held, as on the real device. "down" starts the wait
		// for the R wave, "up" (the key was let go) or "exit" (the pointer left it) ends it. Without SYNC the click gives
		// the shock, as before. The page decides which of them counts (tls.key in tempusls.html).
		if (_edge in ["up", "exit"]) exitWith {
			// (no click follows a press that ended beside the key: what that click would have read is forgotten. Not when
			// the shock was already given while it was held: a click that still comes says nothing about the spent charge)
			if (_edge isEqualTo "exit" && {[_o] call ACME_fnc_tempusLsArmed}) then { _k setVariable ["acme_tempusls_downOk", false]; };
			if (_k getVariable ["acme_tempusls_held", false]) then {
				_k setVariable ["acme_tempusls_held", false];
				_b ctrlWebBrowserAction ["ExecJS", "tls.key('shockup')"];
			};
		};
		// The same rules as in fn_tempusLsShock.sqf, asked before the page counts a shock that nobody gets.
		private _pat = _o getVariable ["acme_tempusls_pat", objNull];
		private _medic = call ACME_fnc_controlledProvider;
		private _why = switch (true) do {
			case (!((_o getVariable ["acme_tempusls_pw", [false]]) select 0)): { "The Tempus LS is switched off" };
			case (isNull _pat || {!(_o getVariable ["acme_tempusls_pads", true])}): { "The pads are not on a patient" };
			case (!([_o] call ACME_fnc_tempusLsArmed)): {
				// (a charge that nobody finished is not on its way any more, see ACME_fnc_tempusLsCharge)
				["Not charged", "Still charging"] select (serverTime - ((_o getVariable ["acme_tempusls_charging", []]) param [5, -100]) <= 15)
			};
			case (_medic distance _o > 3): { "Stand closer to the Tempus LS" };
			case (_o distance _pat > 6): { "The Tempus LS is too far from the patient" };
			case (([_medic, _pat] call ACME_fnc_patientInteractionDistance) > (missionNamespace getVariable ["ace_medical_gui_maxDistance", 3])): { "Too far from the patient to shock" };
			default { "" };
		};
		if (_edge isEqualTo "down") exitWith {
			// (a refusal is told by the click that follows, once)
			_k setVariable ["acme_tempusls_downOk", _why isEqualTo ""];
			if (_why isEqualTo "") then {
				_k setVariable ["acme_tempusls_held", true];
				_b ctrlWebBrowserAction ["ExecJS", "tls.key('shockdown')"];
			};
		};
		private _wasOk = _k getVariable ["acme_tempusls_downOk", false];
		_k setVariable ["acme_tempusls_downOk", false];
		// The press was accepted and the charge is gone by now: the shock was given while the key was held.
		if (_why isNotEqualTo "" && {_wasOk}) exitWith {};
		if (_why isNotEqualTo "") exitWith { [_why, 1.5] call ace_common_fnc_displayTextStructured };
		_b ctrlWebBrowserAction ["ExecJS", "tls.key('shock')"];
	};
	default { _b ctrlWebBrowserAction ["ExecJS", format ["tls.key('%1')", _name]] };
};
