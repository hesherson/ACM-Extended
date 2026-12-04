// Solve a damped pendulum about the clip. The bag is kinematic, so the rope solver cannot launch it.
params ["_clip","_bag","_model"];
private _scale = switch (_model) do {
    case "ACME_PropofolBottle";
    case "ACME_IVBagObject_250": {2/3};
    case "ACME_IVBagObject_1000": {4/3};
    default {1};
};
// At Y = -15 mm the lower steel bar runs from Z = -43.097 to -33.839 mm.
// Its upper surface carries the bag. Centre the bar in the existing sealed film
// (108.109..128.028 mm above the inverted 500 mL origin). Only the bag scales.
private _pivot = ACME_ivRigClipOffset vectorAdd [0,-0.015,-0.033839];
private _radius = 0.118069 * _scale + 0.004629;
if (_model == "ACME_PropofolBottle") then {_radius = 0.0684;}; // Inner crown of the deployed plastic bail, measured from the bottle origin.
private _rest = _pivot vectorDiff [0,0,_radius];
[_clip,_bag,_rest,[0,0,-1],!hasInterface] call ACME_ivRigSeat;
if (!hasInterface) exitWith {};
[{
    params ["_state","_pfh"];
    _state params ["_clip","_bag","_pivot","_angle","_speed","_last","_radius","_rest","_scale"];
    if (isNull _clip || {isNull _bag} || {attachedTo _bag isNotEqualTo _clip}) exitWith {[_pfh] call CBA_fnc_removePerFrameHandler;};
    private _dt = (diag_tickTime - _last) min 0.04 max 0;
    _speed = _speed + (-9.81 / _radius * sin _angle * 57.2958 - 3.8 * _speed) * _dt;
    private _next = (_angle + _speed * _dt) max -8 min 8;
    private _up = [sin _next,0,-cos _next];
    private _displace = _pivot vectorAdd (_up vectorMultiply _radius);
    private _right = [0,1,0] vectorCrossProduct _up;
    private _halfHeight = _up vectorMultiply (0.149073 * _scale);
    private _clear = true;
    {
        private _edge = _right vectorMultiply (_x * _scale);
        private _top = _clip modelToWorldVisualWorld (_displace vectorAdd _edge vectorDiff _halfHeight);
        private _bottom = _clip modelToWorldVisualWorld (_displace vectorAdd _edge vectorAdd _halfHeight);
        if (lineIntersects [_top,_bottom,_clip,_bag] || {terrainIntersectASL [_top,_bottom]}) exitWith {_clear = false;};
    } forEach [-0.075,0,0.075];
    if (!_clear || {abs _next < 0.08 && {abs _speed < 0.5}}) exitWith {
        [_clip,_bag,_rest,[0,0,-1],true] call ACME_ivRigSeat;
        [_pfh] call CBA_fnc_removePerFrameHandler;
    };
    [_clip,_bag,_displace,_up] call ACME_ivRigSeat;
    _state set [3,_next]; _state set [4,_speed]; _state set [5,diag_tickTime];
},0.025,[_clip,_bag,_pivot,0,30,diag_tickTime - 0.025,_radius,_rest,_scale]] call CBA_fnc_addPerFrameHandler;

