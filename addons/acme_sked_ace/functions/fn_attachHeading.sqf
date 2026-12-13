/*
 * Server: tell every machine how a thing that hangs on something is turned on it (Lift in Front, a litter docked on
 * the wheeled carrier). Its owner turns it (applyLocal, carrierHeading), but the engine does not reliably pass that
 * turn on while what it hangs on stands still: measured on a dedicated server 2026-12-11, a lifted SKED stood
 * turned a quarter wrong for another player for two seconds, until the rescuer turned. Sent at once and again
 * after half a second and a second and a half (an event can arrive before the attachment does), and kept for
 * players who join later while it still hangs there.
 * Arguments: 0: the thing, 1: what it hangs on, 2: its direction in that thing's axes (level).
 */
params ["_object", "_parent", "_dir"];
if (isNull _object || {isNull _parent}) exitWith {};
// (kept on the thing too: a player who joins later is not told the events, XEH_postInit.sqf turns it for him)
_object setVariable ["acme_attach_heading", [_parent, _dir], true];
private _send = {
    params ["_object", "_parent", "_dir"];
    if (isNull _object || {(attachedTo _object) isNotEqualTo _parent}) exitWith {};
    private _jip = ["acme_attach_heading", [_object, _parent, _dir], "acme_attach_heading_" + netId _object] call CBA_fnc_globalEventJIP;
    [_jip, _object] call CBA_fnc_removeGlobalEventJIP;
};
[_object, _parent, _dir] call _send;
[_send, [_object, _parent, _dir], 0.5] call CBA_fnc_waitAndExecute;
[_send, [_object, _parent, _dir], 1.5] call CBA_fnc_waitAndExecute;
