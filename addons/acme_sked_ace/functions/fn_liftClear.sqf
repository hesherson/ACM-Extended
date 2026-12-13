/*
 * How far a litter has to be lifted at the place where it is laid down so that nothing solid under it stands
 * through it: up to 0.4 m.
 * (A litter is laid on the walk surface, the terrain or a building's ROADWAY shape. What is solid there can stand
 * higher: measured 2026-12-10 in a barn with bedding on its floor, the solid shape of the heaps reaches 0.2 m past
 * their walk surface. A SKED that was let go at a clear place beside a heap lay in it, and was thrown 1.6 m up and
 * onto its back.)
 * Looked for under its outline (its bounding box without its drag strap; its sides at 0.7 of the box's width, as
 * in fn_srvSetDown.sqf), in the GEOM and the PHYSX shapes of what is there. Men and what hangs on something are not
 * counted, nor is anything upright (that is a wall: fn_clearSpot.sqf).
 *
 * Arguments: 0: litter, 1: where it is laid <ARRAY: position world>, 2: its direction and 3: its up there <ARRAY>,
 *   4: how far its middle is over its underside <NUMBER>.
 * Return: how far to lift it <NUMBER: 0 to 0.4>.
 * Example: [_litter, _at, _dir, _up, 0.05] call acme_sked_fnc_liftClear
 */
params ["_litter", "_at", "_dir", "_up", "_rise"];
if (isNull _litter) exitWith {0};
(0 boundingBoxReal _litter) params ["_low", "_top"];
private _y0 = _low select 1;
private _y1 = _top select 1;
private _root = getArray (configOf _litter >> "acmeTowRoot");
if (count _root == 3 && {getNumber (configOf _litter >> "acmeDragStrap") > 0}) then {_y1 = _y1 min ((_root select 1) + 0.05);};
private _side = _dir vectorCrossProduct _up;
private _base = _at vectorDiff (_up vectorMultiply _rise);
private _lift = 0;
{
    private _px = _x;
    {
        private _under = (_base vectorAdd (_side vectorMultiply _px)) vectorAdd (_dir vectorMultiply (_y0 + (_y1 - _y0) * _x));
        {
            {
                private _thing = _x select 2;
                if (!isNull _thing && {isNull attachedTo _thing} && {!(_thing isKindOf "CAManBase")} && {((_x select 1) select 2) > 0.5}) exitWith {
                    _lift = _lift max (((_x select 0) select 2) - (_under select 2));
                };
            } forEach (lineIntersectsSurfaces [_under vectorAdd [0, 0, 0.4], _under vectorAdd [0, 0, 0.01], _litter, objNull, true, -1, _x, "NONE"]);
        } forEach ["GEOM", "PHYSX"];
    } forEach [0, 0.25, 0.5, 0.75, 1];
} forEach [((_low select 0) + (_top select 0)) / 2, (_low select 0) * 0.7, (_top select 0) * 0.7];
_lift
