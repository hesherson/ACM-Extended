// record the exact penetrating chest-wound event that ACM itself processes.
// the ACM_breathing_handleChestInjury arguments are [patient, woundid, wounddamage].
// only wound ids present in ACM_breathing_ChestInjury_Chances are eligible to cause either a pneumothorax or a
// hemothorax, so only those wounds become chest-seal mini-game holes.
params ["_patient", "_woundID", ["_woundDamage", -1]];

if (isNull _patient || {!local _patient}) exitWith {};
if !(_woundID isEqualType 0) exitWith {};
// ACME dev (acme_torso): an abdomen or pelvis hit is no chest wound, so it gets no chest-seal hole.
if (!isNil "ACME_fnc_tzChestFactor" && {([_patient] call ACME_fnc_tzChestFactor) <= 0}) exitWith {};

private _injuryMap = missionNamespace getVariable ["ACM_breathing_ChestInjury_Chances", createHashMap];
if !(_woundID in (keys _injuryMap)) exitWith {};

if !(_woundDamage isEqualType 0 && {finite _woundDamage}) then { _woundDamage = -1; };

private _tracked = +(_patient getVariable ["ACME_CS_penetratingWounds", []]);
private _stamp = CBA_missionTime;
if !(_stamp isEqualType 0 && {finite _stamp}) then { _stamp = diag_tickTime; };

// ACME dev (acme_torso): the hole goes where the round struck: [th, dcm, face] of the current torso hit.
private _place = [];
private _cur = _patient getVariable ["ACME_tz_cur", []];
if (count _cur >= 11 && {(diag_tickTime - (_patient getVariable ["ACME_tz_curTick", -10])) <= 1}) then {
    _place = [_cur select 2, _cur select 3, _cur select 4];
};
_tracked pushBack ([[_woundID, _woundDamage, _stamp], [_woundID, _woundDamage, _stamp, _place]] select (count _place == 3));
_patient setVariable ["ACME_CS_penetratingWounds", _tracked, true];
_patient setVariable ["ACME_CS_hasPenetratingChestWound", true, true];

