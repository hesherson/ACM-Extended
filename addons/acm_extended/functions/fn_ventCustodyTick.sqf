/* Only deployed devices are scanned. Corpses remain registered after allUnits excludes them.
   In-session UID recovery covers reconnect/respawn. The server ledger is not a cross-mission save service. */
if (!isServer) exitWith {};
private _records = missionNamespace getVariable ["ACME_vent_custody", createHashMap];
private _now = CBA_missionTime;
{
    private _id = _x;
    // A local inventory acknowledgement can finalize another entry in this snapshot.
    if !(_id in _records) then {continue;};
    private _r = _records get _id;
    private _patient = _r get "patient";
    private _phase = _r get "phase";
    private _deleted = _r getOrDefault ["deleted", false];
    if (!isNull _patient && {!_deleted}) then {
        _r set ["lastPos", getPosASL _patient];
        _r set ["lastVehicle", [_patient] call ACME_fnc_patientVehicle];
        if (_phase == "attached") then {
            private _state = [];
            {if (!isNil {_patient getVariable _x}) then {_state pushBack [_x, _patient getVariable _x];};} forEach ([] call ACME_fnc_ventDeviceFields);
            _r set ["settings", _state];
        };
    };
    private _gone = isNull _patient || {_deleted};
    // An automatically recovered vehicle-sourced device returns to that exact cargo.
    // Explicit removal still transfers custody to the provider who removes it.
    private _origin = _r getOrDefault ["supplyOrigin", []];
    private _originVehicle = _origin param [1, objNull];
    if ((_phase == "refund" || {_phase == "attached" && {_gone}}) && {!isNull _originVehicle}) then {
        _originVehicle addItemCargoGlobal ["ACME_Ventilator", 1];
        {_originVehicle setVariable [_x select 0, _x select 1, true];} forEach (_r get "settings");
        _r set ["phase", "finalizing"];
        _phase = "finalizing";
    };
    if (_phase == "refund" || {_phase == "attached" && {_gone}}) then {
        private _supplier = _r getOrDefault ["supplier", objNull];
        private _uid = _r getOrDefault ["supplierUID", ""];
        // A deleted AI donor has no entity or UID to receive the item. Keep the original
        // origin record, but recover through the captured operator near the last device position.
        if (isNull _supplier && {_uid == ""}) then {
            _supplier = _r getOrDefault ["recoveryOperator", objNull];
            _uid = _r getOrDefault ["recoveryOperatorUID", ""];
        };
        if ((isNull _supplier || {!alive _supplier} || {_uid != "" && {getPlayerUID _supplier != _uid}}) && {_uid != ""}) then {
            if (_now >= (_r getOrDefault ["nextResolve", 0])) then {
                _r set ["nextResolve", _now + 2];
                private _found = (allPlayers select {alive _x && {getPlayerUID _x == _uid}}) param [0, objNull];
                if (!isNull _found) then {_supplier = _found; _r set ["supplier", _found];};
            };
        };
        if (_phase == "attached" && {!(_r getOrDefault ["stopped", false])} && {!isNull _patient}) then {
            _r set ["stopped", true];
            ["ACME_ventPatientClear", [_patient, _id, false], _patient] call CBA_fnc_targetEvent;
        };
        if ([_supplier, _patient, _r get "lastPos", _r get "lastVehicle"] call ACME_fnc_ventRecoveryNear) then {
            _r set ["recipient", _supplier];
            _r set ["recipientUID", _uid];
            _r set ["phase", "returning"];
            _r set ["lastSent", -100];
            if (!isNull _patient) then {_patient setVariable ["ACME_vent_recovering", true, true];};
            _phase = "returning";
        };
    };
    // B451: he who takes it off left for good (or cannot be given it): after a minute it is on the casualty again, so
    // anybody can take it off. A device that was never put on lies at his side instead. Before, nobody could connect,
    // open or take off a ventilator on this casualty for the rest of the mission. (An answer that is still on its way has
    // had two seconds since the last send.) The same for a casualty who is gone, when nobody comes for his device.
    if (_phase in ["refund", "returning"] || {_phase == "attached" && {_gone}}) then {
        private _since = _r getOrDefault ["waitsSince", -1];
        if (_since < 0) exitWith {_r set ["waitsSince", _now];};
        if (_now - _since < 60 || {_now - (_r get "lastSent") < 2}) exitWith {};
        private _mine = !_gone && {(_patient getVariable ["ACME_vent_custodyId", ""]) == _id};
        if (_mine && {_patient getVariable ["ACME_vent_onPatient", false]}) then {
            _r set ["phase", "attached"];
            _r set ["lateRecipient", _r getOrDefault ["recipient", objNull]];
            _r set ["recipient", objNull];
            _r set ["recipientUID", ""];
            _patient setVariable ["ACME_vent_recovering", false, true];
            // Its circuit too: without it the device could be opened and started, but gave no breath in simple mode or by mask.
            if ([_patient, _r getOrDefault ["interface", "INVASIVE"]] call ACME_fnc_ventCanAttach) then {_patient setVariable ["ACME_vent_circuit", true, true];};
        } else {
            private _seat = _r getOrDefault ["lastVehicle", objNull];
            if (isNull _seat) then {
                private _where = _r get "lastPos";
                _seat = createVehicle ["GroundWeaponHolder", ASLToAGL _where, [], 0, "CAN_COLLIDE"];
                _seat setPosASL _where;
            };
            _seat addItemCargoGlobal ["ACME_Ventilator", 1];
            _r set ["phase", "finalizing"];
            _r set ["lastSent", -100];
        };
        _phase = _r get "phase";
    } else {
        if ((_r getOrDefault ["waitsSince", -1]) >= 0) then {_r set ["waitsSince", -1];};
    };
    if (_phase == "finalizing") then {
        if (isNull _patient || {_deleted} || {(_patient getVariable ["ACME_vent_custodyId", ""]) != _id}) then {
            _records deleteAt _id;
        } else {
            if (_now - (_r get "lastSent") >= 2) then {
                _r set ["lastSent", _now];
                ["ACME_ventPatientClear", [_patient, _id, true], _patient] call CBA_fnc_targetEvent;
            };
        };
        continue;
    };
    if (_now - (_r get "lastSent") < 2) then {continue;};
    if (_phase == "taking") then {
        _r set ["lastSent", _now];
        private _supplier = _r get "supplier";
        // B451: he left the game before his machine answered. Nothing was taken from anybody, so the request ends here:
        // it stayed open for the rest of the mission before, and nobody could connect a ventilator to this casualty.
        if (isNull _supplier) then {
            if (!isNull _patient && {(_patient getVariable ["ACME_vent_custodyId", ""]) == _id}) then {
                _patient setVariable ["ACME_vent_custodyId", "", true];
            };
            _records deleteAt _id;
        } else {
            ["ACME_ventInventory", ["take", _id, _supplier, _patient], _supplier] call CBA_fnc_targetEvent;
        };
    };
    if (_phase == "returning") then {
        private _recipient = _r getOrDefault ["recipient", objNull];
        private _uid = _r getOrDefault ["recipientUID", ""];
        private _receipt = if (isNull _recipient) then {[]} else {(_recipient getVariable ["ACME_vent_inventoryReceipts", createHashMap]) getOrDefault [_id + ":give", []]};
        if (!(_receipt isEqualTo []) && {_receipt select 0}) then {
            _r set ["phase", "finalizing"]; _r set ["lastSent", -100];
            continue;
        };
        // A reconnect can resume an undelivered return. Receipts survive normal owner changes and respawn.
        if ((isNull _recipient || {!alive _recipient}) && {_uid != ""}) then {
            private _new = (allPlayers select {alive _x && {getPlayerUID _x == _uid}}) param [0, objNull];
            if (!isNull _new) then {_recipient = _new; _r set ["recipient", _new];};
        };
        // (each send is good for ten seconds and the last one goes out ten seconds before the minute above is over: a game
        // that hung meanwhile takes none of them any more, when the device may be with somebody else by then)
        if (!isNull _recipient && {_now - (_r getOrDefault ["waitsSince", _now]) < 50}
            && {[_recipient, _patient, _r get "lastPos", _r get "lastVehicle"] call ACME_fnc_ventRecoveryNear}) then {
            _r set ["lastSent", _now];
            ["ACME_ventInventory", ["give", _id, _recipient, _patient, _r get "settings", _r get "lastPos", _r get "lastVehicle", serverTime + 10], _recipient] call CBA_fnc_targetEvent;
        };
    };
} forEach (keys _records);
if (count _records == 0) then {
    private _pfh = missionNamespace getVariable ["ACME_vent_custodyPFH", -1];
    if (_pfh >= 0) then {[_pfh] call CBA_fnc_removePerFrameHandler; missionNamespace setVariable ["ACME_vent_custodyPFH", -1];};
};
