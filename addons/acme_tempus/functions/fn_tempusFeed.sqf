/* Each local feed owns a generation. Retired callbacks cannot clear a newer feed. */
params ["_o", "_u"];
if (isNull _o || {isNull _u}
    || {(_o getVariable ["acme_tempus_pat", objNull]) isNotEqualTo _u}) exitWith {};
if (!local _u) exitWith { [_o, _u] remoteExecCall ["ACME_fnc_tempusFeed", _u] };
_o setVariable ["ACME_eq_feedOwner", [_u, clientOwner], true];
private _current = _o getVariable ["acme_tempus_feeding", []];
if (count _current == 2 && {(_current select 0) isEqualTo _u}) exitWith {};
private _generation = (_o getVariable ["acme_tempus_feedGeneration", 0]) + 1;
_o setVariable ["acme_tempus_feedGeneration", _generation];
_o setVariable ["acme_tempus_feeding", [_u, _generation]];
[{
    params ["_args", "_id"];
    _args params ["_o", "_u", "_generation"];
    private _ownsFeed = !isNull _o && {
        (_o getVariable ["acme_tempus_feeding", []]) isEqualTo [_u, _generation]
    };
    private _stop = {
        if (_ownsFeed) then { _o setVariable ["acme_tempus_feeding", []] };
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    if (!_ownsFeed || {isNull _u}
        || {(_o getVariable ["acme_tempus_pat", objNull]) isNotEqualTo _u}) exitWith { call _stop };
    if (!local _u) exitWith {
        call _stop;
        [_o, _u] remoteExecCall ["ACME_fnc_tempusFeed", _u];
    };
    if (_u distance _o > 6) exitWith {
        call _stop;
        _o setVariable ["acme_tempus_pat", objNull, true];
        _o setVariable ["acme_tempus_v", [], true];
    };
    if !((_o getVariable ["acme_tempus_pw", [false]]) select 0) exitWith {};
    private _v = [_u] call ACME_fnc_tempusVitals;
    if (_v isNotEqualTo (_o getVariable ["acme_tempus_v", []])) then { _o setVariable ["acme_tempus_v", _v, true] };
    // Keep the last completed NIBP cycle for the medical menu row. A cycle is started from the screen
    // (acme_tempus_nibp) or the medical menu (ACME_eq_nibpRequest) and takes 6 s, like the screen's own cuff run.
    private _stamp = (_o getVariable ["acme_tempus_nibp", -1]) max (_o getVariable ["ACME_eq_nibpRequest", -1]);
    private _age = CBA_missionTime - _stamp;
    if (_stamp >= 0 && {_age >= 6} && {_age < 30}
        && {_stamp > ((_o getVariable ["acme_tempus_bp", []]) param [2, -1])}
        && {(_o getVariable ["acme_tempus_sensors", [true, false, false, false, false]]) param [2, false]}) then {
        _o setVariable ["acme_tempus_bp", [_v select 3, _v select 4, _stamp, _u], true];
    };
}, 1.5, [_o, _u, _generation]] call CBA_fnc_addPerFrameHandler;
