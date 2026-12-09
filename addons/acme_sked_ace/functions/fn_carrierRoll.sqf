/*
 * On the machine of whoever wheels the carrier, every frame of the drag (fn_dragLocal.sqf): its wheels turn with
 * the way it rolls ("the wheels need to move", 2026-12-07).
 * The way rolled along the carrier's own length is counted in whole turns of a wheel (0.254 m tyre: 1.596 m a
 * turn); model.cfg loops the "travel" source, so the count is never wrapped here. What is sent is limited to five
 * times a second: each time the turn it will have reached a fifth of a second on, at the speed that gets it there
 * just then (WheelCarrier.hpp: animPeriod 1, so speed is turns a second), so between two the wheels turn evenly
 * on every machine. (Until B420 the server set the phase every frame, at once, and moved the carrier itself.)
 * Arguments: 0: carrier.
 */
params ["_cart"];
if (isNull _cart) exitWith {};
private _at = getPosWorldVisual _cart;
private _wheel = _cart getVariable ["acme_cartWheel", []];
if (_wheel isEqualTo []) then {
    _wheel = [_at, _cart animationSourcePhase "travel", 0, diag_tickTime, 0];
    _cart setVariable ["acme_cartWheel", _wheel];
};
_wheel params ["_last", "_turns", "_rate", "_then", "_sendAt", ["_since", -1]];
private _dt = ((diag_tickTime - _then) max 0.001) min 0.2;
private _forward = vectorDirVisual _cart;
_forward set [2, 0];
_forward = vectorNormalized _forward;
// (a jump of more than a metre in one frame is a set down or a teleport, not rolling)
private _move = _at vectorDiff _last;
_move set [2, 0];
// model.cfg turns the wheels the other way to the carrier's +Y, so the count is negated (measured in the B421 video, 2026-12-07:
// rolled screen-right, the wheels turned counter-clockwise).
private _step = if (vectorMagnitude _move > 1) then {0} else {-((_move vectorDotProduct _forward) / 1.596)};
_turns = _turns + _step;
private _speed = _step / _dt;
// how far ahead (seconds) the goal sent is set
private _ahead = 0.2;
if (abs _rate < 0.05 && {abs _speed >= 0.05}) then {
    // starting: take this frame's speed as it is (no smoothing), send at once, and every frame for the first 0.3 s
    _rate = _speed; _sendAt = 0; _since = diag_tickTime;
} else {
    // slowing fast: no look-ahead, and send at once, so the wheels do not run on past where it stops
    if (abs _speed < 0.5 * abs _rate) then {_ahead = 0; _sendAt = 0};
    // turns a second, smoothed over about a sixth of a second
    _rate = _rate + (_speed - _rate) * ((_dt * 6) min 1);
};
// stopped (or nearly): no look-ahead, and send at once so the wheels stop where it stopped
if (abs _speed < 0.05) then {if (abs _rate > 0.05) then {_sendAt = 0}; _rate = 0; _ahead = 0; _since = -1};
if (_since >= 0 && {diag_tickTime - _since < 0.3}) then {_sendAt = 0};
if (diag_tickTime >= _sendAt) then {
    _sendAt = diag_tickTime + 0.2;
    private _goal = _turns + _rate * _ahead;
    private _shown = _cart animationSourcePhase "travel";
    if (abs (_goal - _shown) > 0.004) then {
        _cart animateSource ["travel", _goal, ((abs (_goal - _shown)) / 0.2) max 0.05 min 8];
    };
};
_cart setVariable ["acme_cartWheel", [_at, _turns, _rate, diag_tickTime, _sendAt, _since]];
