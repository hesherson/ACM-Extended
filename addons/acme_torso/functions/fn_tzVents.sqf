// ACME torso zones (dev only): which side has an outlet.
//   [patient] call ACME_fnc_tzVents -> [[airR, airL], [bloodR, bloodL]]
//   air: chest tube, open or dressed finger thoracostomy, or a patent NAR SPEAR on that side
//   blood: chest tube or finger thoracostomy on that side
params [["_p", objNull, [objNull]]];
private _ncd = _p getVariable ["ACME_CS_ncdPlacedSides", []];
if !(_ncd isEqualType []) then {_ncd = [];};
private _s = _p getVariable ["ACME_ptx_state", []];
private _pat = if (_s isEqualType [] && {count _s == 9}) then {_s select 5} else {0};
if !(_pat isEqualType 0 && {finite _pat}) then {_pat = 0;};
private _air = [];
private _blood = [];
{
    private _tr = _p getVariable [format ["ACME_thora_open_%1", _x], ""];
    private _tb = _p getVariable [format ["ACME_thora_tube_%1", _x], false];
    private _se = _p getVariable [format ["ACME_thora_sealed_%1", _x], false];
    private _cl = _p getVariable [format ["ACME_thora_closed_%1", _x], false];
    if !(_tr isEqualType "") then {_tr = "";};
    if !(_tb isEqualType false) then {_tb = false;};
    if !(_se isEqualType false) then {_se = false;};
    if !(_cl isEqualType false) then {_cl = false;};
    private _finger = (_tr == "finger" && {!_se} && {!_cl}) || {_se && {_tr in ["finger", "sealed"]}};
    _air pushBack (_tb || {_finger} || {(_x in _ncd) && {_pat > 0}});
    _blood pushBack (_tb || {_finger});
} forEach ["right", "left"];
[_air, _blood]
