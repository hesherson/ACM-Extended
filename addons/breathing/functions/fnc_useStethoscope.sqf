/*
 * Author: Blue
 * Handle using stethoscope on chest.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorTarget] call ACM_breathing_fnc_useStethoscope;
 *
 * Public: No
 */

params ["_medic", "_patient", ["_bodyPart", "Body"]];

// ACE treatment callbacks pass the treatment classname in slot 3. ACME's internal prone-entry path historically
// used slot 3 as a boolean. Accept both shapes explicitly instead of typing slot 3 as BOOL, which made every native
// UseStethoscope success throw "Params: Type String, expected Bool" before the dialog could be created.
private _entryReady = false;
private _slot3 = _this param [3, false];
if (_slot3 isEqualType true) then {_entryReady = _slot3;};
private _slot4 = _this param [4, false];
if (_slot4 isEqualType true) then {_entryReady = _entryReady || _slot4;};

// A chest-prepared auscultation launch has already completed its patient-side lay-flat transaction. Trust that exact
// lease instead of reclassifying one transitional visual frame and starting a second roll. This is especially
// important for Semi-Fowler, where the Release > ACM_LyingState handoff happens immediately before this callback.
private _chestEntry = _medic getVariable ["ACME_chestAccess_treatment", []];
private _chestLease = _chestEntry param [2, ""];
if (!_entryReady
    && {(_chestEntry param [0, objNull]) isEqualTo _patient}
    && {(_chestEntry param [1, ""]) == "usestethoscope"}
    && {_chestLease != ""}
    && {_chestLease in keys (_patient getVariable ["ACME_chestAccess_leases", createHashMap])}   // (the preparation is shared, fnc_treatment.sqf)
    && {(_patient getVariable ["ACME_chestAccess_readyServer", -1]) >= 0}
    && {serverTime >= (_patient getVariable ["ACME_chestAccess_readyServer", -1])}) then {
    _entryReady = true;
    _patient setVariable ["ACME_CS_facing", "front", true];
};

// you cannot auscultate in an airframe.
// this is not a balance decision, it is simply true, and every flight medic knows it. a running helicopter puts 500
// to 2000 hz of transmission and gear-mesh noise straight through the structure, right on top of the frequencies
// breath sounds live in. you are not listening to a quiet chest through a stethoscope, you are listening to a
// gearbox. crews do not even try: they go to what they can see and measure, meaning the chest rise, the EtCO2, the
// SpO2 and the numbers of the ventilator.
// the refusal is the lesson: the tools you leaned on in the aid station do not all come with you, and the ones that
// do are the ones with a screen.
// the exitwith is top-level on purpose. nested inside an if or else it would only exit the inner block and the
// stethoscope would carry on working regardless, which is exactly the sort of silent no-op that is impossible to
// spot from the outside.
private _mVeh = vehicle _medic;
if ((missionNamespace getVariable ["ACME_flightNoise_enable", true])
    && {_mVeh != _medic}
    && {_mVeh isKindOf "Air"}
    && {isEngineOn _mVeh}) exitWith {
    ["Cannot auscultate: airframe noise. Use EtCO2, SpO2 and chest rise.", 3, _medic] call ace_common_fnc_displayTextStructured;
    // Nothing was opened that could be closed: give the casualty's chest back here. It stayed taken for 15 minutes, his plate
    // carrier was not put back on, and this medic's next auscultation counted as already prepared.
    ["ace_treatmentFailed", [_medic, _patient, _bodyPart, "ACM_ContinuousAction", "", "", false]] call CBA_fnc_localEvent;
};

// Re-entering auscultation must respect the casualty's actual side. If a legitimately rollable patient is prone,
// use the same provider medic4 + patient roll sequence as chest-seal Flip and do not create the scope until the
// roll-to-supine animation has finished. This prevents the old direct ACM_LyingState request from teleporting a
// previously flipped casualty onto their back.
private _turning = false;
if (!_entryReady && {[_patient] call ACME_fnc_chestSealCanPhysicalRoll}) then {
    private _actualSide = [_patient, _patient getVariable ["ACME_CS_facing", "front"]] call ACME_fnc_chestSealActualSide;
    if (_actualSide == "back") then {
        _turning = true;
        [_medic, _patient, _bodyPart] call ACME_fnc_stethoscopeEntryFlip;
    };
};
// (Out here on purpose, like the airframe above: an exitWith inside the block ended only the block. The scope opened at
// once, and a moment later the turn said that it had failed and gave the chest away under the open scope.)
if (_turning) exitWith {};

[_patient, "activity", "STR_ACM_breathing_Stethoscope_ActionLog", [[_medic, false, true] call ace_common_fnc_getName]] call ace_medical_treatment_fnc_addToLog;

[[_medic, _patient, _bodyPart], {  // on start.
    params ["_medic", "_patient", "_bodyPart"];

    // Clinical UI first. The scope is the treatment; provider/patient animation is presentation.
    // Base ACM creates the stethoscope dialog directly from this callback. Keep that invariant so an
    // animation or locality problem can never consume the click before the minigame exists.
    createDialog "ACM_breathing_Stethoscope_Dialog";
    private _display = findDisplay 81000;
    if (isNull _display) exitWith {
        ACM_core_ContinuousAction_Active = false;
        ["Unable to open auscultation display.", 2, _medic] call ace_common_fnc_displayTextStructured;
    };
    uiNamespace setVariable ["ACM_breathing_Stethoscope_DLG", _display];
    [_display, _patient, _medic] call ACME_fnc_stethoscopeInit;

    [_patient,"stethoscopeLungs",[[_patient] call ACME_fnc_clinicalEpoch]] call ACME_fnc_ownerDispatch;

    // Auscultation gets one owner-authoritative patient pose lease for the whole scope session. Elevated and
    // otherwise downed casualties are held directly in the normal face-up rest. There is deliberately no
    // roll-to-back transition here: head elevation already ran its authored lowering sequence before this dialog
    // opened, and an ordinary downed casualty can go straight to the supine rest without the sideways roll theatre.
    // A conscious upright casualty who was not already positioned is not forced to the ground.
    private _lyingRaw = _patient getVariable ["ACM_core_Lying_State", false];
    private _lying = if (_lyingRaw isEqualType true) then {_lyingRaw} else {_lyingRaw > 0};
    private _needsHeldRest = (_patient getVariable ["ACE_isUnconscious", false])
        || {_patient getVariable ["ace_medical_unconscious", false]}
        || {_lying}
        || {_patient getVariable ["ACME_headElevated", false]}
        || {_patient getVariable ["ACME_headElev_Suspended", false]}
        || {(stance _patient) == "PRONE"};
    private _actualSide = [_patient, _patient getVariable ["ACME_CS_facing", "front"]] call ACME_fnc_chestSealActualSide;
    private _canHoldPatient = [_patient] call ACME_fnc_chestSealCanPhysicalRoll;
    if (_needsHeldRest && {_canHoldPatient} && {isNull objectParent _patient}) then {
        private _serial = (missionNamespace getVariable ["ACME_stethPatientAnimSerial", 0]) + 1;
        missionNamespace setVariable ["ACME_stethPatientAnimSerial", _serial];
        private _token = format ["steth:%1:%2:%3:%4", clientOwner, netId _medic, netId _patient, _serial];
        private _hold = if (_actualSide == "back") then {
            missionNamespace getVariable ["ACME_uncon_faceDown", "ace_medical_engine_uncon_anim_1"]
        } else {
            missionNamespace getVariable ["ACME_uncon_faceUp", "ACM_LyingState"]
        };
        private _anim = ["", _hold] select ((toLowerANSI animationState _patient) != (toLowerANSI _hold));
        [_patient, _anim, 2, "stethoscope", _medic, 1.6, 4, _token] call ACME_fnc_patientAnimRequest;
        _medic setVariable ["ACME_stethPatientAnimLease", [_patient, _token, CBA_missionTime + 0.65], false];
    } else {
        // Awake/mobile prone patients can be viewed posteriorly, but auscultation must not seize their animation.
        _medic setVariable ["ACME_stethPatientAnimLease", [], false];
    };

    // Reduce surrounding audio while the scope is in use. The chest sounds play on the UI channel,
    // which ACE's hearing mix does not lower. ACE applies the value on its own volume update; closing the
    // scope recomputes hearing from the wearer's gear (stethoscopeClose and on cancel).
    ace_hearing_volumeAttenuation = 0.1;
    [(localize "STR_ACE_Volume_Lowered"), 1.5, _medic] call ace_common_fnc_displayTextStructured;

    private _initialSide = [_patient, _patient getVariable ["ACME_CS_facing", "front"]] call ACME_fnc_chestSealActualSide;
    [_display, _initialSide] call ACME_fnc_stethoscopeSetView;
    private _ctrlText = _display displayCtrl 81001;
    _ctrlText ctrlSetText format ["%1 (%2)", [_patient, false, true] call ace_common_fnc_getName, (localize "STR_ACE_medical_gui_Torso")];
}, {  // on cancel.
    params ["_medic", "_patient", "_bodyPart"];

    // Release only this provider's animation token. A second provider auscultating the same casualty keeps their
    // own lease and therefore cannot be interrupted by this dialog closing.
    private _lease = _medic getVariable ["ACME_stethPatientAnimLease", []];
    if ((count _lease) >= 2) then {
        private _leasePatient = _lease param [0, objNull];
        private _leaseToken = _lease param [1, ""];
        if (!isNull _leasePatient && {_leaseToken != ""}) then {
            [_leasePatient, _leaseToken] call ACME_fnc_patientAnimRelease;
        };
    };
    _medic setVariable ["ACME_stethPatientAnimLease", [], false];

    if !(isNull findDisplay 81000) then {
        closeDialog 0;
    };

    ["STR_ACM_breathing_Stethoscope_Stopped", 1.5, _medic] call ace_common_fnc_displayTextStructured;

    [-1] call ace_hearing_fnc_updateHearingProtection;
}, {  // per frame.
    params ["_medic", "_patient", "_bodyPart"];

    // CPR is a higher-order chest maneuver. If another provider starts compressions, retire auscultation instead
    // of letting the two procedures fight over the patient.
    if ([_patient] call ACM_core_fnc_cprActive) exitWith {
        ACM_core_ContinuousAction_Active = false;
    };

    // Refresh the lease without replaying an animation when the casualty is already face-up. This is the critical
    // multiplayer guard: repeated providers may request the same posture, but only the current owner token can
    // refresh it, and no 0.6-second animation restart loop is created under the auscultation camera.
    private _display = findDisplay 81000;
    private _lease = _medic getVariable ["ACME_stethPatientAnimLease", []];
    if (!isNull _display
        && {!(_display getVariable ["ACME_stethFlipActive",false])}
        && {(count _lease) >= 3}
        && {CBA_missionTime >= (_lease param [2, 0])}) then {
        private _leasePatient = _lease param [0, objNull];
        private _leaseToken = _lease param [1, ""];
        if (!isNull _leasePatient && {_leasePatient isEqualTo _patient} && {_leaseToken != ""}) then {
            private _view = _display getVariable ["ACME_stethView","front"];
            private _hold = if (_view == "back") then {
                missionNamespace getVariable ["ACME_uncon_faceDown", "ace_medical_engine_uncon_anim_1"]
            } else {
                missionNamespace getVariable ["ACME_uncon_faceUp", "ACM_LyingState"]
            };
            private _anim = ["", _hold] select ((toLowerANSI animationState _patient) != (toLowerANSI _hold));
            [_patient, _anim, 2, "stethoscope", _medic, 1.6, 4, _leaseToken] call ACME_fnc_patientAnimRequest;
            _lease set [2, CBA_missionTime + 0.65];
            _medic setVariable ["ACME_stethPatientAnimLease", _lease, false];
        };
    };

    // The dialog owns its own cursor/audio PFH. This controller retains only treatment validity, CPR exclusion
    // and the casualty animation lease.
}, false, 81000] call ACME_fnc_beginStethoscopeAction;
