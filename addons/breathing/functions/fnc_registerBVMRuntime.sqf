#include "..\script_component.hpp"
if (isServer) then {
    // Keep one cleanup reference per provider. ACM's local action owns running BVM.
    // Paused/live sessions have no heartbeat timeout: only actual provider loss or
    // a change of owner can retire the captured episode.
    GVAR(BVM_Sessions) = [];
    [QGVAR(bvmTrack), {
        params ["_medic", "_patient", "_epoch", ["_grant",[]]];
        if (isNull _medic || {isNull _patient}) exitWith {};
        private _grantIndex = 5;
        private _duplicate = GVAR(BVM_Sessions) findIf {(_x select 0) isEqualTo _medic && {(_x select 2) == _epoch}
            && {(_x param [_grantIndex,[]]) isEqualTo _grant}};
        if (_duplicate >= 0) exitWith {};
        // Keep an immutable newer grant while a late old Track is in flight. Each obsolete row prunes itself.
        if (_grant isEqualTo []) then {GVAR(BVM_Sessions) = GVAR(BVM_Sessions) select {!((_x select 0) isEqualTo _medic && {(_x param [5,[]]) isEqualTo []})};};
        // B254: remember the owner which created this BVM episode on the server.
        // A headless-client/player locality change must not preserve an old lease.
        GVAR(BVM_Sessions) pushBack [_medic, _patient, _epoch, if (count _grant == 6) then {_grant select 3} else {owner _medic}, CBA_missionTime, _grant];
    }] call CBA_fnc_addEventHandler;

    // Scan only BVM's tracked sessions. Do not expire paused BVM by time or
    // heartbeat age: the server clock only bounds out-of-order track/session
    // replication when a treatment begins or finishes.
    [{
        private _keep = [];
        {
            _x params ["_medic", "_patient", "_epoch", "_trackedOwner", "_receivedAt", ["_grant",[]]];
            if (isNull _patient) then {continue;};
            private _session = _patient getVariable [QGVAR(BVM_session), []];
            if !(_session isEqualTo [_medic, _epoch]) then {
                // The track event can arrive before BVM_session replication.
                if (CBA_missionTime - _receivedAt < 3) then {_keep pushBack _x;};
            } else {
                if (isNull _medic || {!alive _medic} || {owner _medic != _trackedOwner}) then {
                    [_medic, _patient, _epoch,_grant] call FUNC(bvmRelease);
                } else {
                    _keep pushBack _x;
                };
            };
        } forEach GVAR(BVM_Sessions);
        GVAR(BVM_Sessions) = _keep;
    }, 1, []] call CBA_fnc_addPerFrameHandler;

    addMissionEventHandler ["EntityKilled", {
        params ["_unit"];
        {
            _x params ["_medic", "_patient", "_epoch", "", "", ["_grant",[]]];
            if (_medic isEqualTo _unit) then {[_medic, _patient, _epoch,_grant] call FUNC(bvmRelease);};
        } forEach GVAR(BVM_Sessions);
        GVAR(BVM_Sessions) = GVAR(BVM_Sessions) select {!((_x select 0) isEqualTo _unit)};
    }];
    addMissionEventHandler ["HandleDisconnect", {
        params ["_unit"];
        {
            _x params ["_medic", "_patient", "_epoch", "", "", ["_grant",[]]];
            if (_medic isEqualTo _unit) then {
                [_medic, _patient, _epoch,_grant] call FUNC(bvmRelease);
                // The unit may stay in the world as AI (review 2026-11-27). Its own machine is gone, so nothing
                // there clears what says "he is bagging": the mask and bag stayed drawn on every machine for good.
                // (The attachment and the pose are undone where the unit becomes local, cprRetireAnimLocal.)
                if ((_medic getVariable [QGVAR(BVM_patient), objNull]) isEqualTo _patient) then {
                    _medic setVariable [QGVAR(isUsingBVM), false, true];
                    _medic setVariable [QGVAR(BVM_patient), objNull, true];
                    _medic setVariable [QGVAR(BVM_epoch), -1, true];
                };
                if (!isNull _patient && {((_patient getVariable ["ACME_bvmVis", []]) param [0, objNull]) isEqualTo _medic}) then {
                    _patient setVariable ["ACME_bvmVis", nil, true];
                };
            };
        } forEach GVAR(BVM_Sessions);
        GVAR(BVM_Sessions) = GVAR(BVM_Sessions) select {!((_x select 0) isEqualTo _unit)};
        false
    }];
};
if (hasInterface) then {
    // Player replacement includes respawn and remote control. Clean the captured old provider, not ACE_player.
    ["unit", {
        params ["_unit"];
        private _session = missionNamespace getVariable [QGVAR(BVM_LocalSession), []];
        if (_session isEqualTo [] || {(_session select 0) isEqualTo _unit}) exitWith {};
        // (Review 2026-11-27.) The cleanup removes the controller, and with it the "stop" of the pose: the unit he
        // left stayed in the bagging loop, fixed to the casualty, with mask and bag drawn. Stop the pose first.
        private _old = _session select 0;
        if (!isNull _old && {local _old}) then {[_old, _session select 1, "stop", false] call ACME_fnc_bvmPose;};
        _session call FUNC(bvmCleanupLocal);
        if (!isNull _unit) then {_unit setVariable [QGVAR(isUsingBVM), false, true];};
    }] call CBA_fnc_addPlayerEventHandler;
};
