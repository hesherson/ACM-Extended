/* Resolve the branch at skin entry only. Where two lumens cross the
   centerline, favor the one closest to the probe axis. */
params ["_veins"];
private _index = -1;
private _best = 1;
{
    _x params ["_cx","_cy","_rx","_ry","_kind"];
    private _distance = abs (_cx - 0.5);
    if (_kind == 0 && {_rx > 0} && {_ry > 0} && {_cy > 0} && {_cy < 1}
        && {_distance <= _rx} && {_distance < _best}) then {
        _index = _forEachIndex;
        _best = _distance;
    };
} forEach _veins;
_index
