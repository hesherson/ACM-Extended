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
// Another casualty: the trend and the shocks of the last one are not his. (The card: tp.casualty in tempus.html)
// Nor is a cuff cycle that was still running: it would give him a pressure that nobody started.
if (((_o getVariable ["acme_tempus_trend", []]) param [0, objNull]) isNotEqualTo _u) then {
    _o setVariable ["acme_tempus_trend", [_u, []], true];
    _o setVariable ["acme_tempus_nibpPlan", [(_o getVariable ["acme_tempus_nibp", -1]) max (_o getVariable ["ACME_eq_nibpRequest", -1]), -1, true]];
    {
        if (!isNil {_o getVariable _x}) then {_o setVariable [_x, nil, true];};
    } forEach ["acme_tempus_hb", "acme_tempus_lsShocks"];
};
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
    // (v1.4.1.2 smoke G6: and not while he rides in a vehicle on his litter: the litter is put away while he rides,
    // so a monitor on it was left more than 6 m off, every lead came off and it stayed unlinked after the unload. Kept
    // linked, it is put on his new litter when he is unloaded, fn_equipmentTick.sqf. In the vehicle with a litter too:
    // he is in it a moment before his litter is put away, and one tick then was enough to unlink it. Without a litter
    // it is unlinked at 6 m as ever, and so is one that a medic picked up.)
    // (and for 5 s after: he is unloaded a moment before his new litter is made and the monitor put back on it)
    if (!(_o isKindOf "CAManBase") && {(_u getVariable ["acme_sked_stowed", false])
        || {!isNull objectParent _u && {!isNull (_u getVariable ["acme_sked_litter", objNull])}}}) then {_o setVariable ["acme_tempus_rideT", CBA_missionTime];};
    if (_u distance _o > 6 && {CBA_missionTime - (_o getVariable ["acme_tempus_rideT", -10]) > 5}) exitWith {
        call _stop;
        _o setVariable ["acme_tempus_pat", objNull, true];
        _o setVariable ["acme_tempus_v", [], true];
    };
    if !((_o getVariable ["acme_tempus_pw", [false]]) select 0) exitWith {
        // (switched off in the middle of a cuff cycle: that cycle gives no reading later)
        private _cut = _o getVariable ["acme_tempus_nibpPlan", []];
        if (_cut isNotEqualTo []) then {_cut set [2, true];};
    };
    // With only Tempus connected, this owner feed also drives VF/PVT/PEA sampling.
    private _ecg = (_o getVariable ["acme_tempus_sensors", [true]]) param [0, false];
    private _v = [_u, _ecg] call ACME_fnc_tempusVitals;
    if (_v isNotEqualTo (_o getVariable ["acme_tempus_v", []])) then { _o setVariable ["acme_tempus_v", _v, true] };
    if (count _v == 9) then {
        [_o, _u, _v] call ACME_fnc_tempusTrend;
        [_o] call ACME_fnc_tempusNibpAuto;
        // SpHb comes from the SpO2 sensor and needs a pulse in the finger, like the SpO2.
        private _hb = if ((_v select 5) > 0 && {(_o getVariable ["acme_tempus_sensors", [true, false, false, false, false]]) param [1, false]}) then {
            [_u] call ACME_fnc_tempusHemoglobin
        } else {-1};
        if (_hb != (_o getVariable ["acme_tempus_hb", -1])) then {_o setVariable ["acme_tempus_hb", _hb, true];};
    };
    // Keep the last completed NIBP cycle for the medical menu row and the screen. A cycle is started from the
    // screen (acme_tempus_nibp) or the medical menu (ACME_eq_nibpRequest). Its length follows the screen's
    // oscillometric cycle (tp.nibpPlan in tempus.html, keep both in step): fast inflation to 160 mmHg or
    // systolic + 40, then 5 mmHg steps every 0.8 s down to diastolic - 10, then the dump. A start while a cycle
    // runs joins it, like the screen. The plan is local to this feed and never sent over the network.
    private _stamp = (_o getVariable ["acme_tempus_nibp", -1]) max (_o getVariable ["ACME_eq_nibpRequest", -1]);
    private _plan = _o getVariable ["acme_tempus_nibpPlan", [-1, -1, true]];
    // A cycle that was stopped is over: a start after it is a new one, not the rest of it.
    if (!(_plan select 2) && {(_o getVariable ["acme_tempus_nibpStop", -1]) >= (_plan select 0)}) then {_plan set [2, true];};
    if (_stamp > (_plan select 0) && {CBA_missionTime - _stamp < 10}) then {
        if (!(_plan select 2) && {CBA_missionTime < (_plan select 1)}) then {
            _plan set [0, _stamp];
        } else {
            private _top = 280 min (160 max ((ceil (((_v select 3) + 40) / 5)) * 5));
            private _steps = 1 max (ceil ((_top - (20 max ((_v select 4) - 10))) / 5));
            _plan = [_stamp, _stamp + 1 + _top / 80 + 0.6 + _steps * 0.8 + 1.2, false];
        };
        _o setVariable ["acme_tempus_nibpPlan", _plan];
    };
    if (!(_plan select 2) && {CBA_missionTime >= (_plan select 1)}) then {
        _plan set [2, true];
        if ((_o getVariable ["acme_tempus_sensors", [true, false, false, false, false]]) param [2, false]) then {
            // Oscillometry needs a pulse. Without one the cycle fails, the screen shows "NIBP failed".
            private _bp = if ((_v select 3) >= 40 && {(_v select 0) > 0}) then { [_v select 3, _v select 4] } else { [-1, -1] };
            _o setVariable ["acme_tempus_bp", _bp + [CBA_missionTime, _u], true];
        };
    };
}, 1.5, [_o, _u, _generation]] call CBA_fnc_addPerFrameHandler;
