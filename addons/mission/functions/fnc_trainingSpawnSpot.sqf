#include "..\script_component.hpp"
// Return an ASL position or [] if the nearby floor has no room for a casualty.
params ["_location", ["_batch", []]];
private _origin = getPosASL _location;
private _heading = getDir _location;
private _people = nearestObjects [ASLToATL _origin, ["CAManBase"], 14] + _batch;
private _right = [cos _heading, -sin _heading, 0];
private _forward = [sin _heading, cos _heading, 0];
private _spot = [];
for "_ring" from 0 to 4 do {
    private _points = 1 max (6 * _ring);
    for "_i" from 0 to (_points - 1) do {
        private _angle = _heading + 360 * _i / _points;
        private _pos = _origin vectorAdd ([sin _angle, cos _angle, 0] vectorMultiply (2.35 * _ring));
        // Search only on the marker's floor. Keep offsets on slopes and raised decks.
        private _ground = getTerrainHeightASL _pos;
        private _hit = lineIntersectsSurfaces [_pos vectorAdd [0,0,0.55], _pos vectorAdd [0,0,-0.65], objNull, objNull, true, 1, "GEOM", "NONE"];
        if (_hit isNotEqualTo []) then {_ground = ((_hit select 0) select 0) select 2;};
        if (abs (_ground - (_origin select 2)) < 0.6) then {
            if (_ring != 0) then {_pos set [2,_ground];};
            private _occupied = _people findIf {!isNull _x && {abs (((getPosASL _x) select 2) - (_pos select 2)) < 1.8} && {_x distance2D _pos < 2.3}};
            if (_occupied == -1 && {!surfaceIsWater _pos || {_hit isNotEqualTo []}}) then {
                private _clear = true;
                {
                    private _mid = (_pos vectorAdd (_right vectorMultiply _x)) vectorAdd [0,0,0.24];
                    private _length = _forward vectorMultiply 1.05;
                    if (lineIntersects [_mid vectorDiff _length, _mid vectorAdd _length, _location]
                        || {lineIntersects [_mid, _mid vectorAdd [0,0,1.55], _location]}) exitWith {_clear = false;};
                } forEach [-0.38,0,0.38];
                if (_clear) then {_spot = _pos;};
            };
        };
        if (_spot isNotEqualTo []) exitWith {};
    };
    if (_spot isNotEqualTo []) exitWith {};
};
_spot
