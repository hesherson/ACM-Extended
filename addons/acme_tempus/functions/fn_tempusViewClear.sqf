/* B452: nothing stands between the eye and a monitor in its close-up window. (this machine only)
 * The window's camera looks at the monitor's front from straight ahead, and the live screen is a control drawn over
 * the picture. With the monitor on a litter beside the casualty, his thigh stood between the camera and the monitor:
 * the leg filled the lower half of the window and the screen was drawn over it (handbook pictures of B451).
 *   ["clear", camera, points of the monitor's front (ASL), monitor]
 *       a man between the camera and those points is hidden on this machine until the window closes, and so is a
 *       thing that hangs on a man. Never the monitor or what the monitor itself hangs on. Returns how many it hid.
 *   ["restore"]
 *       shows them again. Only what this function hid: a thing that was hidden before stays hidden.
 * Nothing is sent: hideObject works on this machine alone, the others see everybody as before.
 * Cost: one ray per point (5), once a second while the window is open. */
params [["_op", "", [""]], ["_cam", objNull, [objNull]], ["_points", [], [[]]], ["_device", objNull, [objNull]]];
if (!hasInterface) exitWith {0};
private _hidden = missionNamespace getVariable ["ACME_tempusViewHidden", []];
if (_op == "restore") exitWith {
    {if (!isNull _x) then {_x hideObject false;};} forEach _hidden;
    ACME_tempusViewHidden = [];
    0
};
if (_op != "clear" || {isNull _cam} || {isNull _device}) exitWith {0};
// what the monitor hangs on (its mount, the litter, a carrier, a vehicle) is never hidden
private _keep = [_device, _cam];
private _link = _device;
for "_i" from 1 to 8 do {
    _link = attachedTo _link;
    if (isNull _link) exitWith {};
    _keep pushBack _link;
};
private _from = getPosASL _cam;
private _count = 0;
{
    {
        {
            private _thing = _x;
            if (!isNull _thing && {!(_thing in _keep)} && {!(_thing in _hidden)} && {!isObjectHidden _thing}) then {
                // a man, or a thing that hangs on a man
                private _onMan = _thing isKindOf "CAManBase";
                private _top = _thing;
                for "_i" from 1 to 8 do {
                    if (_onMan) exitWith {};
                    _top = attachedTo _top;
                    if (isNull _top || {_top in _keep}) exitWith {};
                    _onMan = _top isKindOf "CAManBase";
                };
                if (_onMan) then {
                    _thing hideObject true;
                    _hidden pushBack _thing;
                    _count = _count + 1;
                };
            };
        } forEach [_x select 2, _x select 3];
    } forEach (lineIntersectsSurfaces [_from, _x, _device, _cam, true, 6, "FIRE", "VIEW"]);
} forEach _points;
ACME_tempusViewHidden = _hidden;
_count
