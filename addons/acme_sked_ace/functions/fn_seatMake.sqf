/*
 * B439: a seat point: an invisible logic unit (ACME_SeatPoint) fixed on something at a place and turned there, made on
 * this machine. What sits on it later is fixed on it at its middle and not turned at all.
 * (Why: attachTo leaves a thing unturned on what it is fixed on, so until B437 a litter was fixed and then turned. The
 * engine passes the attachment and the turn on to the other machines separately: where the turn came first, the
 * attachment undid it, and the litter was drawn a quarter or a half turn wrong until the next update, up to half a
 * second, and the owner's turn reached the others only now and then (measured on a dedicated server, B437b: a Talon
 * lowered into a carrier's clamps 0 or about 30 frames the wrong way round, Lift in Front a quarter turn for a few
 * frames). A seat is fixed and turned while nothing sits on it, and turned again twice a little later, 90 degrees off and
 * back, so that the turn is sent once more after the attachment is surely there (an unchanged or a very small turn is
 * not sent at all, B437b). Nothing is sent per frame.)
 * Arguments: 0: what it is fixed on, 1: its place there (that thing's axes), 2: its direction, 3: its up (that thing's
 * axes), 4: memory point <STRING> (default: ""), 5: kind: "cart" (lives as long as the carrier) or "front" (removed once
 * nothing sits on it) <STRING> (default: "front").
 * Returns: the seat, or objNull.
 */
params ["_parent", "_offset", "_dir", "_up", ["_point", ""], ["_kind", "front"]];
if (isNull _parent) exitWith {objNull};
if (isNull (missionNamespace getVariable ["acme_seat_group", grpNull])) then {acme_seat_group = createGroup [sideLogic, true];};
private _seat = acme_seat_group createUnit ["ACME_SeatPoint", ASLToAGL (getPosASL _parent), [], 0, "CAN_COLLIDE"];
if (isNull _seat) exitWith {objNull};
_seat setVariable ["acme_seat_kind", _kind, true];
// (when, here: fn_glide.sqf waits a second before a thing goes onto a seat made just now)
_seat setVariable ["acme_seat_made", diag_tickTime];
if (_point isEqualTo "") then {_seat attachTo [_parent, _offset];} else {_seat attachTo [_parent, _offset, _point];};
_seat setVectorDirAndUp [_dir, _up];
// (B440: a player who joins later is not told the turn at all: he drew a Talon docked on the carrier the wrong way
// round for his first four seconds, measured on a dedicated server, B439. Kept on the seat for him: XEH_postInit.sqf
// holds it so while he joins, as for a thing turned on what it hangs on, fn_attachHeading.sqf)
_seat setVariable ["acme_attach_heading", [_parent, _dir, _up], true];
// (the server keeps a list, and removes a seat whose thing is gone or, for Lift in Front, that nobody sits on any more:
// XEH_postInit.sqf)
["acme_seat_made", [_seat]] call CBA_fnc_serverEvent;
private _turn = {
    params ["_seat", "_dir", "_up", "_off"];
    // (never while something sits on it: that would turn it too)
    if (isNull _seat || {!local _seat} || {(attachedObjects _seat) isNotEqualTo []}) exitWith {};
    _seat setVectorDirAndUp [[_dir, _up vectorCrossProduct _dir] select _off, _up];
};
[_turn, [_seat, _dir, _up, true], 0.15] call CBA_fnc_waitAndExecute;
[_turn, [_seat, _dir, _up, false], 0.3] call CBA_fnc_waitAndExecute;
_seat
