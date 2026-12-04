// The server records one trajectory per release. Only the rescuer sends the
// last rendered sleeve pose/velocity. Watchdog releases use the rescuer pose.
params ["_body","_medic",["_drop",[]]];
if (getNumber (configOf _body >> "acmeDragStrap") <= 0 || {isNull _medic}
    || {([] call acme_sked_fnc_dragStrapClass) == ""}) exitWith {};
private _root = getArray (configOf _body >> "acmeTowRoot");
private _middle = _body modelToWorldVisualWorld _root;
private _vector = {_this isEqualType [] && {_this isEqualTypeParams [0,0,0]} && {count _this == 3} && {(_this findIf {!finite _x}) < 0}};
if !(count _drop == 4 && {(_drop select 0) call _vector} && {(_drop select 1) call _vector}
    && {(_drop select 2) call _vector} && {(_drop select 3) isEqualType 0} && {finite (_drop select 3)}
    && {(_drop select 0) distance _middle <= 2.6} && {abs (vectorMagnitude (_drop select 1)-1) < 0.1}) then {
    _drop = ([_medic] call acme_sked_fnc_dragHand) + [velocity _medic,serverTime];
};
_drop params ["_hand","_axis","_velocity","_time"];
if (_middle distance _hand > 2.6) exitWith {};
private _roots = [-0.08,0.08] apply {_body modelToWorldVisualWorld (_root vectorAdd [_x,0,0])};
private _right = (vectorDirVisual _body) vectorCrossProduct (vectorUpVisual _body);
if (_axis vectorDotProduct _right < 0) then {_axis = _axis vectorMultiply -1;};
private _length = (getNumber (configOf _body >> "acmeDragStrap")) max (_root distance (getArray (configOf _body >> "acmeTowRest")));
private _floorAt = {
    params ["_pt"];
    [_pt,(_middle select 2)+0.28+0.35*(_pt distance2D _middle),_body,_medic] call acme_sked_fnc_dragSupport
};
private _path = [_roots,_hand,_axis,_velocity,_length,_floorAt] call acme_sked_fnc_towTrajectory;
_path = _path apply {_body worldToModelVisual (ASLToAGL _x)};
_time = _time max (serverTime-1.5) min serverTime;
_body setVariable ["acme_sked_towDrop",[_path select (count _path-1),_body vectorWorldToModelVisual _axis,_time,_path],true];
