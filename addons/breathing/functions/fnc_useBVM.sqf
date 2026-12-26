#include "..\script_component.hpp"
#include "..\UseBVM_defines.hpp"
// Each click plays the original recording once. The input cooldown is independent of its length.
#define BVM_BREATH_COOLDOWN 2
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
// v1.4.1.2: no bagging while anyone works on the airway (intubation, adjuncts, suction, surgical airway, head tilt);
// says why and starts nothing (ACME_fnc_airwayConflict). Checked where the provider starts, before the server grant.
private _airwayWhy = "";
if (_grant isEqualTo [] && {!isNull _medic} && {local _medic} && {!isNull _patient} && {!isNil "ACME_fnc_airwayConflict"}) then {
    _airwayWhy = ["check", _medic, _patient, "UseBVM"] call ACME_fnc_airwayConflict;
};
if (_airwayWhy != "") exitWith {[_airwayWhy, 2.5, _medic] call ACEFUNC(common,displayTextStructured);};
if (isMultiplayer && {_grant isEqualTo []}) exitWith {["bvm",_medic,_patient,[_useOxygen,_portableOxygen]] call ACME_fnc_resusRequest;};

if (isNull _medic || {isNull _patient} || {!local _medic} || {!alive _medic}
    || {!([_medic] call ACEFUNC(common,isAwake))}
    || {missionNamespace getVariable [QEGVAR(core,ContinuousAction_Active), false]}
    || {_grant isEqualTo [] && {!([_medic, _patient, true] call FUNC(canUseBVM))}}) exitWith {};
private _reserved = _patient getVariable [QGVAR(BVM_Medic), objNull];
// (B443c: his own reservation from a session that has ended here is released below, not refused)
if (_grant isEqualTo [] && {!(_reserved isEqualTo _medic && {(missionNamespace getVariable [QGVAR(BVM_LocalSession), []]) isEqualTo []})}
    && {[_reserved, _patient] call FUNC(bvmSessionValid)}) exitWith {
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

// Bagging takes both hands too: an IV bag he holds up comes down by itself (as in ACM circulation's beginCPR, 2026-12-24)
if (_medic getVariable ["ACME_hang_Active", false]) then {
    [true, _medic] call ACME_fnc_hangBagStop;
    ["Both hands on the mask. Bag lowered.", 2, _medic] call ACEFUNC(common,displayTextStructured);
};

// B440: at a Talon docked on the wheeled carrier he bags standing (ACME_fnc_bvmPose): the hold does not kneel him first
// (ACM core beginContinuousAction; until B439 he knelt, crouch-walked to the head and stood up there)
private _litterBVM = _patient getVariable ["acme_sked_litter", objNull];
// (B451: nor where the litter is in somebody's hands already: he walks along beside it, ACME_fnc_bvmWalk)
if (!isNull _litterBVM && {!isNil "acme_sked_fnc_holder"} && {([_litterBVM] call acme_sked_fnc_holder) isKindOf "ACME_WheeledLitterCarrier"
    || {missionNamespace getVariable ["ACME_bvm_walkBeside", true] && {missionNamespace getVariable ["ACME_interventionAnimations", true]}
        && {[_medic, _patient, "held"] call ACME_fnc_bvmWalk}}}) then {
    _medic setVariable ["ACME_standEntryUntil", CBA_missionTime + 1];
};
[[_medic, _patient, "head", [_useOxygen, _portableOxygen, -1, _grant]], { // On Start
    params ["_medic", "_patient", "_bodyPart", "_extraArgs"];
    _extraArgs params ["_useOxygen", "_portableOxygen"];

    private _epoch = missionNamespace getVariable ["ACM_core_ContinuousAction_Epoch", -1];
    _extraArgs set [2, _epoch];
    _extraArgs set [4,serverTime+5];
    _extraArgs set [5, getPosWorld _patient];
    _extraArgs set [6, []];
    private _aircraft = objectParent _medic;
    if (!isNull _aircraft && {_aircraft isKindOf "Air"} && {attachedTo _patient isEqualTo _aircraft}
        && {!isNull (_patient getVariable ["acme_sked_litter", objNull])}) then {
        _extraArgs set [6, [_aircraft, _aircraft worldToModel (_patient modelToWorld [0,0,0])]];
    };
    // A window that opens while he walks to the head and kneels (ACE's medical menu coming back after the treatment)
    // is closed instead of ending the bagging ("it says CPR cancelled a window was opened", 2026-11-27: the same
    // happened here, silently, after the controller's own 0.75 s).
    missionNamespace setVariable ["ACME_continuousDialogGraceUntil", diag_tickTime + 5];
    GVAR(BVM_BreathCheck) = [];
    GVAR(BVM_StanceRequest) = "";
    GVAR(BVM_StanceKeys) = [true, true, true];
    GVAR(BVM_StanceNext) = CBA_missionTime + 1;
    GVAR(BVM_BreathMisses) = 0;
    GVAR(BVM_NoAirSaidAt) = -100;
    GVAR(BVM_LocalSession) = [_medic, _patient, _epoch];
    GVAR(BVM_WalkMark) = "";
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

    if (_extraArgs param [3,[]] isEqualTo []) then {
        _patient setVariable [QGVAR(BVM_Medic), _medic, true];
        if (_patient getVariable ["ACME_seizure_motionActive",false]) then {[_patient,false] call ACME_fnc_seizureMotion;};
    };

    GVAR(BVMTarget) = _patient;
    GVAR(BVMActive) = false;
    GVAR(CPRActive) = false;

    GVAR(SwapToCPR) = false;

    private _nrbOn = _patient getVariable ["ACME_nrb_on", false];
    private _nrbSession = "";
    if (_nrbOn && {_patient getVariable ["ACME_nrb_hasO2", false]}) then {
        _nrbSession = _patient getVariable ["ACME_nrb_session", ""];
        if (_nrbSession != "") then {
            _useOxygen = true;
            _portableOxygen = false;
            _extraArgs set [0, true];
            _extraArgs set [1, false];
        };
    };
    _extraArgs set [10, _nrbSession];
    GVAR(BVM_OxygenActive) = _useOxygen;
    if (_useOxygen) then {["ACME_nrbSound", [_patient,true,true]] call CBA_fnc_serverEvent;};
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

    // Manual breaths (2026-11-27: "convert the automatic breathing into manual BVM breaths with left click with a
    // brief cooldown so you cannot just spam click. the cooldown should be the same as the sfx"). Left click asks for
    // one breath (the per-frame part below gives it once BVM_BREATH_COOLDOWN, 2 s, has passed since the last one),
    // right click stops, middle click swaps to compressions. There is no pause any more: not clicking is the pause.
    GVAR(BVM_BreathRequest) = false;
    private _breathCode = compile format [
        "if ((missionNamespace getVariable ['ACM_core_ContinuousAction_Epoch', -2]) != %1) exitWith {false}; missionNamespace setVariable ['ACM_breathing_BVM_BreathRequest', true]; false",
        _epoch
    ];
    GVAR(BVMToggle_MouseID) = [0xF0, [false, false, false], _breathCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

    private _cancelCode = compile format [
        "if ((missionNamespace getVariable ['ACM_core_ContinuousAction_Epoch', -2]) != %1) exitWith {false}; (findDisplay 46) setVariable ['ACME_cancelMouseUp',true]; missionNamespace setVariable ['ACM_core_ContinuousAction_Active', false]; true",
        _epoch
    ];
    GVAR(BVMCancel_MouseID) = [0xF1, [false, false, false], _cancelCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

    private _swapCode = compile format [
        "if ((missionNamespace getVariable ['ACM_core_ContinuousAction_Epoch', -2]) != %1) exitWith {false}; private _t = missionNamespace getVariable ['ACM_breathing_BVMTarget', objNull]; if (isNull _t) exitWith {false}; if ((missionNamespace getVariable ['ACM_breathing_BVM_WalkMark', '']) == 'held') exitWith {false}; if (isNull (_t getVariable ['ACM_circulation_CPR_Medic', objNull])) then {missionNamespace setVariable ['ACM_breathing_SwapToCPR', true]; missionNamespace setVariable ['ACM_core_ContinuousAction_Active', false];}; false",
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
    [LLSTRING(BVM_GiveBreath), LLSTRING(BVM_Stop), (["", LLSTRING(BVM_SwapToCPR)] select (isNull (_patient getVariable [QEGVAR(circulation,CPR_Medic), objNull])))] call ACEFUNC(interaction,showMouseHint);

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

    // Marked for the whole of this session. (2026-12-24, measured on a dedicated server: it was taken from the casualty's
    // provider field, which his machine sets a moment later. It then stayed off, ACE's menus opened during bagging as they do
    // not during compressions, and he could take a litter's handle with the mask still in his hands.)
    _medic setVariable [QGVAR(isUsingBVM), true, true];

    _ctrlText ctrlSetText ([_patient, false, true] call ACEFUNC(common,getName));

    // (the earliest moment for the next breath: now the start, then the end of each breath's cooldown)
    GVAR(BVM_NextBreath) = CBA_missionTime;
    GVAR(BVM_BreathCount) = 0;

    // A Pocket BVM still in its canister is opened and put together now, right before the first breaths: the
    // first breath waits for it. ("have a small prompt when first unpackaging it that says that it's being
    // assembled only upon and right before initially giving breaths", 2026-11-23.)
    // The canister is taken from wherever ACE's treatment found it (the medic's gear, or the casualty's or the
    // vehicle's when shared equipment is allowed: ace_medical_treatment_fnc_useItem, which handles whose machine),
    // and the assembled bag goes into the medic's gear, or to the ground beside him if it is full (said so).
    private _assembled = ["ACME_PocketBVM", "ACME_BVM"];
    _extraArgs set [9, objNull]; // Ground holder if the opened bag did not fit in inventory.
    if !([_medic, _patient, _assembled] call ACEFUNC(medical_treatment,hasItem)) then {
        private _used = [_medic, _patient, ["ACME_PocketBVM_Stored"]] call ACEFUNC(medical_treatment,useItem);
        if ((_used param [1, ""]) == "ACME_PocketBVM_Stored") then {
            ([_medic, "ACME_PocketBVM"] call ACEFUNC(common,addToInventory)) params ["_inGear", "_holder"];
            if (!_inGear) then {_extraArgs set [9, _holder];};
            private _text = LLSTRING(PocketBVM_Assembling);
            if (!_inGear) then {_text = _text + "<br/>" + LLSTRING(PocketBVM_OnGround);};
            [_text, 5, _medic] call ACEFUNC(common,displayTextStructured);
            GVAR(BVM_NextBreath) = CBA_missionTime + (missionNamespace getVariable ["ACME_pbvmAssembleSeconds", 6]);
        };
    };
    // The provider's breathing pose and what everyone sees of the bag, mask and oxygen (B398).
    // (no breath is scheduled: each one comes from a click, "breath" below)
    private _handoff = _medic getVariable ["ACME_bvmFromCPR", []];
    private _atChest = (_handoff param [0, objNull]) isEqualTo _patient && {CBA_missionTime < (_handoff param [1,0])};
    private _waitForPose = !_atChest && {isNull objectParent _medic} && {isNull objectParent _patient}
        && {missionNamespace getVariable ["ACME_interventionAnimations", true]};
    _extraArgs set [7, _waitForPose];
    _extraArgs set [8, []];
    private _placed = _waitForPose || {[_medic, _patient, "start", serverTime + 1e6, _useOxygen] call ACME_fnc_bvmPose};
    if (!_placed) exitWith {
        ["Cannot reach the head from here.", 2, _medic] call ACEFUNC(common,displayTextStructured);
        EGVAR(core,ContinuousAction_Active) = false;
    };
    // his watch comes up, to time the breaths by ("i want the watch to automatically pull up when we are giving
    // breaths", 2026-11-28); it goes when the bagging ends (On cancel, and ACME_fnc_bvmWatch's own look-out)
    [true] call ACME_fnc_bvmWatch;

    if (GVAR(BVMActive)) then {
        [_patient, "activity", LSTRING(BVM_ActionLog_Start), [[_medic, false, true] call ACEFUNC(common,getName)]] call ACEFUNC(medical_treatment,addToLog);
    };

    if (_nrbOn) exitWith {
        EGVAR(circulation,SwapToBVM) = false;
        ["Temporarily removing NRB to perform rescue breaths", 3, _medic] call ACEFUNC(common,displayTextStructured);
    };
    if (EGVAR(circulation,SwapToBVM)) then {
        EGVAR(circulation,SwapToBVM) = false;
    } else {
        // (once a mission: that he can lie down, and get up again, without stopping)
        if (missionNamespace getVariable ["ACME_bvmProneHintShown", false]) then {
            [LLSTRING(BVM_Started), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
        } else {
            ACME_bvmProneHintShown = true;
            [format ["%1<br/>%2", LLSTRING(BVM_Started), LLSTRING(BVM_ProneHint)], 2.5, _medic] call ACEFUNC(common,displayTextStructured);
        };
    };
}, { // On cancel
    params ["_medic", "_patient", "_bodyPart", "_extraArgs"];
    _extraArgs params ["_useOxygen", "_portableOxygen"];
    [false] call ACME_fnc_bvmWatch;

    private _epoch = _extraArgs param [2, -1];
    private _swapToCPR = missionNamespace getVariable [QGVAR(SwapToCPR), false];
    // The oxygen he was bagging with is remembered over a swap to compressions ("fix the O2 line for the BVM as well
    // it's not connected", 2026-11-27: the swap back started the bag without oxygen, whatever it had before).
    // [patient, oxygen on, from his own tank, when]
    if (!isNull _medic) then {
        _medic setVariable ["ACME_bvmSwapOxygen", if (_swapToCPR && {!isNull _patient}) then {
            [_patient, missionNamespace getVariable [QGVAR(BVM_OxygenActive), false], missionNamespace getVariable [QGVAR(BVM_PortableOxygen), false], CBA_missionTime]
        } else {[]}, false];
    };
    [_medic, _patient, "stop", _swapToCPR] call ACME_fnc_bvmPose;
    // What he did before the bagging may have fixed his stance (an IV bag held up lying down, pressure on another casualty),
    // and left the release to the bagging. The bagging fixes none itself, nor do compressions after a swap.
    if (!isNull _medic && {local _medic} && {alive _medic} && {isNull objectParent _medic}) then {_medic setUnitPos "AUTO";};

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
    ["ACME_nrbSound", [_patient,false,true]] call CBA_fnc_serverEvent;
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
        // (B451: when the walk beside a litter ended by itself, he has just been told why: that stays)
        private _told = missionNamespace getVariable ["ACME_bvmWalkWhy", ["", -10]];
        if ((_told select 0) == "" || {CBA_missionTime - (_told select 1) > 0.5}) then {
            [LLSTRING(BVM_Stopped), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
        };
        [QEGVAR(core,openMedicalMenu), _patient] call CBA_fnc_localEvent;
    };

    GVAR(BVMTarget) = objNull;
}, { // PerFrame
    params ["_medic", "_patient", "_bodyPart", "_extraArgs"];
    _extraArgs params ["_useOxygen", "_portableOxygen"];

    if ((_patient getVariable [QGVAR(BVM_provider),objNull]) isEqualTo _patient
        && {serverTime >= (_extraArgs param [4,-1])}) exitWith {EGVAR(core,ContinuousAction_Active)=false;};
    // B451: he walks beside the litter that is carried or wheeled away, and goes on (ACME_fnc_bvmWalk watches over it);
    // no compressions while it is on its way
    private _walkMark = _medic getVariable ["ACME_bvmWalkMark", ""];
    if (_walkMark != "") then {_extraArgs set [5, getPosWorld _patient];};
    if (_walkMark != (missionNamespace getVariable [QGVAR(BVM_WalkMark), ""])) then {
        GVAR(BVM_WalkMark) = _walkMark;
        [LLSTRING(BVM_GiveBreath), LLSTRING(BVM_Stop), (["", LLSTRING(BVM_SwapToCPR)] select (_walkMark != "held" && {isNull (_patient getVariable [QEGVAR(circulation,CPR_Medic), objNull])}))] call ACEFUNC(interaction,showMouseHint);
    };
    // (taken up on a litter that moves already, and still waiting for the casualty to lie still, or on his way to the
    // head: he starts beside it instead)
    if (_walkMark == "" && {(_extraArgs param [6, []]) isEqualTo []} && {(_extraArgs param [5, []]) isNotEqualTo []}
        && {((getPosWorld _patient) distance (_extraArgs select 5)) > 1}
        && {missionNamespace getVariable ["ACME_bvm_walkBeside", true]} && {missionNamespace getVariable ["ACME_interventionAnimations", true]}
        && {[_medic, _patient, "held"] call ACME_fnc_bvmWalk}
        && {[_medic, _patient, "start", serverTime + 1e6, GVAR(BVM_OxygenActive)] call ACME_fnc_bvmPose}) then {
        _extraArgs set [5, getPosWorld _patient];
        _extraArgs set [7, false];
    };
    // The casualty is dragged, carried or driven away on his litter (review 2026-11-27): the provider is held at
    // him and went along in the pose, the bagging still running. More than 1.5 m from where it began ends it.
    private _station = _extraArgs param [6, []];
    private _patientMoved = if (_station isEqualTo []) then {
        isNull objectParent _patient && {(_extraArgs param [5, []]) isNotEqualTo []} && {((getPosWorld _patient) distance (_extraArgs select 5)) > 1.5}
    } else {
        _station params ["_aircraft", "_at"];
        isNull _aircraft || {objectParent _medic isNotEqualTo _aircraft} || {attachedTo _patient isNotEqualTo _aircraft}
            || {(_aircraft worldToModel (_patient modelToWorld [0,0,0])) distance _at > 1.5}
    };
    if (_patientMoved) exitWith {
        ["BVM stopped: the patient was moved.", 2, _medic] call ACEFUNC(common,displayTextStructured);
        EGVAR(core,ContinuousAction_Active) = false;
    };
    private _grant = _extraArgs param [3,[]];
    // Multiplayer (review 2026-11-27): the casualty's owner can drop a breath (too close to the last, late, the
    // provider not where the owner has him). The provider heard the squeeze and counted it. One second after each
    // breath its arrival is checked against the owner's own stamp; two in a row that did not arrive are said.
    private _check = missionNamespace getVariable [QGVAR(BVM_BreathCheck), []];
    if (_check isNotEqualTo [] && {CBA_missionTime >= (_check select 1)}) then {
        GVAR(BVM_BreathCheck) = [];
        if ((_patient getVariable ["ACME_bvm_lastBreathServer", -1e9]) < (_check select 0) - 0.5) then {
            GVAR(BVM_BreathMisses) = GVAR(BVM_BreathMisses) + 1;
            if (GVAR(BVM_BreathMisses) >= 2) then {
                GVAR(BVM_BreathMisses) = 0;
                ["Your breaths are not reaching the patient. Stop and start again.", 2.5, _medic] call ACEFUNC(common,displayTextStructured);
            };
        } else {GVAR(BVM_BreathMisses) = 0;};
    };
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

    if (_extraArgs select 7) then {
        if ([_patient, _extraArgs select 8] call ACME_fnc_resusPoseSettled) then {
            _extraArgs set [7, false];
            if !([_medic, _patient, "start", serverTime + 1e6, GVAR(BVM_OxygenActive)] call ACME_fnc_bvmPose) then {
                ["Cannot reach the head from here.", 2, _medic] call ACEFUNC(common,displayTextStructured);
                EGVAR(core,ContinuousAction_Active) = false;
            };
        };
    };
    if ((_extraArgs select 7) || {!EGVAR(core,ContinuousAction_Active)}) exitWith {GVAR(BVM_BreathRequest) = false;};

    // Going prone, and back up, without stopping ("in the event we start taking fire, we can go prone without having
    // to cancel a bunch of menus", 2026-11-28). His own stance keys: prone toggles, crouch/stand/stance-up brings him
    // up to the kneel, stance-down takes him down. The pose does the rest (ACME_fnc_bvmPose "stance"); a breath is
    // possible again as soon as his hands are back on the bag. A test may set BVM_StanceRequest itself.
    private _stanceKeys = [(inputAction "Prone") > 0, ((inputAction "Crouch") > 0) || {(inputAction "Stand") > 0} || {(inputAction "MoveUp") > 0}, (inputAction "MoveDown") > 0];
    private _stanceWas = missionNamespace getVariable [QGVAR(BVM_StanceKeys), [true, true, true]];
    GVAR(BVM_StanceKeys) = _stanceKeys;
    private _stanceAsk = missionNamespace getVariable [QGVAR(BVM_StanceRequest), ""];
    GVAR(BVM_StanceRequest) = "";
    if (_stanceAsk == "" && {!dialog}) then {
        if ((_stanceKeys select 0) && {!(_stanceWas select 0)}) then {_stanceAsk = "TOGGLE";};
        if ((_stanceKeys select 1) && {!(_stanceWas select 1)}) then {_stanceAsk = "KNEEL";};
        if ((_stanceKeys select 2) && {!(_stanceWas select 2)}) then {_stanceAsk = "PRONE";};
    };
    if (_stanceAsk != "" && {CBA_missionTime >= (missionNamespace getVariable [QGVAR(BVM_StanceNext), 0])}) then {
        if (_stanceAsk == "TOGGLE") then {
            _stanceAsk = ["PRONE", "KNEEL"] select ("PRONE" in (toUpper ((_medic getVariable ["ACME_bvmPose", []]) param [1, ""])));
        };
        if ([_medic, _patient, "stance", _stanceAsk] call ACME_fnc_bvmPose) then {
            GVAR(BVM_StanceNext) = CBA_missionTime + 3.5;
        };
    };

    private _nrbSession = _extraArgs param [10, ""];
    private _nrbFeed = _nrbSession != "" && {_patient getVariable ["ACME_nrb_on", false]}
        && {(_patient getVariable ["ACME_nrb_session", ""]) == _nrbSession}
        && {_patient getVariable ["ACME_nrb_hasO2", false]};
    if (_nrbSession != "" && {!_nrbFeed}) then {
        _extraArgs set [10, ""];
        _extraArgs set [0, false];
        private _claim = _extraArgs param [3, []];
        if (_claim isEqualTo []) then {
            _patient setVariable [QGVAR(BVM_ConnectedOxygen), false, true];
        } else {
            [_patient,"resus",["oxygen","bvm",_medic,_claim select 1,_claim select 2,_claim select 3,_claim select 4,_claim select 5,serverTime,[false]]] call ACME_fnc_ownerDispatch;
        };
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
        ["ACME_nrbSound", [_patient,GVAR(BVM_OxygenActive),true]] call CBA_fnc_serverEvent;
        [_medic, _patient, "oxygen", GVAR(BVM_OxygenActive)] call ACME_fnc_bvmPose;
    };

    if (_updateMouseHint) then {
        // Re-evaluate the two independent roles. CPR never suppresses a valid BVM provider and BVM never suppresses
        // a valid compressor; the hint only controls this provider's BVM pause/resume state.
        GVAR(CPRActive) = [_patient] call EFUNC(core,cprActive);
        GVAR(BVMActive) = [_patient] call EFUNC(core,bvmActive);
        // left: a breath, right: stop, middle: swap to compressions while nobody else compresses
        [LLSTRING(BVM_GiveBreath), LLSTRING(BVM_Stop), (["", LLSTRING(BVM_SwapToCPR)] select (_walkMark != "held" && {isNull (_patient getVariable [QEGVAR(circulation,CPR_Medic), objNull])}))] call ACEFUNC(interaction,showMouseHint);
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

        // One breath per left click, and none before 2 s have passed since the last (BVM_BREATH_COOLDOWN) or before the hands are on the bag (the pose says so; without a pose, at once).
        // A click in between is dropped, not queued: holding or hammering the button gives no more breaths.
        private _asked = missionNamespace getVariable [QGVAR(BVM_BreathRequest), false];
        GVAR(BVM_BreathRequest) = false;
        if (_asked && {CBA_missionTime >= GVAR(BVM_NextBreath)} && {[_medic, _patient, "ready"] call ACME_fnc_bvmPose}) then {
            private _holder = _extraArgs param [9, objNull];
            // (B451: a bag that lay beside him because his kit was full is in his hands as he walks along)
            private _groundBag = !isNull _holder && {_medic distance _holder <= 2 || {_walkMark != ""}}
                && {"ACME_PocketBVM" in itemCargo _holder};
            if (!_groundBag && {!([_medic, _patient, ["ACME_PocketBVM","ACME_BVM"]] call ACEFUNC(medical_treatment,hasItem))}) exitWith {
                EGVAR(core,ContinuousAction_Active) = false;
            };
            GVAR(BVM_NextBreath) = CBA_missionTime + BVM_BREATH_COOLDOWN;
            private _visual = (missionNamespace getVariable ["ACME_bvmVisuals",createHashMap]) getOrDefault [hashValue _patient,[]];
            private _mask = _visual param [1,objNull];
            if (isNull _mask) then {_mask = _visual param [11,objNull];};
            private _mouth = if (isNull _mask) then {eyePos _patient} else {_mask modelToWorldVisualWorld [0,0,0]};
            playSound3D [QPATHTO_R(sound\bvm_squeeze.wav), _patient, false, _mouth, 12, 1, 12];
            GVAR(BVM_BreathCount) = GVAR(BVM_BreathCount) + 1;
            // hands, bag and reservoir squeeze once, on every machine
            [_medic, _patient, "breath", serverTime] call ACME_fnc_bvmPose;
            // (Every squeeze through an open airway counts. The automatic rhythm threw the first one away.)
            if (GET_AIRWAYSTATE(_patient) <= 0 && {CBA_missionTime > GVAR(BVM_NoAirSaidAt) + 8}) then {
                // a deliberate squeeze that meets a closed airway: he feels it (said at most every 8 s)
                GVAR(BVM_NoAirSaidAt) = CBA_missionTime;
                ["The bag is hard to squeeze: no air is going in.", 2.5, _medic] call ACEFUNC(common,displayTextStructured);
            };
            private _connected = _patient getVariable [QGVAR(BVM_ConnectedOxygen), false];
            private _breathOxygen = false;
            if (_connected && {_nrbSession != ""}) then {
                // The shared regulator keeps metering gas on the donor owner during this handoff.
                private _draw = _patient getVariable ["ACME_nrb_drawPending", []];
                _breathOxygen = _nrbFeed && {count _draw < 3 || {CBA_missionTime - (_draw select 2) <= 2}};
            };
            if (_connected && {_nrbSession == ""}) then {
                _breathOxygen = if (GVAR(BVM_PortableOxygen)) then {
                    [_medic] call FUNC(useOxygenTankReserve)
                } else {
                    !_portableOxygen && {[_medic, _patient, "facility", true] call ACME_fnc_bvmOxygenSourceAllowed
                        || {[_medic, _patient, "vehicle"] call ACME_fnc_bvmOxygenSourceAllowed}}
                };
                if (!_breathOxygen) then {
                    if (GVAR(BVM_PortableOxygen)) then {
                        [LLSTRING(BVM_UsingBVM_OxygenTankDepleted), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                    };
                    GVAR(BVM_PortableOxygen) = false;
                    private _state = _extraArgs param [3,[]];
                    if (_state isEqualTo []) then {_patient setVariable [QGVAR(BVM_ConnectedOxygen), false, true];} else {
                        [_patient,"resus",["oxygen","bvm",_medic,_state select 1,_state select 2,_state select 3,_state select 4,_state select 5,serverTime,[false]]] call ACME_fnc_ownerDispatch;
                    };
                };
            };
            if (GET_AIRWAYSTATE(_patient) > 0) then {
                if ((_extraArgs param [3,[]]) isNotEqualTo []) then {GVAR(BVM_BreathCheck) = [serverTime, CBA_missionTime + 1];};
                // Oxygen physiology consumes these timestamps on the casualty owner. Never stamp them with the
                // provider client's mission clock; one owner-routed event per delivered breath is sufficient.
                private _state = _extraArgs param [3,[]];
                if (_state isEqualTo []) then {
                    [_patient, "bvmBreath", [_breathOxygen]] call ACME_fnc_ownerDispatch;
                } else {
                    [_patient, "bvmBreath", [_breathOxygen,_medic,_state,GVAR(BVM_BreathCount),serverTime]] call ACME_fnc_ownerDispatch;
                };
            };


        };
    };
}, true] call EFUNC(core,beginContinuousAction);
