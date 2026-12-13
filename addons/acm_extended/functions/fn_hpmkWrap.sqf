// stage 2 of the HPMK: wrap the prepped kit, taking the state from prepped to wrapped. this is where passive
// rewarming begins, because ACME_hpmk_on going true drives fn_hpmktick and the client renders the shell.
// Only a later dropped HPMK uses a shared pickup anchor. The kit
// was already taken out at prep, so nothing is removed here.
// passive external rewarming retains the body heat of the patient to let a stable patient drift their core temp
// back up, and it does little for an unstable or non-perfusing patient, which is clinically correct, because that
// needs active rewarming.
// _this is the ACE callback [_medic, _patient, _bodyPart].
// B439: [_medic, _patient, true] wraps a prepped kit before the casualty is moved (acme_sked_fnc_moveWrap): no CPR
// refusal (the move ends the CPR, acme_sked_ace XEH_postInit.sqf), nothing taken off a casualty who would not be
// wrapped, and the notice says why it happened.
params ["_medic", "_patient"];
// (the ACE callback's third element is the body part, a string: only a true is the automatic wrap)
private _auto = (_this param [2, false]) isEqualTo true;
if (!local _patient) exitWith { ["ACME_ownerCommand", [_patient, "hpmkWrap", _this], _patient] call CBA_fnc_targetEvent; };
if (isNull _patient) exitWith {};
// Recheck at completion on the casualty owner: CPR may have started after
// the medic clicked Wrap, while the ACE progress bar was still running.
if (!_auto && {_patient isEqualType objNull} && {
    !isNull (_patient getVariable ["ACM_circulation_CPR_Medic", objNull])
    || {!isNull (_patient getVariable ["ace_medical_CPR_provider", objNull])}
}) exitWith {
    ["Cannot wrap HPMK while CPR is in progress.", 2, _medic] call ACME_fnc_netNotice;
};

private _lyingState = _patient getVariable ["ACM_core_Lying_State", false];
private _isLying = if (_lyingState isEqualType true) then {_lyingState} else {_lyingState > 0};
// Engine death may clear ACE unconscious/lying flags; a corpse is still a valid physical recipient.
private _eligible = !alive _patient || {_patient getVariable ["ACE_isUnconscious", false]} || {_isLying};
if (!_eligible && {_auto}) exitWith {};
if (!_eligible) exitWith {
    private _receiver = _patient getVariable ["ACME_hpmk_provider", _medic];
    [_receiver, _patient, true] call ACME_fnc_hpmkRemove;
};

// HPMK wrapping is state-only. Do not roll, attach, reposition or otherwise physically drive the casualty here.
// On multiplayer servers the old forced roll could hand the ragdoll/animation state between owners while an
// injured unit was intersecting terrain or another object, producing collision damage across the body and even
// bilateral leg fractures. Existing posture is deliberately preserved.
if (_auto && {(_patient getVariable ["ACME_hpmk_state", ""]) != "prepped"}) exitWith {};
if ((_patient getVariable ["ACME_hpmk_state", ""]) == "wrapped") exitWith {
    ["This patient is already wrapped in an HPMK.", 2, _medic] call ACME_fnc_netNotice;
};

// B409 ("ensure that recovery position and semi fowler's cannot be done if the patient is in an HPMK", 2026-11-28):
// neither is kept under the wrap. Both end here, on his owner, before the state changes (after it the raised head
// would only lose its animation, fn_headElevApplyTilt.sqf): the raised head without its lowering animation, what
// propped it going back where it came from, and the side position without a roll. The wrapped pose follows at once
// (fn_hpmkPose.sqf), so nothing here moves him against it.
if (_patient getVariable ["ACME_headElevated", false]) then {
    [objNull, _patient, true] call ACME_fnc_headElevateStop;
};
if (_patient getVariable ["ACM_airway_RecoveryPosition_State", false]
    || {(_patient getVariable ["ACM_airway_RecoveryPosition_Pending", []]) isNotEqualTo []}) then {
    [_medic, _patient, false, true, "interrupt"] call ACM_airway_fnc_setRecoveryPosition;
};

// Retire any old network anchor before committing the state for the collision-free local shell.
["ACME_hpmkKillBlanket", [_patient]] call CBA_fnc_serverEvent;

[_patient, "wrapped", true, false] call ACME_fnc_hpmkStateCommit;
_patient setVariable ["ACME_hpmk_lastTickLocal", CBA_missionTime, false];
if (isNil "ACME_hpmk_activePatients") then { ACME_hpmk_activePatients = []; };
if (alive _patient) then {ACME_hpmk_activePatients pushBackUnique _patient;};

[["Wrapped in HPMK.", "HPMK wrapped before the move."] select _auto, 3, _medic] call ACME_fnc_netNotice;
if (!isNil "ace_medical_treatment_fnc_addToLog") then {
    [_patient, "activity", "Wrapped in NAR HPMK", []] call ace_medical_treatment_fnc_addToLog;
};
