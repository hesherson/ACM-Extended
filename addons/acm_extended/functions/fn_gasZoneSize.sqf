/* The size of a gas zone with a real height (B452).
 * [[a, b, angle, isRectangle, height], how far above the zone's middle it was made (0)] -> the same list, complete.
 * A zone that came without a height (-1, or none)
 * reached to any height, so an aircraft high above it was inside as well. It is now as high as it is wide: its
 * larger radius, and never lower than the 2.5 m of a grenade's cloud. The height counts up and down from the
 * middle of the zone, which lies on the thing the zone is fixed to, or else on the ground. A zone that is not fixed
 * to anything and was made on a roof, an upper floor or a deck has its middle on the ground below: the second value
 * is how far below, and is added, so that the zone reaches the place it was made at and as far above it.
 * A mission that wants the endless zone back sets ACME_cbrn_zoneHeightPerRadius = 0; 2 makes zones twice as high. */
params [["_size", [], [[]]], ["_lift", 0, [0]]];
// (a short list is filled up with the size of a grenade's cloud and no height)
private _full = _size + ([5, 5, 0, false, -1] select [(count _size) min 5, 5]);
_full params ["_a", "_b", "_angle", "_rectangle", "_height"];
_a = abs _a;
_b = abs _b;
if (_height < 0) then {
    private _perRadius = missionNamespace getVariable ["ACME_cbrn_zoneHeightPerRadius", 1];
    if (_perRadius > 0) then {_height = (((_a max _b) * _perRadius) max 2.5) + (_lift max 0);};
};
[_a, _b, _angle, _rectangle, _height]
