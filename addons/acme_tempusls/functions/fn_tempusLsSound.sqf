params ["_o", "_ev", ["_arg", ""], ["_context", []]];
if (isNull _o) exitWith {};
switch (_ev) do {
	case "charge": {
        private _started = [_o, "begin", parseNumber _arg] call ACME_fnc_tempusLsCharge;
        if (_started isEqualTo []) exitWith {[]};
        [_o, "aed_charging"] call ACME_fnc_tempusLsSay;
        _started
    };
    case "ready": {
        private _charge = [_o, "ready", 0, _context] call ACME_fnc_tempusLsCharge;
        // Never armed: without this the page showed a full charge for 20 s and its key did nothing.
        if (_charge isEqualTo []) exitWith {if !([_o] call ACME_fnc_tempusLsArmed) then {[_o] call ACME_fnc_tempusLsChargeClear;};};
        if (((_o getVariable ["acme_tempusls_st", ""]) find """mode"":""AED""") >= 0) then { [_o, "aed_standclear_pushtoshock"] call ACME_fnc_tempusLsSay };
        [{
            params ["_args", "_id"];
            _args params ["_o", "_charge"];
            // A previous alarm/expiry callback never owns a replacement charge.
            if (isNull _o || {(_o getVariable ["acme_tempusls_charge", []]) isNotEqualTo _charge}) exitWith {
                [_id] call CBA_fnc_removePerFrameHandler;
            };
            private _patient = _charge select 1;
            if (!(_o getVariable ["acme_tempusls_armed", false]) || {!(_o getVariable ["acme_tempusls_pads", true])}
                || {serverTime > (_charge select 5)} || {isNull _patient}
                || {(_o getVariable ["acme_tempusls_pat", objNull]) isNotEqualTo _patient}
                || {([_patient] call ACME_fnc_clinicalEpoch) != (_charge select 2)}
                || {(_o getVariable ["acme_tempusls_pw", [false]]) isNotEqualTo (_charge select 3)}) exitWith {
                [_o] call ACME_fnc_tempusLsChargeClear;
                [_id] call CBA_fnc_removePerFrameHandler;
            };
        }, 0.5, [_o, _charge]] call CBA_fnc_addPerFrameHandler; // (the alarm itself: fn_tempusLsHear.sqf)
    };
	case "disarm": {
		[_o] call ACME_fnc_tempusLsChargeClear;
		[_o, "aed_3beep"] call ACME_fnc_tempusLsSay;
	};
	// Another key dropped the charge (energy, mode, patient type): the game drops it too, without a word.
	case "drop": { [_o] call ACME_fnc_tempusLsChargeClear };
	case "analyse": { [_o, "aed_analyzingnow"] call ACME_fnc_tempusLsSay };
	case "advice": {
		if (_arg isEqualTo "1") then {
			[_o, "aed_shockadvised"] call ACME_fnc_tempusLsSay;
		} else {
			[_o, "aed_noshockadvised"] call ACME_fnc_tempusLsSay;
			[{
				params ["_o"];
				if (!isNull _o && {(_o getVariable ["acme_tempusls_pw", [false]]) select 0}) then { [_o, "aed_startcpr"] call ACME_fnc_tempusLsSay };
			}, [_o], 2.2] call CBA_fnc_waitAndExecute;
		};
	};
};
