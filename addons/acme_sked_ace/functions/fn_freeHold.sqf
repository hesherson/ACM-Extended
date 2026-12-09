/*
 * Server, twice a second: an awake AI casualty strapped to a litter that stands still is held free (detached and
 * put back in place every frame) instead of attached to it. The game draws an attached man's animation only about
 * once a second (measured 2026-12-07: 6 of 30 pictures of his face changed attached, 25 of 30 held free), and his
 * face and eyes are what show that he is awake ("facial expressions and eye movement is extremely important").
 * The moment the litter moves, anything is asked of it (fn_request.sqf), he passes out, dies or is treated, he is
 * attached again (fn_freeRelease.sqf). Players, casualties local to another machine, and any casualty while a player
 * on another machine could see him are always attached.
 * acme_sked_freeStill false: never held free (checked in game 2026-12-07: face 28 of 30 pictures changing, re-attached on moving and on passing out).
 */
if (!isServer) exitWith {};
// Only where every player looks from this machine: another machine draws a free man on the surface under him, 15 cm
// down into the litter (measured 2026-12-07, dedicated server + client: 0.148 m on the server, 0.001 m on the client).
// So: single player, or a host playing alone. A second player joining lets go of him at the next check.
private _on = missionNamespace getVariable ["acme_sked_freeStill", true];
_on = _on && {!isMultiplayer || {hasInterface && {(allPlayers - entities "HeadlessClient_F") isEqualTo [player]}}};
{
    private _litter = _x;
    private _patient = _litter getVariable ["acme_sked_patient", objNull];
    private _free = !isNull _patient && {(_patient getVariable ["acme_sked_freeOn", objNull]) isEqualTo _litter};
    private _here = [getPosWorld _litter, vectorDir _litter, vectorUp _litter];
    private _was = _litter getVariable ["acme_sked_freeSeen", []];
    _litter setVariable ["acme_sked_freeSeen", _here];
    private _still = _was isNotEqualTo [] && {((_was#0) distance (_here#0)) < 0.01} && {((_was#1) vectorDotProduct (_here#1)) > 0.9999}
        && {((_was#2) vectorDotProduct (_here#2)) > 0.9999};
    private _ok = _on && {!isNull _patient} && {local _patient} && {!isPlayer _patient} && {alive _patient}
        && {lifeState _patient != "INCAPACITATED"} && {!(_patient getVariable ["ACE_isUnconscious", false])}
        && {isNull objectParent _patient} && {!(_patient getVariable ["acme_sked_loading", false])}
        && {(_patient getVariable ["acme_sked_litter", objNull]) isEqualTo _litter}
        && {(_litter getVariable ["acme_sked_attach", []]) isNotEqualTo []}
        && {([_litter] call acme_sked_fnc_patientRoot) isEqualTo _litter}
        && {isNull (_litter getVariable ["acme_drag_by", objNull])}
        && {isNull (_litter getVariable ["acme_hoistHook", objNull])}
        && {isNull (_litter getVariable ["acme_hoistRoot", objNull])}
        && {isNull (_litter getVariable ["acme_sked_inVehicle", objNull])}
        && {isNull (_litter getVariable ["ace_common_owner", objNull])}
        && {!(_litter getVariable ["acme_talon_busy", false])}
        && {isNil "ACME_fnc_patientAnimHeld" || {!([_patient] call ACME_fnc_patientAnimHeld)}};
    if (_free) then {
        if (!_ok || {!_still}) then {[_patient, _litter] call acme_sked_fnc_freeRelease;};
    } else {
        if (_ok && {_still} && {(attachedTo _patient) isEqualTo _litter}
            && {(toLowerANSI animationState _patient) isEqualTo (toLowerANSI ([_patient, _litter] call acme_sked_fnc_patientPose))}) then {
            private _hold = [getPosWorldVisual _patient, vectorDirVisual _patient, vectorUpVisual _patient];
            detach _patient;
            _patient setPosWorld (_hold#0);
            _patient setVectorDirAndUp [_hold#1, _hold#2];
            _patient setVelocity [0, 0, 0];
            _patient disableCollisionWith _litter;
            [_litter, _patient] remoteExecCall ["disableCollisionWith", _litter];
            private _root = attachedTo _litter;
            if (!isNull _root) then {
                _patient disableCollisionWith _root;
                [_root, _patient] remoteExecCall ["disableCollisionWith", _root];
            };
            _patient setVariable ["acme_sked_freeHold", [_hold#0, _hold#1, _hold#2, _here]];
            _patient setVariable ["acme_sked_freeOn", _litter, true];
            if ((_patient getVariable ["acme_sked_freeKilledEh", -1]) < 0) then {
                _patient setVariable ["acme_sked_freeKilledEh", _patient addEventHandler ["Killed", {
                    params ["_unit"];
                    private _on = _unit getVariable ["acme_sked_freeOn", objNull];
                    if (!isNull _on) then {[_unit, _on] call acme_sked_fnc_freeRelease;};
                }]];
            };
            ACME_sked_freeHeld pushBackUnique _patient;
            ["patient held free", _litter, _patient, []] call acme_sked_fnc_traceTransport;
        };
    };
} forEach entities [["ACME_SKED_Wrapped"], [], false, true];
// whoever is still held but no longer on a litter we looked at
{
    private _on = _x getVariable ["acme_sked_freeOn", objNull];
    if (isNull _x || {isNull _on} || {(_on getVariable ["acme_sked_patient", objNull]) isNotEqualTo _x}) then {
        [_x, _on] call acme_sked_fnc_freeRelease;
    };
} forEach +ACME_sked_freeHeld;
