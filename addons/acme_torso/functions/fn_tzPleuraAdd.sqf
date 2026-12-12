// ACME torso zones (dev only): put a NEW pleural injury on its side (patient owner). The caller commits the ledger
// first (ACME_fnc_tzPleuraCommit), then makes the native injury, then calls this.
//   [patient, "air" | "blood", sideIndex (0 right, 1 left, -1 = the side of the current torso hit)]
// "air": the air the injury just added goes to that side, and that side becomes a leak source.
// "blood": that side becomes a bleeding source; the blood arrives over time through ACM's circulation loop.
params [["_p", objNull, [objNull]], ["_kind", "air", [""]], ["_idx", -1, [0]]];
if (isNull _p || {!local _p}) exitWith {};
private _cur = _p getVariable ["ACME_tz_cur", []];
private _fresh = count _cur >= 11 && {(diag_tickTime - (_p getVariable ["ACME_tz_curTick", -10])) <= 1};
if (_idx < 0 && {_fresh}) then {
    _idx = switch (_cur select 1) do {
        case "right": {0};
        case "left": {1};
        default {[[1, 0] select ((_cur select 2) >= 0), floor random 2] select ((_cur select 2) == 0)};
    };
};
private _L = +(_p getVariable ["ACME_tz_pleura", []]);
if !(_L isEqualType [] && {count _L == 8}) then {_L = [0, 0, 0, 0, 0, 0, 0, 0];};
if (_idx < 0) then {
    private _ls = _p getVariable ["ACM_breathing_Stethoscope_LungState", [0, 0]];
    _idx = if ((_ls param [1, 0]) in [1, 2] && {!((_ls param [0, 0]) in [1, 2])}) then {1} else {0};
};
_idx = (_idx max 0) min 1;
private _added = 0;
if (_kind == "air") then {
    private _s = _p getVariable ["ACME_ptx_state", []];
    private _air = if (_s isEqualType [] && {count _s == 9}) then {_s select 1} else {_p getVariable ["ACM_breathing_Pneumothorax_State", 0]};
    if (_p getVariable ["ACM_breathing_TensionPneumothorax_State", false]) then {_air = _air max 4;};
    _added = ((_air - ((_L select 0) + (_L select 1))) max 0);
    _L set [_idx, (_L select _idx) + _added];
    _L set [4 + _idx, (_L select (4 + _idx)) + 1];
} else {
    _L set [6 + _idx, (_L select (6 + _idx)) + 1];
    _added = 1;
};
_p setVariable ["ACME_tz_pleura", _L apply {(round (_x * 10000)) / 10000}, true];
// Remember what this hit did, so a late exact point can move it (ACME_fnc_tzRefine).
if (_fresh) then {
    private _hits = +(_p getVariable ["ACME_tz_hits", []]);
    private _i = _hits findIf {_x isEqualType [] && {count _x >= 11} && {(_x select 6) == (_cur select 6)}};
    if (_i >= 0) then {
        private _h = +(_hits select _i);
        if (_kind == "air") then {_h set [9, (_h select 9) + _added];} else {_h set [10, (_h select 10) + 1];};
        _hits set [_i, _h];
        _p setVariable ["ACME_tz_hits", _hits, true];
    };
};
