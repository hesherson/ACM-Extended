/* Match the line selected at treatment start, even across a replacement. */
params ["_medic","_patient",["_begin",false]];
private _token = uiNamespace getVariable ["ACME_PIJ_Remove",[]];
uiNamespace setVariable ["ACME_PIJ_Remove",[]];
private _line = [_patient] call ACME_fnc_pijLine;
if (_line isEqualTo []) exitWith {};
_line params ["_uid","","","_epoch"];
private _identity = [_medic,_patient,_uid,_epoch];
if (_begin) exitWith {uiNamespace setVariable ["ACME_PIJ_Remove",_identity];};
if (_identity isEqualTo _token) then {
    [_patient,"pijRemove",[_medic,_epoch,_uid]] call ACME_fnc_ownerDispatch;
};
