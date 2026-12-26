/*
 * Where the casualty is local: swap the HPMK-I shell between the normal and the squeezed (in SKED) model,
 * keeping what is in its pockets. Dead casualties too, so a body taken out of the SKED gets the normal
 * shell back. Does nothing without acme_hpmk, or if the casualty is not wearing it.
 * Arguments: 0: casualty, 1: to the squeezed model <BOOL>.
 */
params ["_unit", "_toSked"];
if (!local _unit) exitWith {};
if (!isClass (configFile >> "CfgWeapons" >> "ACME_HPMK_Worn_Sked")) exitWith {};
private _lo = getUnitLoadout _unit;
private _vest = _lo select 4;
if (_vest isEqualTo []) exitWith {};
// (the closed shell with the TCCC card's tape in a triage color, _T1 to _T4, keeps its color: ACME_fnc_hpmkDress)
private _was = _vest select 0;
private _tri = "";
if (count _was > 3 && {(_was select [count _was - 3, 2]) == "_T"}) then {
    _tri = _was select [count _was - 3];
    _was = _was select [0, count _was - 3];
};
// (closed or with the chest opened: each has its model for the SKED)
private _open = _was in ["ACME_HPMK_Worn_Open", "ACME_HPMK_Worn_Open_Sked"];
private _plain = ["ACME_HPMK_Worn", "ACME_HPMK_Worn_Open"] select _open;
private _from = [_plain + "_Sked", _plain] select _toSked;
private _to = [_plain, _plain + "_Sked"] select _toSked;
if !(_was isEqualTo _from) exitWith {};
if !(isClass (configFile >> "CfgWeapons" >> _to)) exitWith {};
if (_tri != "" && {isClass (configFile >> "CfgWeapons" >> (_to + _tri))}) then {_to = _to + _tri;};
_lo set [4, [_to, _vest select 1]];
_unit setUnitLoadout [_lo, false];
