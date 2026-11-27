#include "..\script_component.hpp"
#include "..\UseBVM_defines.hpp"
/*
 * Author: Blue
 * Use BVM on patient.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 * 2: Use Oxygen <BOOL>
 * 3: Using Portable Oxygen <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorObject, false, false] call ACM_breathing_fnc_useBVM;
 *
 * Public: No
 */

params ["_medic", "_patient", ["_useOxygen", false], ["_portableOxygen", false], ["_grant", []]];
if (isMultiplayer && {_grant isEqualTo []}) exitWith {["bvm",_medic,_patient,[_useOxygen,_portableOxygen]] call ACME_fnc_resusRequest;};

if (isNull _medic || {isNull _patient} || {!local _medic} || {!alive _medic}
    || {!([_medic] call ACEFUNC(common,isAwake))}
    || {missionNamespace getVariable [QEGVAR(core,ContinuousAction_Active), false]}
    || {_grant isEqualTo [] && {!([_medic, _patient, true] call FUNC(canUseBVM))}}) exitWith {};
private _reserved = _patient getVariable [QGVAR(BVM_Medic), objNull];
if (_grant isEqualTo [] && {[_reserved, _patient] call FUNC(bvmSessionValid)}) exitWith {
    [LLSTRING(BVM_Already), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
};

// Recover a dead, disconnected or abandoned provider reservation before a new start.
private _oldSession = _patient getVariable [QGVAR(BVM_session), []];
if (_grant isEqualTo []) then {[_reserved, _patient, _oldSession param [1, -1]] call FUNC(bvmRelease);};

// A provider-supported Semi-Fowler has no prop and cannot survive the supporting provider yielding to BVM.
// Supported backpack/carrier Semi-Fowler is compatible with BVM and is intentionally left elevated.
if ((_patient getVariable ["ACME_headElevated", false])
    && {_patient getVariable ["ACME_headElev_manualUnsupported", false]}) then {
    [_patient, "headElevStop", [_medic, _patient, false, false]] call ACME_fnc_ownerDispatch;
};

// BVM outranks Direct Pressure for provider animation and clinical hand use, but it must not destroy the
// persistent pressure episode. Yield the same-provider/same-patient hold before BVM takes ownership; the DP PFH
// keeps the episode alive without its marker/pose and resumes it only after the real native BVM/CPR lifetime ends.
private _dpSamePatient = (_medic getVariable ["ACME_DP_Active", false])
    && {(_medic getVariable ["ACME_DP_Patient", objNull]) isEqualTo _patient};
if (_dpSamePatient) then {
    _medic setVariable ["ACME_DP_Paused", true, false];
    _medic setVariable ["ACME_DP_PauseTreatmentClass", "usebvm", false];
    _medic setVariable ["ACME_dah_gen", (_medic getVariable ["ACME_dah_gen", 0]) + 1, false];
    _medic setVariable ["ACME_DP_InPose", false, false];
    _medic setVariable ["ACME_DP_IdleStart", CBA_missionTime, false];
    _medic setVariable ["ACME_DP_LastPoseAssert", 0, false];
};

[[_medic, _patient, "head", [_useOxygen, _portableOxygen, -1, _grant]], { // On Start
    params ["_medic", "_patient", "_bodyPart", "_extraArgs"];
    _extraArgs params ["_useOxygen", "_portableOxygen"];

    private _epoch = missionNamespace getVariable ["ACM_core_ContinuousAction_Epoch", -1];
    _extraArgs set [2, _epoch];
    _extraArgs set [4,serverTime+5];
    GVAR(BVM_LocalSession) = [_medic, _patient, _epoch];
    GVAR(BVM_LocalGrant) = +(_extraArgs param [3,[]]);

    // 1.2.3: a successful BVM start completes any CPR -> BVM chest-access handoff.
    private _chestHandoff = _medic getVariable ["ACME_chestAccessManeuverHandoff", []];
    if ((_chestHandoff param [0, objNull, [objNull]]) isEqualTo _patient) then {
        _medic setVariable ["ACME_chestAccessManeuverHandoff", [], false];
    };

    _medic setVariable [QGVAR(BVM_patient), _patient, true];
    _medic setVariable [QGVAR(BVM_epoch), _epoch, true];
    if (_extraArgs param [3,[]] isEqualTo []) then {_patient setVariable [QGVAR(BVM_session), [_medic, _epoch], true];};
    [QGVAR(bvmTrack), [_medic, _patient, _epoch, _extraArgs param [3,[]]]] call CBA_fnc_serverEvent;

    "ACM_UseBVM" cutRsc ["RscUseBVM", "PLAIN", 0, false];

    if (_extraArgs param [3,[]] isEqualTo []) then {_patient setVariable [QGVAR(BVM_Medic), _medic, true];};

    GVAR(BVMTarget) = _patient;
    GVAR(BVMActive) = false;
    GVAR(CPRActive) = false;

    GVAR(SwapToCPR) = false;

    GVAR(BVM_OxygenActive) = _useOxygen;
    GVAR(BVM_PortableOxygen) = _portableOxygen;

    if (_extraArgs param [3,[]] isEqualTo []) then {_patient setVariable [QGVAR(BVM_ConnectedOxygen), _useOxygen, true];};

    GVAR(BVM_BreathCount) = 0;

    GVAR(BVMTarget_Intubated) = ((_patient getVariable [QEGVAR(airway,AirwayItem_Oral), ""]) == "SGA");

    // B127: BVM used to install these handlers before beginContinuousAction had accepted the session. A rejected
    // start therefore leaked live mouse handlers, and an old BVM handler could later clear the global continuous
    // action gate while CPR, head tilt or another maneuver was running. Install them only from On Start, after the
    // controller has assigned this session's epoch, and make every handler generation-aware.
    {
        private _oldID = missionNamespace getVariable [_x, -1];
        if (!(_oldID isEqualTo -1) && {!(_oldID isEqualTo "")}) then {[_oldID, "keydown"] call CBA_fnc_removeKeyHandler;};
    } forEach [
        "ACM_breathing_BVMCancel_MouseID",
        "ACM_breathing_BVMToggle_MouseID",
        "ACM_breathing_BVMSwap_MouseID"
    ];

    private _cancelCode = compile format [
        "if ((missionNamespace getVariable ['ACM_core_ContinuousAction_Epoch', -2]) != %1) exitWith {false}; missionNamespace setVariable ['ACM_core_ContinuousAction_Active', false]; false",
        _epoch
    ];
    GVAR(BVMCancel_MouseID) = [0xF0, [false, false, false], _cancelCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

    private _toggleCode = compile format [
        "if ((missionNamespace getVariable ['ACM_core_ContinuousAction_Epoch', -2]) != %1) exitWith {false}; private _t = missionNamespace getVariable ['ACM_breathing_BVMTarget', objNull]; if (isNull _t) exitWith {false}; if (isMultiplayer) exitWith {private _m=(call ACME_fnc_controlledProvider); private _s=_m getVariable ['ACME_resusToken_bvm',[]]; if (count _s==6) then {[_t,'resus',['toggle','bvm',_m,_s select 1,_s select 2,_s select 3,_s select 4,_s select 5,serverTime,[]]] call ACME_fnc_ownerDispatch;}; false}; if ((_t getVariable ['ACM_breathing_BVM_provider', objNull]) isEqualTo objNull) then {_t setVariable ['ACM_breathing_BVM_provider', (call ACME_fnc_controlledProvider), true];} else {_t setVariable ['ACM_breathing_BVM_provider', objNull, true];}; false",
        _epoch
    ];
    GVAR(BVMToggle_MouseID) = [0xF1, [false, false, false], _toggleCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

    private _swapCode = compile format [
        "if ((missionNamespace getVariable ['ACM_core_ContinuousAction_Epoch', -2]) != %1) exitWith {false}; private _t = missionNamespace getVariable ['ACM_breathing_BVMTarget', objNull]; if (isNull _t) exitWith {false}; if (isNull (_t getVariable ['ACM_breathing_BVM_provider', objNull]) && {isNull (_t getVariable ['ACM_circulation_CPR_Medic', objNull])}) then {missionNamespace setVariable ['ACM_breathing_SwapToCPR', true]; missionNamespace setVariable ['ACM_core_ContinuousAction_Active', false];}; false",
        _epoch
    ];
    GVAR(BVMSwap_MouseID) = [0xF2, [false, false, false], _swapCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

    private _display = uiNamespace getVariable ["ACM_UseBVM", displayNull];
    private _ctrlTopText = _display displayCtrl IDC_USEBVM_TOPTEXT;
    private _ctrlText = _display displayCtrl IDC_USEBVM_TEXT;

    // A BVM session remains an active ventilation session during CPR. The old non-SGA branch deliberately did
    // not register BVM_provider when CPR was running, creating a visual "assist" state that delivered no breaths.
    // Keep compressor and ventilator ownership independent instead.
    private _assisting = [_patient] call EFUNC(core,cprActive);
    GVAR(CPRActive) = _assisting;
    private _state = _extraArgs param [3,[]];
    if (_state isEqualTo []) then {_patient setVariable [QGVAR(BVM_provider), _medic, true];} else {
        [_patient,"resus",["activate","bvm",_medic,_state select 1,_state select 2,_state select 3,_state select 4,_epoch,serverTime,[_useOxygen]]] call ACME_fnc_ownerDispatch;
        ACME_bvmActivateUntil = CBA_missionTime + 6;
        ACME_bvmActivateNext = CBA_missionTime + 0.5;
    };
    GVAR(BVMActive) = true;
    [LLSTRING(BVM_Stop), LLSTRING(BVM_Pause), ""] call ACEFUNC(interaction,showMouseHint);

    if (_assisting) then {
        if !(GVAR(BVM_OxygenActive)) then {
            _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM_Assist);
        } else {
            _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM_AssistOxygen);
        };
    } else {
        if (GVAR(BVM_OxygenActive)) then {
            _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM_Oxygen);
        } else {
            _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM);
        };
    };

    _medic setVariable [QGVAR(isUsingBVM), ([_patient] call EFUNC(core,bvmActive)), true];

    _ctrlText ctrlSetText ([_patient, false, true] call ACEFUNC(common,getName));

    GVAR(BVM_NextBreath) = (CBA_missionTime + 2);
    GVAR(BVM_BreathCount) = 0;

    // A Pocket BVM still in its canister is opened and put together now, right before the first breaths: the
    // first breath waits for it. ("have a small prompt when first unpackaging it that says that it's being
    // assembled only upon and right before initially giving breaths", 2026-11-23.)
    // The canister is taken from wherever ACE's treatment found it (the medic's gear, or the casualty's or the
    // vehicle's when shared equipment is allowed: ace_medical_treatment_fnc_useItem, which handles whose machine),
    // and the assembled bag goes into the medic's gear, or to the ground beside him if it is full (said so).
    private _assembled = ["ACME_PocketBVM", "ACME_BVM"];
    if ((items _medic) findIf {_x in _assembled} < 0 && {(items _patient) findIf {_x in _assembled} < 0}) then {
        private _used = [_medic, _patient, ["ACME_PocketBVM_Stored"]] call ACEFUNC(medical_treatment,useItem);
        if ((_used param [1, ""]) == "ACME_PocketBVM_Stored") then {
            private _inGear = ([_medic, "ACME_PocketBVM"] call ACEFUNC(common,addToInventory)) param [0, false];
            private _text = LLSTRING(PocketBVM_Assembling);
            if (!_inGear) then {_text = _text + "<br/>" + LLSTRING(PocketBVM_OnGround);};
            [_text, 5, _medic] call ACEFUNC(common,displayTextStructured);
            GVAR(BVM_NextBreath) = CBA_missionTime + (missionNamespace getVariable ["ACME_pbvmAssembleSeconds", 6]);
        };
    };
    // The provider's breathing pose and what everyone sees of the bag, mask and oxygen (B398).
    [_medic, _patient, "start", serverTime + (GVAR(BVM_NextBreath) - CBA_missionTime), _useOxygen] call ACME_fnc_bvmPose;

    if (GVAR(BVMActive)) then {
        [_patient, "activity", LSTRING(BVM_ActionLog_Start), [[_medic, false, true] call ACEFUNC(common,getName)]] call ACEFUNC(medical_treatment,addToLog);
    };

    if (EGVAR(circulation,SwapToBVM)) then {
        EGVAR(circulation,SwapToBVM) = false;
    } else {
        [LLSTRING(BVM_Started), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
    };
}, { // On cancel
    params ["_medic", "_patient", "_bodyPart", "_extraArgs"];
    _extraArgs params ["_useOxygen", "_portableOxygen"];

    private _epoch = _extraArgs param [2, -1];
    private _swapToCPR = missionNamespace getVariable [QGVAR(SwapToCPR), false];
    [_medic, _patient, "stop", _swapToCPR] call ACME_fnc_bvmPose;

    // Preserve the open-chest lease across the deliberate 0.1 s BVM -> CPR handoff. The bounded token lets the
    // existing lease watchdog restore the carrier if CPR fails to take ownership.
    if (_swapToCPR && {!isNull _medic} && {!isNull _patient} && {local _medic} && {alive _medic}
        && {_medic isEqualTo (call ACME_fnc_controlledProvider)} && {[_medic] call ACEFUNC(common,isAwake)}
        && {(missionNamespace getVariable [QGVAR(BVM_LocalSession), []]) isEqualTo [_medic, _patient, _epoch]}) then {
        // A supported Semi-Fowler BVM -> CPR swap has to lower the casualty once before compressions begin.
        // Keep the existing chest-access lease alive through that authored 1.4 s release so the carrier is not
        // restored and immediately removed again during the handoff.
        // B403: the hand-over must outlast the wait before compressions start (ACME_bvmSwapDelay, set by the pose's
        // "stop" above: 1.45 s while the provider's hands come back from the bag). With 1.00 s the lease ran out in
        // between, the carrier went back on during the compressions, and the next swap had to take it off again.
        private _handoffSec = (missionNamespace getVariable ["ACME_bvmSwapDelay", 0.1])
            + ([1.00, 2.50] select (_patient getVariable ["ACME_headElevated", false]));
        _medic setVariable ["ACME_chestAccessManeuverHandoff", [_patient, CBA_missionTime + _handoffSec], false];
        [_patient, "chestAccessManeuverHandoff", [_handoffSec]] call ACME_fnc_ownerDispatch;
    };

    if !([_medic, _patient, _epoch, _extraArgs param [3,[]]] call FUNC(bvmCleanupLocal)) exitWith {};
    // Death/respawn/locality loss releases ownership without reopening menus on the replacement player.
    if (isNull _medic || {isNull _patient} || {!local _medic} || {!alive _medic}
        || {!(_medic isEqualTo (call ACME_fnc_controlledProvider))} || {!([_medic] call ACEFUNC(common,isAwake))}) exitWith {};

    [_patient, "activity", LLSTRING(BVM_ActionLog_Stop), [[_medic, false, true] call ACEFUNC(common,getName), GVAR(BVM_BreathCount)]] call ACEFUNC(medical_treatment,addToLog);

    closeDialog 0;

    if (_swapToCPR) then {
        EGVAR(core,ContinuousAction_ForceOpenMenu) = false;
        // B256: the BVM->CPR handoff also belongs to a particular provider locality
        // generation. A fast away/back transfer can preserve the treatment epoch
        // and local=true while leaving the old delayed callback in the queue.
        private _localityEpoch = _medic getVariable ["ACME_providerLocalityEpoch", 0];
        // B128: this handoff used to fire unconditionally 0.1 s after BVM teardown. If another continuous action
        // started in that gap, the old BVM callback could inject CPR into the new maneuver. Carry the generation
        // which actually owned this BVM and abandon the handoff if anything newer has taken the controller.
        [{
            params ["_medic", "_patient", "_epoch", "_localityEpoch"];
            if ((missionNamespace getVariable ["ACM_core_ContinuousAction_Epoch", -2]) != _epoch
                || {(_medic getVariable ["ACME_providerLocalityEpoch", 0]) != _localityEpoch}
                || {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}
                || {isNull _medic} || {isNull _patient} || {!local _medic} || {!alive _medic}
                || {!(_medic isEqualTo (call ACME_fnc_controlledProvider))} || {!([_medic] call ACEFUNC(common,isAwake))}
                || {!([_medic,_patient] call ACME_fnc_patientInteractionContact)}) exitWith {};
            [LLSTRING(BVM_SwappedToCPR), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
            if (vest _patient != "" && {isNull objectParent _patient}) then {
                // Only CPR needs the carrier removed. Existing open-chest swaps keep their direct path.
                [_medic, _patient, "Body", "CPR"] call ACEFUNC(medical_treatment,treatment);
            } else {
                [_medic, _patient] call EFUNC(circulation,beginCPR);
            };
        }, [_medic, _patient, _epoch, _localityEpoch], missionNamespace getVariable ["ACME_bvmSwapDelay", 0.1]] call CBA_fnc_waitAndExecute;
    } else {
        [LLSTRING(BVM_Stopped), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
        [QEGVAR(core,openMedicalMenu), _patient] call CBA_fnc_localEvent;
    };

    GVAR(BVMTarget) = objNull;
}, { // PerFrame
    params ["_medic", "_patient", "_bodyPart", "_extraArgs"];
    _extraArgs params ["_useOxygen", "_portableOxygen"];

    if ((_patient getVariable [QGVAR(BVM_provider),objNull]) isEqualTo _patient
        && {serverTime >= (_extraArgs param [4,-1])}) exitWith {EGVAR(core,ContinuousAction_Active)=false;};
    private _grant = _extraArgs param [3,[]];
    if (!(_grant isEqualTo []) && {
        (_grant select 2) != ([_patient] call ACME_fnc_clinicalEpoch)
        || {serverTime >= (_extraArgs param [4,-1]) && {
            (_patient getVariable [QGVAR(BVM_session),[]]) isNotEqualTo [_medic,_extraArgs param [2,-1]]
        }}
    }) exitWith {EGVAR(core,ContinuousAction_Active)=false;};

    // B398: the casualty's owner can refuse the first "activate" because the provider is being fixed to the casualty
    // in that same frame and, for a moment, the server has him at the map's origin (5.7 km off, measured in a
    // dedicated-server test): breaths then never started. Ask again every half second for the first seconds.
    if (_grant isNotEqualTo [] && {!((_patient getVariable [QGVAR(BVM_provider), objNull]) isEqualTo _medic)}
        && {CBA_missionTime < (missionNamespace getVariable ["ACME_bvmActivateUntil", 0])}
        && {CBA_missionTime >= (missionNamespace getVariable ["ACME_bvmActivateNext", 0])}) then {
        missionNamespace setVariable ["ACME_bvmActivateNext", CBA_missionTime + 0.5];
        [_patient,"resus",["activate","bvm",_medic,_grant select 1,_grant select 2,_grant select 3,_grant select 4,_extraArgs param [2,-1],serverTime,[_useOxygen]]] call ACME_fnc_ownerDispatch;
    };

    private _updateMouseHint = false;
    private _updateText = false;

    if ((([_patient] call EFUNC(core,cprActive)) isNotEqualTo GVAR(CPRActive))
        || {([_patient] call EFUNC(core,bvmActive)) isNotEqualTo GVAR(BVMActive)}) then {
        _updateMouseHint = true;
        _updateText = true;
    };

    if ((_patient getVariable [QGVAR(BVM_ConnectedOxygen), false]) isNotEqualTo GVAR(BVM_OxygenActive)) then {
        GVAR(BVM_OxygenActive) = (_patient getVariable [QGVAR(BVM_ConnectedOxygen), false]);
        _updateText = true;
        [_medic, _patient, "oxygen", GVAR(BVM_OxygenActive)] call ACME_fnc_bvmPose;
    };

    if (_updateMouseHint) then {
        // Re-evaluate the two independent roles. CPR never suppresses a valid BVM provider and BVM never suppresses
        // a valid compressor; the hint only controls this provider's BVM pause/resume state.
        GVAR(CPRActive) = [_patient] call EFUNC(core,cprActive);
        if ([_patient] call EFUNC(core,bvmActive)) then { // Active BVM
            [LLSTRING(BVM_Continued), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
            [LLSTRING(BVM_Stop), LLSTRING(BVM_Pause), ""] call ACEFUNC(interaction,showMouseHint);
            GVAR(BVMActive) = true;
            GVAR(BVM_NextBreath) = CBA_missionTime + 1;
            [_medic, _patient, "resume", serverTime + 1] call ACME_fnc_bvmPose;
        } else { // Paused BVM
            [LLSTRING(BVM_Paused), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
            [LLSTRING(BVM_Stop), LLSTRING(BVM_Continue), (["", LLSTRING(BVM_SwapToCPR)] select (isNull (_patient getVariable [QEGVAR(circulation,CPR_Medic), objNull])))] call ACEFUNC(interaction,showMouseHint);
            GVAR(BVMActive) = false;
            [_medic, _patient, "pause"] call ACME_fnc_bvmPose;
        };
        _medic setVariable [QGVAR(isUsingBVM), ([_patient] call EFUNC(core,bvmActive)), true];
    };

    if (_updateText) then {
        private _display = uiNamespace getVariable ["ACM_UseBVM", displayNull];
        private _ctrlTopText = _display displayCtrl IDC_USEBVM_TOPTEXT;

        if ([_patient] call EFUNC(core,cprActive)) then {
            if !(_patient getVariable [QGVAR(BVM_ConnectedOxygen), false]) then {
                _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM_Assist);
            } else {
                _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM_AssistOxygen);
            };
        } else {
            if !(_patient getVariable [QGVAR(BVM_ConnectedOxygen), false]) then {
                _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM);
            } else {
                _ctrlTopText ctrlSetText LLSTRING(BVM_UsingBVM_Oxygen);
            };
        };
    };

    if ((_patient getVariable [QGVAR(BVM_provider), objNull]) isEqualTo _medic) then {
        if !([_medic, _patient, true] call FUNC(canUseBVM)) exitWith {
            EGVAR(core,ContinuousAction_Active) = false;
        };

        if (GVAR(BVM_NextBreath) < CBA_missionTime) then {
            GVAR(BVM_NextBreath) = (GVAR(BVM_NextBreath) + 6) max (CBA_missionTime + 3);
            playSound3D [QPATHTO_R(sound\bvm_squeeze.wav), _patient, false, getPosASL _patient, 12, 1, 12]; // 1.227s
            GVAR(BVM_BreathCount) = GVAR(BVM_BreathCount) + 1;
            if (GVAR(BVM_BreathCount) > 1 && (GET_AIRWAYSTATE(_patient) > 0)) then {
                // Oxygen physiology consumes these timestamps on the casualty owner. Never stamp them with the
                // provider client's mission clock; one owner-routed event per delivered breath is sufficient.
                private _state = _extraArgs param [3,[]];
                if (_state isEqualTo []) then {
                    [_patient, "bvmBreath", [_patient getVariable [QGVAR(BVM_ConnectedOxygen), false]]] call ACME_fnc_ownerDispatch;
                } else {
                    [_patient, "bvmBreath", [_patient getVariable [QGVAR(BVM_ConnectedOxygen), false],_medic,_state,GVAR(BVM_BreathCount),serverTime]] call ACME_fnc_ownerDispatch;
                };
            };

            if (GVAR(BVM_PortableOxygen)) then {
                private _success = [_medic] call FUNC(useOxygenTankReserve);
                if !(_success) then {
                    [LLSTRING(BVM_UsingBVM_OxygenTankDepleted), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                    private _state = _extraArgs param [3,[]];
                    if (_state isEqualTo []) then {_patient setVariable [QGVAR(BVM_ConnectedOxygen), false, true];} else {
                        [_patient,"resus",["oxygen","bvm",_medic,_state select 1,_state select 2,_state select 3,_state select 4,_state select 5,serverTime,[false]]] call ACME_fnc_ownerDispatch;
                    };
                    GVAR(BVM_PortableOxygen) = false;
                };
            };
        };
    };
}, true] call EFUNC(core,beginContinuousAction);
