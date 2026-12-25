/*
 * SKED action: take the casualty out of the SKED.
 * Arguments: 0: player, 1: SKED.
 */
params ["_player", "_litter"];
// a rescuer who drags this litter lets go of it first
private _dragged = (_litter getVariable ["acme_drag_by", objNull]) isEqualTo _player;
if (_dragged) then {[_player, true] call acme_sked_fnc_dragStop;};
[[_litter] call acme_sked_fnc_unstrapTime, [_player, _litter, _dragged], {
    (_this select 0) params ["_player", "_litter"];
    [_player, "unstrap", _litter] call acme_sked_fnc_request;
}, {}, "Unstrapping...", {
    params ["_args", ["_elapsed", 0]];
    _args params ["_player", "_litter", ["_dragged", false]];
    [_player, _litter] call acme_sked_fnc_canUnstrapLitter
    // (a Talon he has just let go of is still being lowered on the drag's carrier for over half a second: the bar closed
    // at once and he had to ask again. The server asks for itself when the bar is full.)
    || {_dragged && {_elapsed < 2} && {!isNull (_litter getVariable ["acme_sked_patient", objNull])}
        && {private _by = _litter getVariable ["acme_drag_by", objNull]; isNull _by || {_by isEqualTo _player}}}
}] call ace_common_fnc_progressBar;
