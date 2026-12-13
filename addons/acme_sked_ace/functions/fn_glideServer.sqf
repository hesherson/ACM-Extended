/*
 * B442: a lift or set down glide (fn_glide.sqf), run on the server. Until now the server asked the rescuer's machine to
 * run it, and that machine made the glide's helper logic (ACME_GlideCarrier, and for Lift in Front a seat point,
 * ACME_SeatPoint) and set a public variable on the litter. A player's machine that makes an object of a class the server
 * does not know can be kicked by BattlEye ("BattlEye kicking players when lifting talon II on either side", player report
 * on a dedicated server, v1.4.1 B433). The server owns the litters and makes these logics itself now, so a lift sends
 * nothing from the player's machine. The logic is still set in the world every frame where it is local (here), and the
 * engine passes its place on to every player by itself, as before.
 * Arguments: 0: the rescuer, 1: the thing, 2: where it ends (fn_glide.sqf), 3: seconds <NUMBER> (default: 0.45),
 * 4: the casualty on it <OBJECT> (default: objNull), 5: it ends on a seat point turned on him (Lift in Front) <BOOL>
 * (default: false), 6: run at the end instead of fixing or setting it down (fn_glide.sqf) <CODE> (default: {}).
 * Returns: true if it glides.
 */
params ["_unit", "_object", "_end", ["_time", 0.45], ["_patient", objNull], ["_seat", false], ["_done", {}]];
if (!isServer || {isNull _object}) exitWith {false};
// (the casualty is on the litter before it moves: fn_srvSetDown.sqf, fn_frontRelease.sqf put him there)
private _wait = if (isNull _patient) then {{true}} else {
    compile format ["(attachedTo (objectFromNetId '%1')) isEqualTo _this", netId _patient]
};
private _ok = [_object, _end, _time, _wait, objNull, _done, false, _seat] call acme_sked_fnc_glide;
if (!_ok && {_done isEqualTo {}}) then {
    // (it cannot glide: as before B437, at once)
    if ((_end select 0) == "attach") then {
        _end params ["", "_parent", "_offset", "_dir", "_up"];
        _object attachTo [_parent, _offset];
        _object setVectorDirAndUp [_dir, _up];
        ["acme_glide_turn", [_object, _parent, _dir, _up]] call CBA_fnc_globalEvent;
    } else {
        _end params ["", "_at", "_dir", "_up"];
        detach _object;
        ["acme_drag_setDown", [_object, _at, _dir, _up], _object] call CBA_fnc_targetEvent;
    };
};
_ok
