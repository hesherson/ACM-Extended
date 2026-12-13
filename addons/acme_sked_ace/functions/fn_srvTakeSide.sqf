/*
 * Server: he takes hold of a long side of a SKED (fn_canSideLift.sqf). He holds it on his own until a second person
 * takes the other side; then the two of them lift it together, and the one who took hold first leads: the SKED is
 * carried at his side and the other walks along on the far side (fn_srvLift.sqf, fn_bearerLocal.sqf). Either of them
 * letting go sets it down (fn_srvLetGo.sqf). The handle slots stand for the sides: 0 its left, 1 its right.
 */
params ["_unit", "_litter", "_side"];
if (!isServer || {isNull _litter} || {!(_side in [0, 1])} || {!([_unit, _litter, _side] call acme_sked_fnc_canSideLift)}) exitWith {};
private _bearers = +(_litter getVariable ["acme_sked_bearers", [objNull, objNull, objNull, objNull]]);
_bearers set [_side, _unit];
_litter setVariable ["acme_sked_side", true, true];
_litter setVariable ["acme_sked_bearers", _bearers, true];
_unit setVariable ["acme_sked_bearing", _litter, true];
["side claimed", _litter, _unit, [_side]] call acme_sked_fnc_traceTransport;
[_litter, false, _litter getVariable ["ace_dragging_dragPosition", [0, 1.5, 0]],
    _litter getVariable ["ace_dragging_dragDirection", 0], false, true] call ace_dragging_fnc_setDraggable;
[_unit, "bearerLocal", [_unit, _litter, "side", _side]] call acme_sked_fnc_sendLocal;
private _other = _bearers select (1 - _side);
if (!isNull _other) then {
    // (a moment, for his own machine to have put him at his side: fn_bearerLocal.sqf)
    [{
        params ["_lead", "_litter", "_unit"];
        private _held = (_litter getVariable ["acme_sked_bearers", []]) select [0, 2];
        if (_lead in _held && {_unit in _held} && {!(_litter getVariable ["acme_sked_lifted", false])}) then {
            [_lead, _litter] call acme_sked_fnc_srvLift;
        };
    }, [_other, _litter, _unit], 0.4] call CBA_fnc_waitAndExecute;
};
