// ACME torso zones (dev only): the casualty's chest frame, the same one the eFAST probe moves on.
//   [unit] call ACME_fnc_tzFrame -> [origin (spine3), right, up, normal] in world (ASL) axes, or [] if the model
//   has no usable bones. right = left shoulder -> right shoulder, up = pelvis -> neck, normal = up x right (out of
//   the chest).
params [["_u", objNull, [objNull]]];
if (isNull _u) exitWith {[]};
private _bone = {
    params ["_u", "_n"];
    private _p = _u selectionPosition _n;
    if (_p isEqualTo [0, 0, 0]) then {_p = _u selectionPosition [_n, "Memory"];};
    if (_p isEqualTo [0, 0, 0]) then {_p = _u selectionPosition [_n, "FireGeometry", "AveragePoint"];};
    _u modelToWorldVisualWorld _p
};
private _pel = [_u, "pelvis"] call _bone;
private _nek = [_u, "neck"] call _bone;
private _up = _nek vectorDiff _pel;
if (vectorMagnitude _up < 0.1) exitWith {[]};
_up = vectorNormalized _up;
private _r = ([_u, "rightshoulder"] call _bone) vectorDiff ([_u, "leftshoulder"] call _bone);
_r = _r vectorDiff (_up vectorMultiply (_r vectorDotProduct _up));
if (vectorMagnitude _r < 0.05) exitWith {[]};
_r = vectorNormalized _r;
[[_u, "spine3"] call _bone, _r, _up, _up vectorCrossProduct _r]
