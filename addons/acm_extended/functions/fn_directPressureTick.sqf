// Shared Direct Pressure per-frame worker. Direct Pressure itself never owns ACM's global continuous-action gate.
// Repositioning yields only the provider pose; the pressure episode survives within its working leash.
// True ACM maneuvers temporarily suspend the pose/clinical marker and can resume after the maneuver.
params ["_args", "_pfhId"];
_args params ["_medic", "_patient", "_bodyPart", "_mode", ["_episode", []]];

// The provider's object variables can already describe a successor episode after a locality transfer.
// Retire only handles and the patient claim captured by THIS machine's worker. Never call general Stop here:
// its provider writes, input hints and animation cleanup belong to the current provider owner.
if (isNull _medic || {!local _medic}
    || {count _episode >= 6 && {(_episode select 5) != (_medic getVariable ["ACME_providerLocalityEpoch", 0])}}) exitWith {
    [_pfhId] call CBA_fnc_removePerFrameHandler;
    if (count _episode >= 5) then {
        _episode params ["_token", "_epoch", "_providerOwner", "_keys", "_draw"];
        {[_x, "keydown"] call CBA_fnc_removeKeyHandler;} forEach _keys;
        if (_draw >= 0) then {removeMissionEventHandler ["Draw3D", _draw];};
        // Clear only this machine's obsolete DP presentation bookkeeping. InPose/TreatmentBusy participate in
        // stance ownership even after public Active is false; leaving them behind would lock a returning provider.
        if (!isNull _medic && {(_medic getVariable ["ACME_DP_PFH", -1]) == _pfhId}) then {
            _medic setVariable ["ACME_DP_PFH", -1, false];
            _medic setVariable ["ACME_DP_KeyIDs", [], false];
            _medic setVariable ["ACME_DP_Draw3D", -1, false];
            _medic setVariable ["ACME_DP_InPose", false, false];
            _medic setVariable ["ACME_DP_TreatmentBusy", false, false];
            _medic setVariable ["ACME_DP_Paused", false, false];
            _medic setVariable ["ACME_DP_Mode", "", false];
        };
        if (_token != "" && {!isNull _patient}) then {
            [_patient, "directPressureClaim", ["release", [_medic, _bodyPart, _token, _epoch, _providerOwner]]] call ACME_fnc_ownerDispatch;
            if (!isNull _medic) then {
                ["ACME_directPressureRetire", [_medic, _patient, _bodyPart, _token, _epoch], _medic] call CBA_fnc_targetEvent;
            };
        };
    };
};

// B127 session ownership. The PFH id stored on the provider is the Direct Pressure episode identity. A callback
// which survived removal from an older episode must never observe a later ACME_DP_Active=true and begin operating on
// its old patient/body part again. Fingerprint the patient/part/mode as a second guard in case a CBA PFH id is ever
// recycled during a long session.
if (isNull _medic
    || {(_medic getVariable ["ACME_DP_PFH", -1]) != _pfhId}
    || {!((_medic getVariable ["ACME_DP_Patient", objNull]) isEqualTo _patient)}
    || {(_medic getVariable ["ACME_DP_Part", ""]) != _bodyPart}
    || {(_medic getVariable ["ACME_DP_Mode", ""]) != _mode}
    || {count _episode >= 2 && {(_episode select 0) != (_medic getVariable ["ACME_DP_ClaimToken", ""])
        || {(_episode select 1) != (_medic getVariable ["ACME_DP_ClaimEpoch", -1])}}}) exitWith {
    [_pfhId] call CBA_fnc_removePerFrameHandler;
};

if !(_medic getVariable ["ACME_DP_Active", false]) exitWith {[_pfhId] call CBA_fnc_removePerFrameHandler;};
if !(missionNamespace getVariable ["ACME_sys_dp", true]) exitWith {
    [false, _medic, false] call ACME_fnc_directPressureStop;
    [_pfhId] call CBA_fnc_removePerFrameHandler;
};

// An ACK can arrive before the owner's claim replication. Allow that propagation to settle, but retire a
// token-bearing hold after sustained loss of its reservation. Owner marker/clot checks reject effects immediately.
private _claimToken = _medic getVariable ["ACME_DP_ClaimToken", ""];
private _claimLost = false;
if (_claimToken != "") then {
    private _claimEpoch = _medic getVariable ["ACME_DP_ClaimEpoch", -1];
    private _claim = _patient getVariable [format ["ACME_DP_claim_%1", _bodyPart], []];
    private _matchesClaim = _claim isEqualType [] && {count _claim >= 5}
        && {(_claim select 0) isEqualTo _medic} && {(_claim select 1) == _claimToken}
        && {(_claim select 2) == _claimEpoch} && {_claimEpoch == ([_patient] call ACME_fnc_clinicalEpoch)};
    private _lostAt = _medic getVariable ["ACME_DP_ClaimLostAt", -1];
    if (_matchesClaim) then {
        if (_lostAt >= 0) then {_medic setVariable ["ACME_DP_ClaimLostAt", -1, false];};
    } else {
        if (_lostAt < 0) then {
            _medic setVariable ["ACME_DP_ClaimLostAt", diag_tickTime, false];
        } else {_claimLost = (diag_tickTime - _lostAt) >= 3;};
    };
};
if (_claimLost) exitWith {
    [true, _medic, false] call ACME_fnc_directPressureStop;
    [_pfhId] call CBA_fnc_removePerFrameHandler;
};

private _stop = "";
if (!alive _medic || {_medic getVariable ["ACE_isUnconscious", false]}) then {_stop = "down";};
// (B451: handcuffed, or with his hands up, his hands are off the wound)
if (_stop == "" && {_medic getVariable ["ace_captives_isHandcuffed", false] || {_medic getVariable ["ace_captives_isSurrendering", false]}}) then {_stop = "captive";};
if (_stop == "" && {isNull _patient}) then {_stop = "patient";};
// Compressing or bagging somebody else takes both hands off this wound. (On the same casualty the pressure waits and comes
// back, below.) Until 2026-12-24 it went on and clotted while he did CPR on the casualty beside.
if (_stop == "") then {
    private _other = [objNull, _medic getVariable ["ACM_circulation_CPR_Patient", objNull]] select (_medic getVariable ["ACM_circulation_isPerformingCPR", false]);
    if (isNull _other && {_medic getVariable ["ACM_breathing_isUsingBVM", false]}) then {_other = missionNamespace getVariable ["ACM_breathing_BVMTarget", objNull];};
    if (!isNull _other && {_other isNotEqualTo _patient}) then {_stop = "other";};
};

private _leash = if (_mode == "torso") then {
    missionNamespace getVariable ["ACME_DP_torsoLeashDist", 3.2]
} else {
    missionNamespace getVariable ["ACME_DP_leashDist", 2.7]
};
private _medicVehicle = objectParent _medic;
private _patientVehicle = objectParent _patient;
// (One in a seat, the other on a litter in the same cabin: the reach rule of the other care there. Until 2026-12-24 such
// pressure was let go in its first frame.)
if (_stop == "" && {if (_medicVehicle isNotEqualTo _patientVehicle) then {!([_medic, _patient, _leash] call ACME_fnc_patientInteractionContact)}
    else {([_medic, _patient] call ACME_fnc_patientInteractionDistance) > _leash}}) then {_stop = "far";};

if (_stop != "") exitWith {
    if (_stop in ["far", "captive", "other"]) then {["Direct pressure released.", 2, _medic] call ace_common_fnc_displayTextStructured;};
    [true, _medic, false] call ACME_fnc_directPressureStop;
    [_pfhId] call CBA_fnc_removePerFrameHandler;
};

// Higher-priority interventions win BEFORE Direct Pressure gets any chance to reassert its decorative hold.
// This includes chest-access preparation and head-position/provider choreography, not just an already-active
// continuous action. DP remains clinically alive and resumes later; it never cancels or overwrites the maneuver.
private _nativeCpr = [_patient] call ACM_core_fnc_cprActive;
private _nativeBvm = [_patient, false] call ACM_core_fnc_bvmActive;
private _handoff = _medic getVariable ["ACME_chestAccessManeuverHandoff", []];
private _providerHandoffActive = ((_handoff param [0, objNull, [objNull]]) isEqualTo _patient)
    && {(_handoff param [1, -1, [0]]) > CBA_missionTime};
private _ownerHandoffUntil = _patient getVariable ["ACME_chestAccess_maneuverHandoffUntil", -1];
private _ownerHandoffActive = (_ownerHandoffUntil isEqualType 0) && {serverTime < _ownerHandoffUntil};
private _maneuverActive = (missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false])
    || {_nativeCpr} || {_nativeBvm} || {_providerHandoffActive} || {_ownerHandoffActive};
private _manualPause = _medic getVariable ["ACME_DP_Paused", false];
private _pauseClass = _medic getVariable ["ACME_DP_PauseTreatmentClass", ""];
private _chestPrep = _medic getVariable ["ACME_chestAccessPreflightActive", false]
    || {(_medic getVariable ["ACME_chestAccessProvider", []]) isNotEqualTo []};
private _headProvider = _medic getVariable ["ACME_headElev_seqActive", false];
private _treatmentBusy = _medic getVariable ["ACME_DP_TreatmentBusy", false]
    || {_medic getVariable ["ACME_treatmentPreflightActive", false]};
// His hands are on something else, whoever it is for: a bag he holds up, a roll, an exam or a procedure window. With both
// hands pressing on a chest or belly any other treatment too; a hold on a limb or the head leaves one hand for a short one.
private _handsElsewhere = _medic getVariable ["ACME_hang_Active", false]
    || {_mode == "torso" && {!isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}}
    || {[_medic, true] call ACME_fnc_bothHandsCare};

private _maneuverClasses = ["cpr", "usebvm", "usebvm_oxygen", "usebvm_vehicleoxygen", "usebvm_portableoxygen"];
// CPR's launcher treatment ends long before compressions do. Keep the DP pause through the real native role and
// the bounded CPR <-> BVM transfer window; clear it only after both roles and both handoff clocks have ended.
if (!_maneuverActive && {_pauseClass in _maneuverClasses}) then {
    _medic setVariable ["ACME_DP_Paused", false, false];
    _medic setVariable ["ACME_DP_PauseTreatmentClass", "", false];
    _medic setVariable ["ACME_DP_TreatmentBusy", false, false];
    _medic setVariable ["ACME_DP_IdleStart", CBA_missionTime, false];
    _manualPause = false;
    _pauseClass = "";
    _treatmentBusy = _medic getVariable ["ACME_treatmentPreflightActive", false];
};
private _mustYieldClinical = _maneuverActive || {_manualPause} || {_chestPrep} || {_headProvider} || {_treatmentBusy} || {_handsElsewhere};
private _yieldedClinical = _medic getVariable ["ACME_DP_ClinicalYield", false];

if (_mustYieldClinical) exitWith {
    // Kill only DP's own visual generation. Never inject a neutral pose; the incoming intervention owns animation.
    private _heldProne = _medic getVariable ["ACME_DP_PoseProne", false];
    private _wasHeld = _medic getVariable ["ACME_DP_InPose", false]
        || {(toLower animationState _medic) == toLower (_medic getVariable ["ACME_DP_Pose", ""])};
    [_medic] call ACME_fnc_directPressurePoseRetire;
    // Nothing of his own follows when another medic compresses or bags this casualty: he leaves the hold by himself. (Until
    // 2026-12-24 he stayed in it, tied to the kneel, as long as the other one worked.) With work of his own next, only the
    // stance is given back, unless that work has taken it.
    if (_wasHeld && {!([_medic, _heldProne] call ACME_fnc_directPressurePoseExit)} && {!_manualPause}) then {
        [_medic] call ACME_fnc_providerStanceFree;
    };
    _medic setVariable ["ACME_DP_InPose", false, false];
    _medic setVariable ["ACME_DP_IdleStart", CBA_missionTime, false];
    _medic setVariable ["ACME_DP_LastPoseAssert", 0, false];
    if (!_yieldedClinical) then {
        [_patient, "directPressureMarker", [_medic, _bodyPart, false, _medic getVariable ["ACME_DP_ClaimToken", ""], _medic getVariable ["ACME_DP_ClaimEpoch", -1]]] call ACME_fnc_ownerDispatch;
        _medic setVariable ["ACME_DP_ClinicalYield", true];
        _medic setVariable ["ACME_DP_ClinicalYieldStart", CBA_missionTime];
    };
};

// Only a provider with no higher-priority intervention may adopt/reassert the visible Direct Pressure pose.
if (_mode in ["torso", "limb"]) then {[_medic, _patient] call ACME_fnc_directPressurePose;};

// Reapply the synchronized pressure marker once the incompatible activity ends. Shift both clot timers by the exact
// yielded duration so time spent in an incompatible treatment or maneuver never counts as pressure time.
if (_yieldedClinical) then {
    private _yieldStart = _medic getVariable ["ACME_DP_ClinicalYieldStart", CBA_missionTime];
    private _yieldDuration = (CBA_missionTime - _yieldStart) max 0;
    _medic setVariable ["ACME_DP_Start", (_medic getVariable ["ACME_DP_Start", CBA_missionTime]) + _yieldDuration];
    _medic setVariable ["ACME_DP_NextClot", (_medic getVariable ["ACME_DP_NextClot", CBA_missionTime]) + _yieldDuration];
    _medic setVariable ["ACME_DP_ClinicalYield", false];
    _medic setVariable ["ACME_DP_ClinicalYieldStart", 0];
    [_patient, "directPressureMarker", [_medic, _bodyPart, true, _medic getVariable ["ACME_DP_ClaimToken", ""], _medic getVariable ["ACME_DP_ClaimEpoch", -1]]] call ACME_fnc_ownerDispatch;
};

private _held = CBA_missionTime - (_medic getVariable ["ACME_DP_Start", CBA_missionTime]);
if (_held < (missionNamespace getVariable ["ACME_DP_clotHoldSec", 15])) exitWith {};  // B452: longer under [HARDCORE] Direct Pressure
if (CBA_missionTime < (_medic getVariable ["ACME_DP_NextClot", 0])) exitWith {};
_medic setVariable ["ACME_DP_NextClot", CBA_missionTime + 2];

// Wound arrays belong to the casualty owner. The provider owns only the hold timer/animation; ask the patient
// owner to perform this clot attempt against its current wound state so simultaneous damage/coagulation cannot
// race a remote client's read/modify/write.
[_patient, "directPressureClot", [_medic, _bodyPart, _medic getVariable ["ACME_DP_ClaimToken", ""], _medic getVariable ["ACME_DP_ClaimEpoch", -1]]] call ACME_fnc_ownerDispatch;
