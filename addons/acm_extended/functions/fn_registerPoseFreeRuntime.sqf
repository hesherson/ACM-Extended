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
if (hasInterface && {isNil "ACME_poseFreePFH"}) then {
    ACME_poseFreePFH = [{call ACME_fnc_poseFreeWatch}, 0, []] call CBA_fnc_addPerFrameHandler;
};
