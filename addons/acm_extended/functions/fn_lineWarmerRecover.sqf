/* Recover durable supply escrow after dialog close or provider-locality handoff.
 * Settled rows remain as terminal evidence; no timeout invents a supply refund. */
params [["_medic", objNull, [objNull]]];
if (isNull _medic || {!local _medic}) exitWith {false};
// A casualty who is no longer there (his player left, he was removed) answers nothing: the warmer goes back to the medic.
private _fnc_gone = {
    params ["_medic"];
    private _escrow = _medic getVariable ["ACME_lineWarmerEscrow", createHashMap];
    private _lost = (keys _escrow) select {
        private _row = _escrow get _x; private _request = _row select 0;
        !(_row param [1, true]) && {isNull (_request select 0)}
    };
    if (_lost isEqualTo []) exitWith {};
    {
        private _request = (_escrow get _x) select 0;
        _escrow set [_x, [_request, true]];
        if ((_request select 9) isNotEqualTo []) then {[_request select 9, true] call ACME_fnc_treatmentSupplyRefund;};
    } forEach _lost;
    _medic setVariable ["ACME_lineWarmerEscrow", _escrow, true];
    uiNamespace setVariable ["ACME_lineWarmerSupplyCache", []];
};
[_medic] call _fnc_gone;
private _escrow = _medic getVariable ["ACME_lineWarmerEscrow", createHashMap];
private _pending = (values _escrow) select {!(_x param [1, true])};
if (_pending isEqualTo []) exitWith {true};
{private _request = _x select 0; [_request select 0, "lineWarmer", _request] call ACME_fnc_ownerDispatch;} forEach _pending;
private _recoverHandlers = missionNamespace getVariable ["ACME_lineWarmerRecoverHandlers", createHashMap];
private _key = str _medic;
if (_key in _recoverHandlers) exitWith {true};
private _handle = [{
    params ["_args", "_handle"];
    _args params ["_medic", "_key", "_fnc_gone"];
    if (!isNull _medic && {local _medic}) then {[_medic] call _fnc_gone;};
    private _escrow = _medic getVariable ["ACME_lineWarmerEscrow", createHashMap];
    private _pending = (values _escrow) select {!(_x param [1, true])};
    if (isNull _medic || {!local _medic} || {_pending isEqualTo []}) exitWith {
        [_handle] call CBA_fnc_removePerFrameHandler;
        (missionNamespace getVariable ["ACME_lineWarmerRecoverHandlers", createHashMap]) deleteAt _key;
    };
    {private _request = _x select 0; [_request select 0, "lineWarmer", _request] call ACME_fnc_ownerDispatch;} forEach _pending;
}, 0.75, [_medic, _key, _fnc_gone]] call CBA_fnc_addPerFrameHandler;
_recoverHandlers set [_key, _handle];
missionNamespace setVariable ["ACME_lineWarmerRecoverHandlers", _recoverHandlers];
true
