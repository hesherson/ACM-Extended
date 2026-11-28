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
        params [["_unit", objNull, [objNull]], ["_state", "", [""]], ["_blend", -1, [0]]];
        if (isNull _unit || {_state == ""}) exitWith {};
        if (_blend < 0) then {_blend = missionNamespace getVariable ["ACME_pose_blend", 0.05];};
        _unit switchMove [_state, 0, _blend, false];
    }] call CBA_fnc_addEventHandler;
};
if (hasInterface && {isNil "ACME_poseLookPFH"}) then {
    ACME_poseLookPFH = [{call ACME_fnc_poseLookCam}, 0, []] call CBA_fnc_addPerFrameHandler;
};
if (hasInterface && {isNil "ACME_poseFreePFH"}) then {
    ACME_poseFreePFH = [{call ACME_fnc_poseFreeWatch}, 0, []] call CBA_fnc_addPerFrameHandler;
};
