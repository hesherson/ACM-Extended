// Sample only surfaces below the board. A bunk overhead must never capture it.
// Returns [height, normal, what it is: objNull for the terrain].
params ["_xy","_ceiling","_litter","_rescuer"];
private _point = _xy select [0,2];
private _z = (getTerrainHeightASL _point) max -0.6;
private _normal = surfaceNormal _point;
private _on = objNull;
private _from = _point + [_ceiling + 0.08];
private _to = _point + [_z - 0.1];
if ((_from select 2) > (_to select 2)) then {
    {
        private _hits = lineIntersectsSurfaces [_from,_to,_litter,_rescuer,true,-1,_x,"NONE"];
        {
            _x params ["_pos","_up","_object","_parent"];
            if ((_up select 2) >= 0.65 && {(_pos select 2) > _z}
                && {!(_object isKindOf "CAManBase")} && {!(_parent isKindOf "CAManBase")}
                // (nor what hangs on it, or on what hangs on it: the straps of a Talon docked on a wheeled carrier, which
                // sits on the carrier's seat point, B439: fn_ridesOn.sqf)
                && {isNull _object || {!([_object, _litter] call acme_sked_fnc_ridesOn)}}
                && {_object isNotEqualTo ([_litter] call acme_sked_fnc_holder)}) exitWith {
                _z = _pos select 2;
                _normal = _up;
                _on = _object;
            };
        } forEach _hits;
    } forEach ["GEOM","ROADWAY"];
};
[_z,_normal,_on]
