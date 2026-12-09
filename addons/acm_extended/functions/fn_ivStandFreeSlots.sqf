// Return physical hook indices. A blood bag or a Y set needs the whole pole.
params ["_stand",["_wholePole",false]];
private _slots = _stand getVariable ["ACME_ivStand_slots",[objNull,objNull]];
private _staged = _stand getVariable ["ACME_ivStand_staged",[[],[]]];
private _free = (_stand getVariable ["ACME_ivStand_hookIndices",[0,1]]) select {
    isNull (_slots#_x) && {(_staged#_x) isEqualTo []}
};
if (_wholePole && {_stand isKindOf "Land_IntravenStand_01_base_F"} && {count _free < 2}) exitWith {[]};
_free
