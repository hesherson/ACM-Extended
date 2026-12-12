// ACME torso zones (dev only): the exact HitPart point arrived after the damage; correct that hit's estimated place.
// If the estimate put the lung injury on the wrong side, it moves with the hit.
params ["_unit", "_index", "_th", "_dcm"];
private _hits = +(_unit getVariable ["ACME_tz_hits", []]);
if (_index < 0 || {_index >= count _hits}) exitWith {};
private _h = +(_hits select _index);
private _fnIdx = {
    params ["_side", "_t"];
    if (_side == "right") exitWith {0};
    if (_side == "left") exitWith {1};
    [1, 0] select (_t >= 0)
};
private _oldIdx = [_h select 1, _h select 2] call _fnIdx;
_dcm = (_dcm max ((_h select 3) - 12)) min ((_h select 3) + 12);
([_th, _dcm] call ACME_fnc_tzZone) params ["_zone", "_side"];
_h set [0, _zone];
_h set [1, _side];
_h set [2, (round (_th * 10)) / 10];
_h set [3, (round (_dcm * 10)) / 10];
_h set [4, ["back", "front"] select ((abs _th) <= 90)];
_h set [8, true];
_hits set [_index, _h];
_unit setVariable ["ACME_tz_hits", _hits, true];
private _cur = _unit getVariable ["ACME_tz_cur", []];
if (count _cur >= 11 && {(_cur select 6) == (_h select 6)}) then {_unit setVariable ["ACME_tz_cur", +_h];};
private _newIdx = [_side, _th] call _fnIdx;
if (_newIdx != _oldIdx && {((_h select 9) > 0) || {(_h select 10) > 0}}) then {
    [_unit, _h select 9, _h select 10, _oldIdx, _newIdx] call ACME_fnc_tzPleuraMove;
    [_unit] call ACM_breathing_fnc_updateLungState;
};
