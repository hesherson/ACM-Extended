/* Head look during CPR and the BVM (2026-11-27). Once, on every machine.
 * A posed provider is held in place without attachTo, which is what takes a player's look away
 * (ACME_fnc_poseFreeWatch, every frame on machines with a player). Collision between him and the casualty is
 * switched where each of the two is local: the event below, on every machine (the casualty may be the server's).
 */
if (isNil "ACME_poseCollisionEH") then {
    ACME_poseCollisionEH = ["ACME_poseCollision", {
        params [["_a", objNull, [objNull]], ["_b", objNull, [objNull]], ["_on", true, [true]]];
        if (isNull _a || {isNull _b}) exitWith {};
        if (_on) then {_a enableCollisionWith _b;} else {_a disableCollisionWith _b;};
    }] call CBA_fnc_addEventHandler;
};
// A change of pose that is blended in instead of cut ("make sure the animations flow seemlessly", 2026-11-27):
// [unit, state, blend]. switchMove's blend makes the unit pass from the pose it is in to the new one over a moment
// instead of appearing in it; where the unit is not local the command still shows the change. Measured in game
// 2026-11-28 (stand to kneel): plain switchMove 0 s; blend 0 -> 0.27 s, 0.05 -> 0.25 s, 0.2 -> 0.19 s, 0.5 -> 0.07 s,
// 1 and more -> at once.
if (isNil "ACME_poseMoveEH") then {
    ACME_poseMoveEH = ["ACME_poseMove", {
        // (_ifOther: only where he is shown in another one, for whoever joined meanwhile)
        params [["_unit", objNull, [objNull]], ["_state", "", [""]], ["_blend", -1, [0]], ["_ifOther", false, [false]]];
        if (isNull _unit || {_state == ""}) exitWith {};
        if (_ifOther && {(toLowerANSI animationState _unit) == toLowerANSI _state}) exitWith {};
        if (_blend < 0) then {_blend = missionNamespace getVariable ["ACME_pose_blend", 0.05];};
        _unit switchMove [_state, 0, _blend, false];
    }] call CBA_fnc_addEventHandler;
};
// He got up, or woke without having been treated: [unit, the move he gets up with], sent by his own machine once it
// plays that move. The others follow by themselves only from a pose with a way out, and ACM_LyingState and ACE's
// unconscious poses (each machine picks its own) have none: he went on lying there for everybody else, awake and on
// his feet (measured 2026-12-24: 15 s and more, until he walked). Each of them that still shows him so takes the same
// way out, and looks again once the move is over.
if (isNil "ACME_poseUpEH") then {
    ACME_poseUpEH = ["ACME_poseUp", {
        params [["_unit", objNull, [objNull]], ["_move", "", [""]]];
        if (isNull _unit || {_move == ""}) exitWith {};
        {
            _x params ["_wait", "_way"];
            [{
                params ["_unit", "_way"];
                if (isNull _unit || {local _unit} || {!alive _unit} || {!isNull objectParent _unit} || {!isNull attachedTo _unit}
                    || {_unit getVariable ["ACE_isUnconscious", false]} || {_unit getVariable ["ACM_core_Lying_State", false]}
                    || {!isNull (_unit getVariable ["acme_sked_litter", objNull])} || {_unit getVariable ["ACME_headElevated", false]}
                    || {(_unit getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]}
                    || {_unit getVariable ["ACM_airway_RecoveryPosition_State", false]}) exitWith {};
                private _shown = toLowerANSI animationState _unit;
                if (_shown in ["acm_lyingstate", "acme_obtundedback", "unconscious", "deadstate"]
                    || {(_shown find "ace_medical_engine_uncon_anim") == 0} || {(_shown find "acme_wake") == 0}) then {
                    _unit switchMove _way;
                };
            }, [_unit, _way], _wait] call CBA_fnc_waitAndExecute;
        } forEach [[0.2, _move], [3, "AmovPpneMstpSnonWnonDnon"]];
    }] call CBA_fnc_addEventHandler;
};
// The clip of a casualty coming round, for the machines that do not own him (fn_wakeAnimationTick.sqf). It runs once
// and goes back to the lying pose by its own link; anything else he is shown doing by now wins.
if (isNil "ACME_wakeShowEH") then {
    ACME_wakeShowEH = ["ACME_wakeShow", {
        params [["_unit", objNull, [objNull]], ["_move", "", [""]], ["_serial", -1, [0]]];
        if (isNull _unit || {local _unit} || {!alive _unit} || {!isNull objectParent _unit} || {!isNull attachedTo _unit}
            || {((toLowerANSI _move) find "acme_wake") != 0}
            || {_unit getVariable ["ACE_isUnconscious", false]}
            || {(_unit getVariable ["ACME_wakeVisualSerial", _serial]) > _serial}
            || {!isNull (_unit getVariable ["acme_sked_litter", objNull])}
            || {(_unit getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]}) exitWith {};
        private _shown = toLowerANSI animationState _unit;
        if (_shown in ["acm_lyingstate", "acme_obtundedback", "unconscious"]
            || {(_shown find "ace_medical_engine_uncon_anim") == 0}) then {
            _unit switchMove [_move, 0, 0.25, false];
        };
    }] call CBA_fnc_addEventHandler;
};
if (hasInterface && {isNil "ACME_poseLookPFH"}) then {
    ACME_poseLookPFH = [{call ACME_fnc_poseLookCam}, 0, []] call CBA_fnc_addPerFrameHandler;
};
if (hasInterface && {isNil "ACME_poseFreePFH"}) then {
    ACME_poseFreePFH = [{call ACME_fnc_poseFreeWatch}, 0, []] call CBA_fnc_addPerFrameHandler;
};
