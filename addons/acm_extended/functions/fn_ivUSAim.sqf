/* Score the current bevel against the same deformed walls drawn on the
   phone. Only the wheel commits a target, so the player can pass it and
   back out, or pivot from a fixed puncture to try another trajectory. */
params ["_d","_tip","_veins","_moving","_entry","_lock"];
_lock params ["","","_part","","_site"];
private _neck = _part == "ej";
private _gauge = uiNamespace getVariable ["ACME_IV_InsGauge",16];
// A free slot can accept a catheter in tissue. Keep its destination separate
// from flashback, which is true only while the bevel is inside a lumen.
private _route = ["limb","ej"] select _neck;
private _best = 1e9;
private _nearest = 1e9;
{
    private _error = [_tip,[_x],_gauge] call ACME_fnc_ivUSClearance;
    if (_error < _best) then {
        _best = _error;
    };
    if (_neck) then {
        // For a miss use the closest visible jugular, even after passing
        // through its far wall. A real lumen hit always takes precedence.
        private _distance = if (_error <= 1) then {_error - 1} else {
            ((_tip select 0) - (_x select 0))^2 + ((_tip select 1) - (_x select 1))^2
        };
        if (_distance < _nearest) then {
            _nearest = _distance;
            _route = ["ej","pij"] select (((_veins select _forEachIndex) param [6,6]) == 7);
        };
    };
} forEach _moving;
// Test the whole skin-to-tip segment, including the portion above the tip.
private _blocked = (_d getVariable ["ACME_IV_USRisk",[]]) findIf {
    _x params ["_cx","_cy","_rx","_ry","_kind"];
    _kind in [1,2,5,6] && {_rx > 0} && {_ry > 0} && {
        private _x0 = (_entry-_cx)/_rx;
        private _y0 = (0.04-_cy)/_ry;
        private _dx = ((_tip select 0)-_entry)/_rx;
        private _dy = ((_tip select 1)-0.04)/_ry;
        private _t = ((-(_x0*_dx+_y0*_dy) / ((_dx*_dx+_dy*_dy) max 0.00001)) max 0) min 1;
        (_x0+_t*_dx)^2 + (_y0+_t*_dy)^2 <= 1
    }
};
private _hint = "Steer tip   /   Scroll up to thread";
if (_blocked >= 0) then {
    _route = "";
    _hint = "Path blocked. Adjust tip.";
} else {
    private _p = uiNamespace getVariable ["ACME_IV_Patient",objNull];
    // Recheck the patient's actual slot when the tip enters and at the wheel.
    // A branch in the same scan shares its limb tier with the other veins.
    private _row = ["ej","body","leftarm","rightarm","leftleg","rightleg"] find _part;
    private _index = if (_neck) then {
        ["left","right","pij"] find ([_site,"pij"] select (_route == "pij"))
    } else {["upper","middle","lower"] find _site};
    private _placements = _p getVariable ["ACM_circulation_IV_Placement",[]];
    if (isNull _p || {_row < 0} || {_row == 1} || {_index < 0} || {((_placements param [_row,[]]) param [_index,0]) != 0}) then {
        _route = "";
        _hint = "Access already in use";
    };
};
private _choice = ["",_route] select (_best <= 1);
if (_choice != "") then {
    _hint = switch (_choice) do {
        case "ej": {"EJ   /   Scroll up to thread"};
        case "pij": {"Peripheral IJ   /   Scroll up"};
        case "limb": {"In vein   /   Scroll up to thread"};
    };
};
_d setVariable ["ACME_IV_USChoice",_choice];
_d setVariable ["ACME_IV_USAimText",_hint];
uiNamespace setVariable ["ACME_IV_InsHit",_choice != ""];
uiNamespace setVariable ["ACME_IV_StickAcc",_best min 1];
_route
