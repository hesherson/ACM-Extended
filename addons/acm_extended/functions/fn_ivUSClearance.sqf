/* Dimensionless bevel clearance inside the actual moving lumen. Gauge
   changes the playable margin, never the diameter shown on the scan. */
params ["_tip","_vessels","_gauge"];
private _margin = switch (_gauge) do {
    case 14: {0.0080};
    case 16: {0.0058};
    case 18: {0.0036};
    default {0.0016};
};
private _error = 1e9;
{
    _x params ["_cx","_cy","_rx","_ry","_kind"];
    if (_kind == 0 && {_rx > 0} && {_ry > 0}) then {
        private _dx = ((_tip select 0)-_cx) / ((_rx-_margin) max (0.73*_rx));
        private _dy = ((_tip select 1)-_cy) / ((_ry-_margin) max (0.73*_ry));
        _error = _error min sqrt (_dx*_dx + _dy*_dy);
    };
} forEach _vessels;
_error
