// ACME torso zones (dev only): where ACM's pleural air and blood are, by side. Pure read, any machine.
//   [patient] call ACME_fnc_tzPleuraRead -> [airR, airL, bloodR, bloodL, leakWR, leakWL, bleedWR, bleedWL, air, blood]
// ACM keeps ONE pleural air pool (ACME_ptx_state air, native 0..4) and ONE blood reservoir (liters). All physiology
// keeps reading those. ACME_tz_pleura is the ledger [airR, airL, bloodR, bloodL, leakWR, leakWL, bleedWR, bleedWL]
// as of its last commit; the difference to the live pools is shared out here:
//   growth goes to the sides with an active source (leak / bleeding weights), loss leaves the side with an outlet
//   first, then both in proportion. An injury with no recorded side uses the native stethoscope side, else right.
params [["_p", objNull, [objNull]]];
if (isNull _p) exitWith {[0, 0, 0, 0, 0, 0, 0, 0, 0, 0]};
private _L = _p getVariable ["ACME_tz_pleura", []];
if !(_L isEqualType [] && {count _L == 8} && {(_L findIf {!(_x isEqualType 0) || {!finite _x}}) < 0}) then {
    _L = [0, 0, 0, 0, 0, 0, 0, 0];
};
private _s = _p getVariable ["ACME_ptx_state", []];
private _air = if (_s isEqualType [] && {count _s == 9}) then {_s select 1} else {_p getVariable ["ACM_breathing_Pneumothorax_State", 0]};
if !(_air isEqualType 0 && {finite _air}) then {_air = 0;};
if (_p getVariable ["ACM_breathing_TensionPneumothorax_State", false]) then {_air = _air max 4;};
_air = _air max 0;
private _fluid = _p getVariable ["ACM_breathing_Hemothorax_Fluid", 0];
if !(_fluid isEqualType 0 && {finite _fluid}) then {_fluid = 0;};
_fluid = _fluid max 0;
private _ls = _p getVariable ["ACM_breathing_Stethoscope_LungState", [0, 0]];
if !(_ls isEqualType []) then {_ls = [0, 0];};
private _def = if (((_ls param [1, 0]) in [1, 2]) && {!((_ls param [0, 0]) in [1, 2])}) then {1} else {0};
private _vents = [_p] call ACME_fnc_tzVents;

private _fnRec = {
    params ["_a", "_b", "_wa", "_wb", "_total", "_va", "_vb"];
    if (_total <= 0.0001) exitWith {[0, 0]};
    private _known = _a + _b;
    private _delta = _total - _known;
    if (_delta > 0) then {
        private _w = (_wa max 0) + (_wb max 0);
        if (_w > 0) then {
            _a = _a + _delta * (_wa max 0) / _w;
            _b = _b + _delta * (_wb max 0) / _w;
        } else {
            if (_known > 0) then {
                _a = _a + _delta * _a / _known;
                _b = _b + _delta * _b / _known;
            } else {
                if (_def == 0) then {_a = _a + _delta;} else {_b = _b + _delta;};
            };
        };
    } else {
        private _rem = -_delta;
        if (_va && {!_vb}) then {private _t = _rem min _a; _a = _a - _t; _rem = _rem - _t;};
        if (_vb && {!_va}) then {private _t = _rem min _b; _b = _b - _t; _rem = _rem - _t;};
        if (_rem > 0) then {
            private _k = _a + _b;
            if (_k > 0) then {
                private _f = ((_k - _rem) max 0) / _k;
                _a = _a * _f;
                _b = _b * _f;
            };
        };
    };
    [_a max 0, _b max 0]
};
private _ar = [_L select 0, _L select 1, _L select 4, _L select 5, _air, (_vents select 0) select 0, (_vents select 0) select 1] call _fnRec;
private _br = [_L select 2, _L select 3, _L select 6, _L select 7, _fluid, (_vents select 1) select 0, (_vents select 1) select 1] call _fnRec;
[_ar select 0, _ar select 1, _br select 0, _br select 1, _L select 4, _L select 5, _L select 6, _L select 7, _air, _fluid]
