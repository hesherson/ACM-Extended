/* B217 fixed ground park, shared by manual custody and chest workspaces.
 * Anatomical left is projected from the shoulder selections, not the observer/camera or world X axis.
 * Capture this target once on the prop; later rolling must not drag the carrier around the casualty.
 * Returns [positionATL, vectorDir, vectorUp].
 */
params ["_patient"];
private _pel = _patient modelToWorldVisual (_patient selectionPosition "pelvis");
private _head = _patient modelToWorldVisual (_patient selectionPosition "head");
private _axis = [(_head select 0) - (_pel select 0), (_head select 1) - (_pel select 1), 0];
if (vectorMagnitude _axis < 0.05) then {_axis = [sin getDir _patient, cos getDir _patient, 0];};
_axis = vectorNormalized _axis;
private _leftShoulder = _patient modelToWorldVisual (_patient selectionPosition "leftshoulder");
private _rightShoulder = _patient modelToWorldVisual (_patient selectionPosition "rightshoulder");
private _left = [(_leftShoulder select 0) - (_rightShoulder select 0), (_leftShoulder select 1) - (_rightShoulder select 1), 0];
// Supported supine fallback when a model supplies no usable shoulder separation.
if (vectorMagnitude _left < 0.05) then {_left = [-(_axis select 1), _axis select 0, 0];};
_left = vectorNormalized _left;
private _gap = missionNamespace getVariable ["ACME_headElev_propGroundGap", 0.45];
private _side = 0.75;
private _pos = (_head vectorAdd (_axis vectorMultiply _gap)) vectorAdd (_left vectorMultiply _side);
_pos set [2, 0.02];
private _normal = surfaceNormal [_pos select 0, _pos select 1];
// B441: on the floor he lies on, not on the terrain under it. A casualty set down inside a building or on a raised
// floor otherwise had his carrier parked under the floor, out of sight.
private _base = getPosASL _patient;
private _hit = lineIntersectsSurfaces [
    [_pos select 0, _pos select 1, (_base select 2) + 0.6],
    [_pos select 0, _pos select 1, (_base select 2) - 2],
    _patient, _patient getVariable ["ACME_chestAccess_vestProp", objNull], true, 1, "GEOM", "FIRE"
];
if (_hit isNotEqualTo []) then {
    (_hit select 0) params ["_hitASL", "_hitNormal"];
    private _atl = ASLToATL _hitASL;
    if ((_atl select 2) > 0.05) then {
        _pos set [2, (_atl select 2) + 0.02];
        _normal = _hitNormal;
    };
};
[_pos, _axis, _normal]
