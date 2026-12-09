// A Y set occupies one access. The clamped/empty saline sentinel still denotes a physical bag.
params ["_patient","_part","_line"];
_line params ["_site","_iv",["_uid",""]];
if !([_patient,_part,_iv,_site] call ACME_fnc_isYLineAccess) exitWith {[]};
private _bags = _patient getVariable ["ACM_circulation_IV_Bags",createHashMap];
private _rows = _bags getOrDefault [toLowerANSI _part,[]];
private _main = _rows select {(_x param [8,""]) == _uid && {_uid != ""}};
private _saline = ["Saline","ACME_SalineY","ACME_EmptySaline"];
private _types = if (((_main param [0,[]]) param [0,""]) in _saline) then {["Blood","FreshBlood"]} else {_saline};
private _removed = _patient getVariable ["ACME_IV_DisconnectedBagUIDs",[]];
private _other = _rows select {
    (_x param [3,-1]) == _site && {(_x param [4,true]) isEqualTo _iv} && {(_x param [0,""]) in _types}
    && {!((_x param [8,""]) in _removed)} && {_uid == "" || {(_x param [8,""]) != _uid}}
};
if (count _other != 1) exitWith {[]};
private _row = _other select 0;
private _type = _row select 0;
private _fluid = if (_type in _saline) then {"fluid"} else {"blood"};
[_fluid,_row param [9,_row param [6,500]],_row param [8,""]]

