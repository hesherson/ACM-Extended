/*
 * Where the rescuer is local, every frame while he drags or carries one-handed: the hold that belongs to the weapon
 * he has in hand and to what his body is doing with it (fn_dragGripPose.sqf). Looked at every frame, so the rifle
 * hold, which places the rifle itself, is let go in the frame a change of weapons begins and is taken again only
 * when the rifle is back in his hands; a change of the hold is shown here at once and sent to the others. The same
 * hold is sent again at most five times a second (after a reload or a throw, whose own gestures are left to finish).
 * Arguments: 0: rescuer.
 */
params ["_unit"];
private _want = [_unit] call acme_sked_fnc_dragGripPose;
private _current = toLowerANSI gestureState _unit;
if (_current == toLowerANSI _want) exitWith {};
if ((["reload","switchweapon","throw"] findIf {_current find _x >= 0}) >= 0) exitWith {};
(_unit getVariable ["acme_drag_gripSent", ["", 0]]) params ["_sent", "_until"];
if (_want == _sent && {diag_tickTime < _until}) exitWith {};
_unit setVariable ["acme_drag_gripSent", [_want, diag_tickTime + 0.2]];
["acme_drag_poseOnly",[_unit,_want]] call CBA_fnc_globalEvent;
