// Reconstruct the visual deficit from the last oxygen-assisted breath on any observer.
params ["_breath", "_now"];
if (_breath isEqualTo []) exitWith {0};
_breath params ["_start", "_initial"];
private _elapsed = (_now - _start) max 0;
private _drawTime = 0.8;
private _draw = 0.08 * (0.5 - 0.5 * cos (180 * ((_elapsed / _drawTime) min 1)));
private _peak = (_initial + _draw) min 0.42;
(_peak - 0.018 * ((_elapsed - _drawTime) max 0)) max 0
