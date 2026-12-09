/* Cached decoration only. No patient, inventory, selection or treatment work; uses the existing UI worker. */
params ["_display"];
if (isNull _display || {!isNull (findDisplay 86200)} || {!isNull (findDisplay 84000)}) exitWith {};
private _now = diag_tickTime;
private _fresh = _now - (_display getVariable ["ACME_txVisualRefresh",-10]) <= 0.75;
{
    _x params ["_idc","_width","_height"];
    private _group = _display displayCtrl _idc;
    private _mask = _group controlsGroupCtrl 40;
    if (!_fresh) then {[_mask,"show",false] call ACME_fnc_transfusionUiSet;} else {
        if (ctrlShown _group && {ctrlShown _mask}) then {
            // One spare motif covers the edge throughout the phase. The mask clips at the real fill endpoint.
            private _tile = _width / 31;
            private _offset = (((_now / 0.8) mod 1) - 1) * _tile;
            [(_mask controlsGroupCtrl 41),"position",[_offset,0,_tile * 32,_height]] call ACME_fnc_transfusionUiSet;
        };
    };
} forEach (_display getVariable ["ACME_txVisualCards",[]]);
