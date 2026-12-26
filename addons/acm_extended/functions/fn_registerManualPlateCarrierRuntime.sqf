// B229: native ground-inventory discovery; no custom carrier menu action.
// B218 server-only carrier capacity initialization; bounded for cross-client variable propagation.
if (isServer && {isNil "ACME_carrierInventoryCapacityEH"}) then {
    ACME_carrierInventoryCapacityEH = ["ACME_carrierInventoryCapacity", {
        params ["_patient", "_cargo"];
        [{
            params ["_p", "_c"];
            isNull _p || {isNull _c} || {
                ((_p getVariable ["ACME_carrierCargo", objNull]) isEqualTo _c)
                && {count (_p getVariable [_c getVariable ["ACME_carrierSavedVar", ""], []]) == 2}
            }
        }, ACME_fnc_carrierInventoryCapacity, _this, 2, {}] call CBA_fnc_waitUntilAndExecute;
    }] call CBA_fnc_addEventHandler;
};
// B441: a removed carrier rides into a vehicle with its casualty hidden (fn_chestAccessVestPark.sqf). Hiding is
// server-only and synced, joiners included; sent once per change.
if (isServer && {isNil "ACME_carrierPropHideEH"}) then {
    ACME_carrierPropHideEH = ["ACME_carrierPropHide", {
        params [["_object", objNull, [objNull]], ["_hide", false, [false]]];
        if (!isNull _object && {(isObjectHidden _object) isNotEqualTo _hide}) then {_object hideObjectGlobal _hide;};
    }] call CBA_fnc_addEventHandler;
};
// B258: a parked carrier is a separate simple object, not automatically
// deleted with its patient. Keep this on the engine's Deleted event, not the
// Killed event: unconscious/dead casualties must retain their gear until they
// are actually despawned. Each machine only cleans its locally known props.
if (isNil "ACME_manualPlateCarrierDeletedEH") then {
    ACME_manualPlateCarrierDeletedEH = ["CAManBase", "Deleted", {
        params ["_patient"];
        if (isNull _patient) exitWith {};
        {
            private _prop = _patient getVariable [_x, objNull];
            if (!isNull _prop) then {
                detach _prop;
                deleteVehicle _prop;
            };
        } forEach ["ACME_chestAccess_vestProp", "ACME_CS_vestProp", "ACME_carrierCargo"];
        ACME_manualPlateCarrierPatients = (missionNamespace getVariable ["ACME_manualPlateCarrierPatients", []]) - [_patient];
    }] call CBA_fnc_addClassEventHandler;
};

/* Stable B183: UI acknowledgement plus owner-local manual-carrier return watchdog. */
// Track only casualties with an active manual lease. State commits enroll synchronously; lifecycle events
// handle ownership/new units and a slow audit recovers missed/late replicated events.
if (isNil "ACME_manualPlateCarrierTrackEH") then {
    ACME_manualPlateCarrierPatients = [];
    ACME_manualPlateCarrierRecoveryAt = -1;
    ACME_manualPlateCarrierTrackEH = ["ACME_manualPlateCarrierTrack", {
        params ["_patient"];
        private _patients = missionNamespace getVariable ["ACME_manualPlateCarrierPatients", []];
        private _state = if (isNull _patient) then {""}
            else {_patient getVariable ["ACME_manualPlateCarrierState", ""]};
        // Corpse evidence parked in the "off" state is inert; only a death
        // DURING removal still needs patient-owner completion/abort work.
        if (!isNull _patient && {local _patient}
            && {alive _patient || {_state == "removing"}} && {_state != ""}) then {
            _patients pushBackUnique _patient;
        } else {
            _patients = _patients - [_patient];
        };
        missionNamespace setVariable ["ACME_manualPlateCarrierPatients", _patients];
    }] call CBA_fnc_addEventHandler;
    ["CAManBase", "Local", {
        params ["_patient"];
        ["ACME_manualPlateCarrierTrack", [_patient]] call CBA_fnc_localEvent;
        // State replication can arrive just after the ownership event. A departed owner cannot re-enroll here.
        [{["ACME_manualPlateCarrierTrack", _this] call CBA_fnc_localEvent;}, [_patient], 0.5] call CBA_fnc_waitAndExecute;
    }] call CBA_fnc_addClassEventHandler;
    ["CAManBase", "init", {
        [{["ACME_manualPlateCarrierTrack", _this] call CBA_fnc_localEvent;}, [_this select 0]] call CBA_fnc_execNextFrame;
    }, true, [], true] call CBA_fnc_addClassEventHandler;
    ["CAManBase", "Killed", {
        // Death never returns or deletes parked gear. An interrupted removal
        // continues to completion/abort on its patient owner, but an already
        // removed corpse is *not* a recurring hot-registry entry.
        params ["_patient"];
        // (his next body copies his variables: by this ACM_core_fnc_carrierKitChanged knows whose carrier it is)
        _patient setVariable ["ACME_carrierRecordOf", _patient];
        if ((_patient getVariable ["ACME_manualPlateCarrierState", ""]) == "removing") then {
            ["ACME_manualPlateCarrierTrack", [_patient]] call CBA_fnc_localEvent;
        } else {
            ACME_manualPlateCarrierPatients =
                (missionNamespace getVariable ["ACME_manualPlateCarrierPatients", []]) - [_patient];
        };
    }] call CBA_fnc_addClassEventHandler;
};
if (isNil "ACME_manualPlateCarrierWatchPFH") then {
    ACME_manualPlateCarrierWatchPFH = [{
        private _now = CBA_missionTime;
        if (_now >= (missionNamespace getVariable ["ACME_manualPlateCarrierRecoveryAt", -1])) then {
            ACME_manualPlateCarrierRecoveryAt = _now + 30;
            // Local/init/state events maintain enrollment. The audit only needs to recover
            // a missed active lease; do not dispatch a tracking event for every healthy AI.
            {
                ["ACME_manualPlateCarrierTrack", [_x]] call CBA_fnc_localEvent;
            } forEach (allUnits select {
                local _x && {alive _x} && {(_x getVariable ["ACME_manualPlateCarrierState", ""]) != ""}
            });
        };
        private _kept = [];
        {
            private _p = _x;
            if (isNull _p || {!local _p}) then {continue};

            private _state = _p getVariable ["ACME_manualPlateCarrierState", ""];
            if (_state == "" || {!alive _p && {_state != "removing"}}) then {continue};

            // B264: CBA completion callbacks stay on the OLD machine after
            // transfer. The current patient owner can complete that exact
            // "removing" lease from replicated custody, or cleanly time it
            // out; neither action can affect a newer success/lease.
            if (_state == "removing") then {
                private _lease = _p getVariable ["ACME_manualPlateCarrierLease", ""];
                private _medic = _p getVariable ["ACME_manualPlateCarrierProvider", objNull];
                [_p, _medic, _lease] call ACME_fnc_manualPlateCarrierCompleteRemoval;
                if ((_p getVariable ["ACME_manualPlateCarrierState", ""]) == "removing") then {
                    private _started = _p getVariable ["ACME_manualPlateCarrierStartedAt", serverTime];
                    if (serverTime - _started >= 20) then {
                        [_p, _medic, _lease, "remove-timeout"] call ACME_fnc_manualPlateCarrierAbortRemoval;
                    };
                };
                _state = _p getVariable ["ACME_manualPlateCarrierState", ""];
                if (_state == "") then {continue};
            };
            // The same for a replacement: the wait in fn_manualPlateCarrierCommit.sqf (6 s) stays on the machine that began
            // it. When that player left meanwhile, neither Remove nor Replace was offered on this casualty again.
            if (_state == "restoring" && {serverTime - (_p getVariable ["ACME_manualPlateCarrierStartedAt", -1]) >= 8}) then {
                [_p, "replace-timeout", _p getVariable ["ACME_manualPlateCarrierLease", ""]] call ACME_fnc_manualPlateCarrierAutoReturn;
                _state = _p getVariable ["ACME_manualPlateCarrierState", ""];
                if (_state == "") then {continue};
            };

            // B441: the carrier stays off until Replace Plate Carrier, whatever moves him (drag, carry, litter,
            // SKED, Talon, carrier, Lift in Front, vehicle) and whether he wakes. Only a casualty back on his own
            // feet picks it up again (fn_manualPlateCarrierOnFeet.sqf), as ACM's Get Up does.
            if ([_p] call ACME_fnc_manualPlateCarrierOnFeet) then {
                [_p, "getup"] call ACME_fnc_manualPlateCarrierAutoReturn;
            } else {
                if (_state == "off") then {
                    if ((count (_p getVariable ["ACME_chestAccess_vestLoadout", []])) != 2
                        && {(_p getVariable ["ACME_chestAccess_vestBusy", ""]) == ""}
                        && {!(_p getVariable ["ACME_headElev_manualCarrierBorrowed", false])}) then {
                        // Something else (a full heal, a new kit) already gave the carrier back or took it away:
                        // clear the stale "off" so Remove Plate Carrier is offered again. No toast, no log entry.
                        [_p, "sync"] call ACME_fnc_manualPlateCarrierAutoReturn;
                    } else {
                        // Keep the carrier with him. The custody watchdog does this on the machine that took it
                        // off; after an ownership change it is this one's job (it is a no-op when nothing changed).
                        private _pfh = _p getVariable ["ACME_chestAccess_vestPFH", -1];
                        if !(_pfh isEqualType 0 && {_pfh >= 0}) then {[_p] call ACME_fnc_chestAccessVestPark;};
                    };
                };
            };
            if ((_p getVariable ["ACME_manualPlateCarrierState", ""]) != ""
                && {alive _p || {(_p getVariable ["ACME_manualPlateCarrierState", ""]) == "removing"}}) then {
                _kept pushBack _p;
            };
        } forEach (+(missionNamespace getVariable ["ACME_manualPlateCarrierPatients", []]));
        ACME_manualPlateCarrierPatients = _kept;
    }, 0.20, []] call CBA_fnc_addPerFrameHandler;
};

// B441: no return on ACE drag/carry setup any more. The carrier stays off and goes with him (fn_chestAccessVestPark.sqf).

if (hasInterface && {isNil "ACME_manualPlateCarrierAckEH"}) then {
    ACME_manualPlateCarrierAckEH = ["ACME_manualPlateCarrierAck", {
        params [
            ["_patient", objNull, [objNull]],
            ["_restore", false, [false]],
            ["_success", false, [false]]
        ];

        if (!_success) exitWith {
            if (!isNull ACE_player) then {
                ["Plate carrier action could not be completed.", 1.8, ACE_player, 13]
                    call ace_common_fnc_displayTextStructured;
            };
        };

        if (!isNull ACE_player) then {
            [
                ["Plate carrier removed. It stays off until someone replaces it.",
                 "Plate carrier returned to the casualty."] select _restore,
                1.8,
                ACE_player,
                13
            ] call ace_common_fnc_displayTextStructured;
        };

        [{
            params ["_patient"];
            private _display = uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull];
            if (!isNull _display
                && {(missionNamespace getVariable ["ace_medical_gui_target", objNull]) isEqualTo _patient}
                && {!isNil "ace_medical_gui_fnc_updateActions"}) then {
                [_display] call ace_medical_gui_fnc_updateActions;
            };
        }, [_patient]] call CBA_fnc_execNextFrame;
    }] call CBA_fnc_addEventHandler;
};
