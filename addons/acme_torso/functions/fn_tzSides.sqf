// ACME torso zones (dev only): sided lung state for eFAST.
//   [patient] call ACME_fnc_tzSides -> [ptxR, ptxL, hemoR, hemoL, contR, contL]
//   ptx:  0..1 share of that hemithorax collapsed (ACM air, native 0..4, /4); the tension side reads 1
//   hemo: liters of pleural blood on that side
//   cont: 0..1 blast lung (ACME_blastLung_State). ACM:E has no one-sided contusion, so both sides match.
params [["_p", objNull, [objNull]]];
if (isNull _p) exitWith {[0, 0, 0, 0, 0, 0]};
private _r = [_p] call ACME_fnc_tzPleuraRead;
private _pR = ((_r select 0) / 4) min 1;
private _pL = ((_r select 1) / 4) min 1;
if (_p getVariable ["ACM_breathing_TensionPneumothorax_State", false]) then {
    if ((_r select 0) >= (_r select 1)) then {_pR = 1;} else {_pL = 1;};
};
private _blast = _p getVariable ["ACME_blastLung_State", 0];
if !(_blast isEqualType 0 && {finite _blast}) then {_blast = 0;};
_blast = (_blast max 0) min 1;
[_pR, _pL, _r select 2, _r select 3, _blast, _blast]
