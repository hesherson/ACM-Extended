#include "..\script_component.hpp"
/*
 * Author: Blue
 * Begin CPR
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorTarget] call ACM_circulation_fnc_beginCPR;
 *
 * Public: No
 */

params ["_medic", "_patient", ["_grant", []]];
// The carrier always comes off before compressions. The treatment path (menu, BVM swap) removes it first and then
// calls here with the chest bare; any other caller with a vested casualty is sent through that same preparation.
// The 10 s guard stops a carrier that cannot be removed from bouncing between the two.
if (_grant isEqualTo [] && {!isNull _patient} && {local _medic} && {vest _patient != ""} && {isNull objectParent _patient}
    && {!(_medic getVariable ["ACME_chestAccessPreflightActive", false])}
    && {CBA_missionTime > (_medic getVariable ["ACME_cprVestRouteAt", -100]) + 10}) exitWith {
    _medic setVariable ["ACME_cprVestRouteAt", CBA_missionTime, false];
    [_medic, _patient, "Body", "CPR"] call ACEFUNC(medical_treatment,treatment);
};
if (isMultiplayer && {_grant isEqualTo []}) exitWith {["cpr",_medic,_patient] call ACME_fnc_resusRequest;};

if (isNull _medic || {isNull _patient} || {!local _medic} || {!alive _medic}
    || {!([_medic] call ACEFUNC(common,isAwake))}
    || {_grant isEqualTo [] && {alive _patient && {!IS_UNCONSCIOUS(_patient)}}}
    || {!([_medic,_patient] call ACME_fnc_patientInteractionContact)}) exitWith {};
private _reserved = _patient getVariable [QGVAR(CPR_Medic), objNull];
if (_grant isEqualTo [] && {[_reserved, _patient] call FUNC(cprSessionValid)}) exitWith {
    [LLSTRING(CPR_Already), 2, _medic] call ACEFUNC(common,displayTextStructured);
};

private _oldSession = _patient getVariable [QGVAR(CPR_session), []];
if (_grant isEqualTo []) then {[_reserved, _patient, _oldSession param [1, -1]] call FUNC(cprRelease);};
// Recover this client's interrupted controller before replacing its captured session.
private _localSession = missionNamespace getVariable [QGVAR(CPR_LocalSession), []];
if !(_localSession isEqualTo []) then {_localSession call FUNC(cprCleanupLocal);};

// B128 CPR lifetime ownership. CPR predates ACM's generic continuous-action controller, so it needs its own episode
// token. The old implementation used client-global CPRTarget/loopCPR state from delayed callbacks and installed a
// new AnimDone handler every time compressions resumed. Old handlers could therefore wake up during a later CPR
// episode and repeatedly switchMove the provider back into ACM_CPR. One provider now owns one immutable epoch.
// Keep the sequence on the provider too, so a new owner cannot reuse an old epoch.
private _epoch = if (_grant isEqualTo []) then {1 + ((missionNamespace getVariable [QGVAR(CPR_Epoch), 0]) max (_medic getVariable [QGVAR(CPR_Sequence), 0]))} else {_grant select 5};
// B256: CPR's local episode can survive a fast away/back locality transfer
// between PFH ticks. The provider's locality epoch is separate from CPR_Epoch.
private _localityEpoch = _medic getVariable ["ACME_providerLocalityEpoch", 0];
_medic setVariable [QGVAR(CPR_Sequence), _epoch, true];
GVAR(CPR_Epoch) = _epoch;
_medic setVariable [QGVAR(CPR_Epoch), _epoch, true];
_medic setVariable [QGVAR(CPR_Patient), _patient, true];
_medic setVariable [QGVAR(CPR_StartedEpoch), -1, false];
_medic setVariable [QGVAR(CPR_Loop), false, false];
_medic setVariable [QGVAR(CPR_Cancel), false];
_medic setVariable [QGVAR(CPR_lastSeen), CBA_missionTime, true];
if (_grant isEqualTo []) then {_patient setVariable [QGVAR(CPR_session), [_medic, _epoch], true];};
GVAR(CPR_LocalSession) = [_medic, _patient, _epoch];
GVAR(CPR_LocalGrant) = +_grant;
[QGVAR(cprTrack), [_medic, _patient, _epoch, _grant]] call CBA_fnc_serverEvent;
if !(_grant isEqualTo []) then {[_patient,"resus",["activate","cpr",_medic,_grant select 1,_grant select 2,_grant select 3,_grant select 4,_epoch,serverTime,[]]] call ACME_fnc_ownerDispatch;};

// Synchronously retire input/EH leftovers before installing new handlers. Never leave an old F0/F1/F2 or
// AnimDone callback around to operate on the new CPRTarget.
{
    private _oldID = missionNamespace getVariable [_x, -1];
    if (!(_oldID isEqualTo -1) && {!(_oldID isEqualTo "")}) then {[_oldID, "keydown"] call CBA_fnc_removeKeyHandler;};
} forEach [
    "ACM_circulation_CPRCancel_EscapeID",
    "ACM_circulation_CPRCancel_MouseID",
    "ACM_circulation_CPRToggle_MouseID",
    "ACM_circulation_CPRSwap_MouseID"
];
private _oldAnimEH = _medic getVariable [QGVAR(CPR_AnimEH), -1];
if (_oldAnimEH >= 0) then {_medic removeEventHandler ["AnimDone", _oldAnimEH];};
_medic setVariable [QGVAR(CPR_AnimEH), -1, false];

private _fnc_doCPRAnimation = {
    params ["_medic", "_epoch"];
    if !(missionNamespace getVariable ["ACME_interventionAnimations", true]) exitWith {};
    if (isNull _medic || {!local _medic}
        || {(_medic getVariable [QGVAR(CPR_Epoch), -1]) != _epoch}
        || {!(_medic getVariable [QGVAR(CPR_Loop), false])}) exitWith {};
    [QACEGVAR(common,switchMove), [_medic, (_medic getVariable [QGVAR(CPR_Moves), ["ACME_CPR_In", "ACME_CPR"]]) select 1]] call CBA_fnc_globalEvent;
};

// A reservation keeps chest custody during preparation, but must not deliver compressions before entry finishes.
if (_grant isEqualTo []) then {
    _patient setVariable [QACEGVAR(medical,CPR_provider), objNull, true];
    _patient setVariable [QGVAR(CPR_Medic), _medic, true];
};
_medic setVariable [QGVAR(isPerformingCPR), true, true];

GVAR(CPRTarget) = _patient;
GVAR(CPRActive) = false;
GVAR(BVMActive) = false;
GVAR(MedicHasBVM) = false;
GVAR(MedicHasBVMType) = "";
GVAR(SwapToBVM) = false;

// Native entry is also called directly by the BVM swap, bypassing treatment preflight.
// Keep the pressure episode and its watchdog, but retire its pose before CPR takes the provider's hands.
if ((_medic getVariable ["ACME_DP_Active", false])
    && {(_medic getVariable ["ACME_DP_Patient", objNull]) isEqualTo _patient}) then {
    _medic setVariable ["ACME_DP_Paused", true, false];
    _medic setVariable ["ACME_DP_PauseTreatmentClass", "cpr", false];
    _medic setVariable ["ACME_dah_gen", (_medic getVariable ["ACME_dah_gen", 0]) + 1, false];
    _medic setVariable ["ACME_DP_InPose", false, false];
    _medic setVariable ["ACME_DP_IdleStart", CBA_missionTime, false];
    _medic setVariable ["ACME_DP_LastPoseAssert", 0, false];
};

private _chestHandoff = _medic getVariable ["ACME_chestAccessManeuverHandoff", []];
if ((_chestHandoff param [0, objNull, [objNull]]) isEqualTo _patient) then {
    _medic setVariable ["ACME_chestAccessManeuverHandoff", [], false];
};

private _uniqueItems = [_medic, 0] call ACME_fnc_itemList;
// The Pocket BVM, put together or still in its canister (ACME_PocketBVM_Stored), or a left-over full BVM.
private _itemIndex = _uniqueItems findIf {_x in ["ACME_PocketBVM", "ACME_PocketBVM_Stored", "ACME_BVM"]};
GVAR(MedicHasBVMType) = _uniqueItems param [_itemIndex max 0, ""];
GVAR(MedicHasBVM) = _itemIndex >= 0;
if !(GVAR(MedicHasBVM)) then {GVAR(MedicHasBVMType) = "";};

// Every input callback carries the literal CPR epoch. It resolves the casualty from the provider's episode variable,
// never from the mutable client-global CPRTarget used by the presentation layer.
private _cancelCode = compile format [
    "private _m = (call ACME_fnc_controlledProvider); if (isNull _m || {(_m getVariable ['ACM_circulation_CPR_Epoch', -2]) != %1}) exitWith {false}; _m setVariable ['ACM_circulation_CPR_Loop', false]; _m setVariable ['ACM_circulation_CPR_Cancel', true]; false",
    _epoch
];
GVAR(CPRCancel_EscapeID) = [0x01, [false, false, false], _cancelCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;
GVAR(CPRCancel_MouseID) = [0xF0, [false, false, false], _cancelCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

private _toggleCode = compile format [
    "private _m = (call ACME_fnc_controlledProvider); if (isNull _m || {(_m getVariable ['ACM_circulation_CPR_Epoch', -2]) != %1}) exitWith {false}; if ((_m getVariable ['ACM_circulation_CPR_StartedEpoch', -2]) != %1) exitWith {false}; private _p = _m getVariable ['ACM_circulation_CPR_Patient', objNull]; if (isNull _p) exitWith {false}; if (isMultiplayer) exitWith {private _s=_m getVariable ['ACME_resusToken_cpr',[]]; if (count _s==6) then {[_p,'resus',['toggle','cpr',_m,_s select 1,_s select 2,_s select 3,_s select 4,_s select 5,serverTime,[]]] call ACME_fnc_ownerDispatch;}; false}; private _owner = _p getVariable ['ace_medical_CPR_provider', objNull]; if (isNull _owner) then {_p setVariable ['ace_medical_CPR_provider', _m, true];} else {if (_owner isEqualTo _m) then {_p setVariable ['ace_medical_CPR_provider', objNull, true];};}; false",
    _epoch
];
GVAR(CPRToggle_MouseID) = [0xF1, [false, false, false], _toggleCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

private _swapCode = compile format [
    "private _m = (call ACME_fnc_controlledProvider); if (isNull _m || {(_m getVariable ['ACM_circulation_CPR_Epoch', -2]) != %1}) exitWith {false}; if ((_m getVariable ['ACM_circulation_CPR_StartedEpoch', -2]) != %1) exitWith {false}; private _p = _m getVariable ['ACM_circulation_CPR_Patient', objNull]; if (isNull _p) exitWith {false}; if (isNull (_p getVariable ['ace_medical_CPR_provider', objNull]) && {isNull (_p getVariable ['ACM_breathing_BVM_Medic', objNull])} && {missionNamespace getVariable ['ACM_circulation_MedicHasBVM', false]}) then {missionNamespace setVariable ['ACM_circulation_SwapToBVM', true];}; false",
    _epoch
];
GVAR(CPRSwap_MouseID) = [0xF2, [false, false, false], _swapCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

ACEGVAR(medical_gui,pendingReopen) = false;
if (dialog) then {closeDialog 0;};

// A finite assessment can still own a zero-speed hold when the next maneuver starts.
// Retire that owner before this action takes over, including its observer/JIP freeze.
if (!isNil "ACME_fnc_treatmentPoseStop") then {[_medic] call ACME_fnc_treatmentPoseStop;};
[QACEGVAR(common,setAnimSpeedCoef), [_medic, 1]] call CBA_fnc_globalEvent;

private _notInVehicle = isNull objectParent _medic;
private _initialAnimation = animationState _medic;
private _startDelay = 2;
GVAR(loopCPR) = false;

// B373: authored compressions. Their hands meet the sternum from one place beside the chest only, so the
// provider is brought there while kneeling down: [entry state, loop state], and the slide to the place.
// The place is inside the collision shape of the casualty: a free provider put there is thrown back and knocked
// out (measured in game, 2026-11-17). So the provider is attached to the casualty for the episode, which also
// keeps the hands on the chest if the casualty is moved. fnc_cprCleanupLocal detaches.
private _cprMoves = ["ACME_CPR_In", "ACME_CPR"];
private _alignUntil = 0;
_medic setVariable [QGVAR(CPR_Align), [], false];
_medic setVariable [QGVAR(CPR_Entry), [], false];
// B398: back from the BVM's reach-over at the chest: the provider is still fixed to the casualty at his compression
// place; keep that and go straight into compressions (ACME_fnc_bvmPose "stop").
private _fromBVM = _medic getVariable ["ACME_cprFromBVM", []];
_medic setVariable ["ACME_cprFromBVM", [], false];
_fromBVM = if (((_fromBVM param [0, objNull]) isEqualTo _patient) && {CBA_missionTime < (_fromBVM param [1, 0])}
    && {!isNull attachedTo _medic} && {_notInVehicle}) then {_fromBVM param [2, []]} else {[]};
if (_fromBVM isNotEqualTo []) then {
    _cprMoves = _fromBVM;
    _medic setVariable [QGVAR(CPR_Attached), _patient, false];
    _medic setVariable [QGVAR(CPR_Anchor), attachedTo _medic, false];
    _medic setVariable ["ACME_cprEnterLoop", _epoch, false];
    GVAR(loopCPR) = true;
    _medic setVariable [QGVAR(CPR_Loop), true, false];
};
if (_notInVehicle && {_fromBVM isEqualTo []}) then {
    if (missionNamespace getVariable ["ACME_interventionAnimations", true]) then {
        private _spot = if (isNil QFUNC(cprSpot) || {!isNull attachedTo _medic}) then {[]} else {[_medic, _patient] call FUNC(cprSpot)};
        if (_spot isNotEqualTo []) then {
            _spot params ["_spotPos", "_spotDir", "_spotLoop", "_spotEntry", ["_spotHold", "ACME_CPR_Hold"], ["_spotOut", "ACME_CPR_Out"]];
            _cprMoves = [_spotEntry, _spotLoop, _spotHold, _spotOut];
            // (B385: to what the casualty lies on when he is fixed to it, a litter: a unit attached to something
            // that is itself attached plays its animations at twice their speed, measured in game 2026-11-21:
            // 217 compressions a minute on the Talon II, 111 on the ground and when attached to the litter itself.)
            private _anchor = _patient;
            while {!isNull attachedTo _anchor} do {_anchor = attachedTo _anchor;};
            private _from = _anchor worldToModel (ASLToAGL getPosASL _medic);
            private _to = _anchor worldToModel (ASLToAGL _spotPos);
            _to set [2, _from select 2];
            private _fromDir = (getDir _medic) - (getDir _anchor);
            _alignUntil = CBA_missionTime + 0.9 + ((_from distance2D _to) / 1.4);
            // (twice: after one attachTo + setDir a unit shows facing along what it is attached to for some frames and then turns; done twice it faces right at once, measured in game B403)
            _medic attachTo [_anchor, _from];
            _medic setDir _fromDir;
            _medic attachTo [_anchor, _from];
            _medic setDir _fromDir;
            _medic setVariable [QGVAR(CPR_Attached), _patient, false];
            _medic setVariable [QGVAR(CPR_Anchor), _anchor, false];
            _medic setVariable [QGVAR(CPR_Align), [_epoch, _from, _fromDir, _to, _spotDir - (getDir _anchor), CBA_missionTime + 0.15, _alignUntil], false];
        };
        if (currentWeapon _medic != "") then {[_medic] call ACEFUNC(weaponselect,putWeaponAway);};
        [_medic, "AmovPknlMstpSnonWnonDnon", 1] call ACEFUNC(common,doAnimation);
    };
    GVAR(loopCPR) = true;
    _medic setVariable [QGVAR(CPR_Loop), true, false];
} else {
    if ((missionNamespace getVariable ["ACME_interventionAnimations", true]) && {currentWeapon _medic != ""}) then {[_medic] call ACEFUNC(weaponselect,putWeaponAway);};
};

if (_initialAnimation in ["amovpercmstpsnonwnondnon", "amovpknlmstpsnonwnondnon_gear", "amovpknlmstpsnonwnondnon"]) then {
    _startDelay = 1.8;
};
if (_fromBVM isNotEqualTo []) then {_startDelay = 0.2;};

private _readyAt = (CBA_missionTime + _startDelay) max _alignUntil;
_medic setVariable [QGVAR(CPR_Moves), _cprMoves, false];
private _CPRStartTime = _readyAt;
// The provider replica may be stale. Ask the owner to confirm flat even on an apparently supine patient.
private _needsLower = true;
private _lowerDeadline = CBA_missionTime + 10;
private _lowerOwner = clientOwner;
private _lowerRetryAt = CBA_missionTime + 0.5;
private _lowerRetries = 3;
if (_patient getVariable ["ACME_headElevated", false]) then {
    [_patient, "chestAccessManeuverHandoff", [3]] call ACME_fnc_ownerDispatch;
};
// The casualty owner starts the authored release and acknowledges its finish on serverTime. A provider's
// local delay alone can expire before a delayed network request even reaches that owner.
[_patient, "headElevStop", [_medic, _patient, false, false, true, true, _epoch, _lowerOwner]] call ACME_fnc_ownerDispatch;

// Start the watchdog immediately, not after a blind wait. Escape/F0 during the entry animation therefore tears the
// session down on the next frame and can never leave a two-second delayed callback that later starts an old CPR.
private _controller = [{
    params ["_args", "_idPFH"];
    _args params ["_medic", "_patient", "_notInVehicle", "_readyAt", "_CPRStartTime", "_fnc_doCPRAnimation", "_epoch", "_needsLower", "_lowerDeadline", "_lowerRetryAt", "_lowerRetries", "_lowerOwner", "_localityEpoch", "_grant", "_admitUntil"];

    // A newer CPR episode owns the provider. The newer start synchronously removed these old input hooks, so the old
    // PFH retires itself only. It must not remove possibly reused handler ids or mutate any current client globals.
    if !((missionNamespace getVariable [QGVAR(CPR_LocalSession), []]) isEqualTo [_medic, _patient, _epoch]) exitWith {
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _patientCondition = isNull _patient || {(!(IS_UNCONSCIOUS(_patient)) && alive _patient)};
    private _medicCondition = isNull _medic || {!(alive _medic)} || {IS_UNCONSCIOUS(_medic)} || {!local _medic}
        || {(_medic getVariable ["ACME_providerLocalityEpoch", 0]) != _localityEpoch};
    private _vehicleCondition = !([_medic,_patient] call ACME_fnc_patientInteractionContact);
    private _enteredVehicle = _notInVehicle && {!isNull objectParent _medic};
    private _distanceCondition = _vehicleCondition;
    private _ownsCPR = !isNull _patient
        && {(_patient getVariable [QGVAR(CPR_session), []]) isEqualTo [_medic, _epoch]}
        && {(_patient getVariable [QGVAR(CPR_Medic), objNull]) isEqualTo _medic};
    private _swapToBVM = GVAR(SwapToBVM);
    private _lowerTimedOut = _needsLower && {CBA_missionTime >= _lowerDeadline}
        && {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) != _epoch};

    if (_patientCondition || _medicCondition || (!_ownsCPR && {serverTime >= _admitUntil}) || _swapToBVM || _lowerTimedOut || dialog
        || {_medic getVariable [QGVAR(CPR_Cancel), false]}
        || {_enteredVehicle} || {(!_notInVehicle && _vehicleCondition) || {(_notInVehicle && _distanceCondition)}}) exitWith {
        private _started = (_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch;
        // Publish the transfer on both machines before cleanup drops the last CPR reservation.
        private _canSwap = _swapToBVM && {!_patientCondition} && {!_medicCondition} && {_ownsCPR}
            && {!_enteredVehicle} && {!_notInVehicle || {!_distanceCondition}} && {!_vehicleCondition};
        if (_canSwap) then {
            _medic setVariable ["ACME_chestAccessManeuverHandoff", [_patient, CBA_missionTime + 1.00], false];
            [_patient, "chestAccessManeuverHandoff", [1.00]] call ACME_fnc_ownerDispatch;
        };
        // B398: on a swap to the BVM the provider stays where he is, in the compression pose, fixed to the casualty
        // (a free unit inside the casualty's shape is thrown off), and the BVM's reach-over starts from there.
        private _keepForBVM = _canSwap && {_notInVehicle} && {((_medic getVariable [QGVAR(CPR_Entry), []]) param [0, -1]) == _epoch}
            && {missionNamespace getVariable ["ACME_interventionAnimations", true]} && {!isNull attachedTo _medic};
        private _keepAnchor = attachedTo _medic;
        private _keepAt = if (_keepForBVM) then {_keepAnchor worldToModel (ASLToAGL getPosASL _medic)} else {[0, 0, 0]};
        private _keepDir = if (_keepForBVM) then {(getDir _medic) - (getDir _keepAnchor)} else {0};
        private _keepLoop = (_medic getVariable [QGVAR(CPR_Moves), []]) param [1, "ACME_CPR"];
        private _keepOut = (_medic getVariable [QGVAR(CPR_Moves), []]) param [3, "ACME_CPR_Out"];
        // B403: he stays attached through the hand-over. Letting cprCleanupLocal detach him and attaching him again
        // here turned him to face along the casualty for the next frames (a direction set in the frame of the attach
        // does not hold), which showed as a jump toward the head on every swap to the BVM ("get rid of the jitter
        // when swapping animations as the single provider", 2026-11-26). The BVM pose's stop, or the timer below,
        // lets him go.
        if (_keepForBVM) then {
            _medic setVariable [QGVAR(CPR_Attached), objNull, false];
            _medic setVariable [QGVAR(CPR_Anchor), objNull, false];
            _medic setVariable [QGVAR(CPR_Align), [], false];
        };
        if !([_medic, _patient, _epoch, _grant] call FUNC(cprCleanupLocal)) exitWith {};
        if (_keepForBVM) then {
            if (isNull attachedTo _medic) then {
                _medic attachTo [_keepAnchor, _keepAt];
                _medic setDir _keepDir;
                _medic attachTo [_keepAnchor, _keepAt];
                _medic setDir _keepDir;
                [{params ["_m", "_a", "_d"]; if ((attachedTo _m) isEqualTo _a) then {_m setDir _d;};}, [_medic, _keepAnchor, _keepDir]] call CBA_fnc_execNextFrame;
            };
            private _handoff = [_patient, CBA_missionTime + 3, _keepLoop];
            _medic setVariable ["ACME_bvmFromCPR", _handoff, false];
            // If the breaths never take him over (refused, no bag), he must not stay fixed to the casualty in the
            // compression pose: once the hand-over has run out unclaimed (ACME_fnc_bvmPose "start" takes it), let go
            // and kneel up as a plain CPR stop does.
            [{
                params ["_medic", "_handoff", "_anchor", "_out"];
                if (isNull _medic || {!local _medic}) exitWith {};
                if !((_medic getVariable ["ACME_bvmFromCPR", []]) isEqualTo _handoff) exitWith {};
                if ((_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []) exitWith {};
                _medic setVariable ["ACME_bvmFromCPR", [], false];
                if ((attachedTo _medic) isEqualTo _anchor) then {detach _medic;};
                if (isNull objectParent _medic && {alive _medic}) then {
                    [_medic, _out, 2] call ACEFUNC(common,doAnimation);
                    [{
                        params ["_medic"];
                        if (isNull _medic || {(_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []}) exitWith {};
                        [_medic, "AmovPknlMstpSnonWnonDnon", 0] call ACEFUNC(common,doAnimation);
                    }, [_medic], 1.3] call CBA_fnc_waitAndExecute;
                };
            }, [_medic, _handoff, _keepAnchor, _keepOut], 3.3] call CBA_fnc_waitAndExecute;
        };

        if (!_keepForBVM && {_notInVehicle} && {!_medicCondition} && {_medic isEqualTo (call ACME_fnc_controlledProvider)} && {isNull objectParent _medic}) then {
            [QACEGVAR(common,setAnimSpeedCoef), [_medic, 1]] call CBA_fnc_globalEvent;
            _medic setUnitPos "AUTO";
            // Play the release, then queue a controllable native idle. The exit alone can stop at its last frame.
            // Before the entry there are no hands on the chest to take off: the provider is already in the kneel.
            if (missionNamespace getVariable ["ACME_interventionAnimations", true]) then {
                if (((_medic getVariable [QGVAR(CPR_Entry), []]) param [0, -1]) == _epoch) then {
                    [_medic, (_medic getVariable [QGVAR(CPR_Moves), []]) param [3, "ACME_CPR_Out"], 2] call ACEFUNC(common,doAnimation);
                };
                [_medic, "AmovPknlMstpSnonWnonDnon", 0] call ACEFUNC(common,doAnimation);
            };
            _medic setVariable [QGVAR(CPR_Align), [], false];
        };

        if (_started && {!isNull _patient}) then {
            private _CPRTime = (CBA_missionTime - _CPRStartTime) max 0;
            private _time = [_CPRTime, "MM:SS"] call BIS_fnc_secondsToString;
            [_patient, "activity", LLSTRING(CPR_ActionLog_Stopped), [[_medic, false, true] call ACEFUNC(common,getName), _time]] call ACEFUNC(medical_treatment,addToLog);
            if (_grant isEqualTo []) then {
                _patient setVariable [QGVAR(CPR_StoppedTotal), _CPRTime, true];
                _patient setVariable [QGVAR(CPR_StoppedTime), CBA_missionTime, true];
            };
        };

        // A dead/replaced provider must not close or reopen the new player's interface.
        if (_medicCondition || {!(_medic isEqualTo (call ACME_fnc_controlledProvider))}) exitWith {};
        closeDialog 0;
        if (_canSwap) then {
            [LLSTRING(CPR_SwappedToBVM), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
            [_medic, _patient, false] call EFUNC(breathing,useBVM);
        } else {
            if (_started) then {[LLSTRING(CPR_Stopped), 1.5, _medic] call ACEFUNC(common,displayTextStructured);};
            if (!_medicCondition && {!isNull _patient}) then {[QEGVAR(core,openMedicalMenu), _patient] call CBA_fnc_localEvent;};
        };
    };

    // Keep paused sessions alive too. The server expires a controller that stops running.
    if (CBA_missionTime - (_medic getVariable [QGVAR(CPR_lastSeen), -100]) >= 2) then {
        _medic setVariable [QGVAR(CPR_lastSeen), CBA_missionTime, true];
    };

    // At most three retries cover a request observed before its replicated episode state. The casualty owner
    // deduplicates accepted episodes, so retries cannot replay the lower or publish a second animation.
    if (_needsLower && {_lowerRetries > 0} && {CBA_missionTime >= _lowerRetryAt}) then {
        private _ack = _patient getVariable ["ACME_cprLowerReady", []];
        if (!((_ack param [0, objNull]) isEqualTo _medic) || {(_ack param [1, -1]) != _epoch}) then {
            [_patient, "headElevStop", [_medic, _patient, false, false, true, true, _epoch, _lowerOwner]] call ACME_fnc_ownerDispatch;
        };
        _args set [9, CBA_missionTime + (2 ^ (3 - _lowerRetries))];
        _args set [10, _lowerRetries - 1];
    };

    // B373: bring the kneeling provider to the place beside the chest, smoothly, before the hands come down.
    private _align = _medic getVariable [QGVAR(CPR_Align), []];
    if (_align isNotEqualTo []) then {
        _align params ["_alignEpoch", "_alignFrom", "_alignFromDir", "_alignTo", "_alignToDir", "_alignStart", "_alignEnd"];
        if (_alignEpoch != _epoch) exitWith {_medic setVariable [QGVAR(CPR_Align), [], false];};
        private _k = linearConversion [_alignStart, _alignEnd, CBA_missionTime, 0, 1, true];
        private _ease = _k * _k * (3 - 2 * _k);
        _medic attachTo [_medic getVariable [QGVAR(CPR_Anchor), _patient], vectorLinearConversion [0, 1, _ease, _alignFrom, _alignTo, true]];
        _medic setDir (_alignFromDir + _ease * ((((_alignToDir - _alignFromDir) mod 360) + 540) mod 360 - 180));
        if (_k >= 1) then {_medic setVariable [QGVAR(CPR_Align), [], false];};
    };

    // Entry completes once. Install exactly one AnimDone loop owner for this episode. Resuming compressions later only
    // requests the compression loop again; it never registers another event handler.
    if ((_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) != _epoch) then {
        if (CBA_missionTime < _readyAt) exitWith {};
        if (_needsLower) then {
            private _lowerReady = _patient getVariable ["ACME_cprLowerReady", []];
            if (!((_lowerReady param [0, objNull]) isEqualTo _medic)
                || {(_lowerReady param [1, -1]) != _epoch}
                || {(_lowerReady param [2, -1]) < 0}
                || {serverTime < (_lowerReady param [2, -1])}
                || {_patient getVariable ["ACME_headElevated", false]}) exitWith {};
            _needsLower = false;
            _args set [7, false];
        };
        if (_needsLower) exitWith {};

        // B373: the hands come down on the sternum first (1.2 s). Compressions count from the end of that.
        private _animated = _notInVehicle && {missionNamespace getVariable ["ACME_interventionAnimations", true]};
        private _entry = _medic getVariable [QGVAR(CPR_Entry), []];
        if (_animated && {(_entry param [0, -1]) != _epoch}) exitWith {
            if (currentWeapon _medic != "") then {[_medic] call ACEFUNC(weaponselect,putWeaponAway);};
            if ((_medic getVariable ["ACME_cprEnterLoop", -1]) == _epoch) exitWith {
                _medic setVariable [QGVAR(CPR_Entry), [_epoch, CBA_missionTime + 0.05], false];
                [QACEGVAR(common,switchMove), [_medic, (_medic getVariable [QGVAR(CPR_Moves), ["ACME_CPR_In", "ACME_CPR"]]) select 1]] call CBA_fnc_globalEvent;
            };
            _medic setVariable [QGVAR(CPR_Entry), [_epoch, CBA_missionTime + 1.22], false];
            [QACEGVAR(common,switchMove), [_medic, (_medic getVariable [QGVAR(CPR_Moves), ["ACME_CPR_In", "ACME_CPR"]]) select 0]] call CBA_fnc_globalEvent;
        };
        if (_animated && {CBA_missionTime < (_entry param [1, 0])}) exitWith {};

        _CPRStartTime = CBA_missionTime;
        _args set [4, _CPRStartTime];
        if (_grant isEqualTo []) then {_patient setVariable [QACEGVAR(medical,CPR_provider), _medic, true];};
        GVAR(CPRActive) = true;
        if ((missionNamespace getVariable ["ACME_interventionAnimations", true]) && {currentWeapon _medic != ""}) then {[_medic] call ACEFUNC(weaponselect,putWeaponAway);};
        [LLSTRING(CPR_Stop), LLSTRING(CPR_Pause), ""] call ACEFUNC(interaction,showMouseHint);
        [_patient, "activity", LLSTRING(CPR_ActionLog_Started), [[_medic, false, true] call ACEFUNC(common,getName)]] call ACEFUNC(medical_treatment,addToLog);
        if (EGVAR(breathing,SwapToCPR)) then {
            EGVAR(breathing,SwapToCPR) = false;
        } else {
            [LLSTRING(CPR_Started), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
        };

        // The AnimDone handler may fire before the locality-sensitive CPR PFH
        // gets another tick. Retire the old handler, not a replacement episode.
        _medic setVariable [QGVAR(CPR_AnimLocalityEpoch), _localityEpoch, false];
        if (missionNamespace getVariable ["ACME_interventionAnimations", true]) then {
        private _animEH = _medic addEventHandler ["AnimDone", {
            params ["_medic", "_anim"];
            private _registered = _medic getVariable [QGVAR(CPR_AnimEH), -1];
            if (_registered != _thisEventHandler) exitWith {
                _medic removeEventHandler [_thisEvent, _thisEventHandler];
            };
            if (!local _medic
                || {(_medic getVariable ["ACME_providerLocalityEpoch", 0])
                    != (_medic getVariable [QGVAR(CPR_AnimLocalityEpoch), -1])}) exitWith {
                _medic removeEventHandler [_thisEvent, _thisEventHandler];
                _medic setVariable [QGVAR(CPR_AnimEH), -1, false];
            };
            if !(missionNamespace getVariable ["ACME_interventionAnimations", true]) exitWith {};
            if !(_medic getVariable [QGVAR(CPR_Loop), false]) exitWith {};
            private _patient = _medic getVariable [QGVAR(CPR_Patient), objNull];
            if (isNull _patient || {!alive _medic}
                || {!((_patient getVariable [QGVAR(CPR_Medic), objNull]) isEqualTo _medic)}) exitWith {};
            // The loop is 67 s long. Start it again only when it or its entry ended, or when the provider was
            // thrown out of it; another animation that ends in between must not reset the stroke.
            private _loopMove = (_medic getVariable [QGVAR(CPR_Moves), ["ACME_CPR_In", "ACME_CPR"]]) select 1;
            if ((toLowerANSI _anim) in ["acme_cpr", "acme_cpr_l", "acme_cpr_in", "acme_cpr_in_l"]
                || {(toLowerANSI animationState _medic) != (toLowerANSI _loopMove)}) then {
                [QACEGVAR(common,switchMove), [_medic, _loopMove]] call CBA_fnc_globalEvent;
            };
        }];
        _medic setVariable [QGVAR(CPR_AnimEH), _animEH, false];
        };
        _medic setVariable [QGVAR(CPR_StartedEpoch), _epoch, false];

        if (_grant isEqualTo []) then {
            [QGVAR(handleCPR), [_patient, _CPRStartTime], _patient] call CBA_fnc_targetEvent;
        } else {
            [_patient,"resus",["start","cpr",_medic,_grant select 1,_grant select 2,_grant select 3,_grant select 4,_epoch,serverTime,[]]] call ACME_fnc_ownerDispatch;
        };
        if (_notInVehicle) then {[_medic, _epoch] call _fnc_doCPRAnimation;};
    };

    // The ventilator intentionally publishes through ACM's BVM provider channel so native gas-exchange code sees
    // mechanical ventilation. That provider may appear/disappear as delivered minute ventilation crosses its
    // validity threshold. A BVM/ventilation-state change is not a CPR pause/resume event: only a real change in
    // cprActive may announce "Continued CPR"/"CPR paused" or restart/stop the compression animation.
    private _cprNow = [_patient] call EFUNC(core,cprActive);
    private _bvmNow = [_patient] call EFUNC(core,bvmActive);
    private _cprWasActive = GVAR(CPRActive);
    private _bvmWasActive = GVAR(BVMActive);
    private _cprChanged = _cprNow isNotEqualTo _cprWasActive;
    private _bvmChanged = _bvmNow isNotEqualTo _bvmWasActive;

    if (_cprChanged || _bvmChanged) then {
        private _uniqueItems = [_medic, 0] call ACME_fnc_itemList;
        private _itemIndex = _uniqueItems findIf {_x in ["ACME_PocketBVM", "ACME_PocketBVM_Stored", "ACME_BVM"]};
        GVAR(MedicHasBVMType) = _uniqueItems param [_itemIndex max 0, ""];
        GVAR(MedicHasBVM) = _itemIndex >= 0;
        if !(GVAR(MedicHasBVM)) then {GVAR(MedicHasBVMType) = "";};

        if ((_patient getVariable [QEGVAR(airway,AirwayItem_Oral), ""]) == "SGA") then {
            GVAR(BVMActive) = _bvmNow;
            if (_cprNow) then {
                if (_cprChanged) then {
                    [LLSTRING(CPR_Continued), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                };
                [LLSTRING(CPR_Stop), LLSTRING(CPR_Pause), ""] call ACEFUNC(interaction,showMouseHint);
                GVAR(CPRActive) = true;
                GVAR(loopCPR) = true;
                _medic setVariable [QGVAR(CPR_Loop), true, false];
                if (_cprChanged && {_notInVehicle}) then {[_medic, _epoch] call _fnc_doCPRAnimation;};
            } else {
                _medic setVariable [QGVAR(CPR_Loop), false, false];
                if (_cprChanged) then {
                    if (_notInVehicle && {missionNamespace getVariable ["ACME_interventionAnimations", true]}) then {[QACEGVAR(common,switchMove), [_medic, (_medic getVariable [QGVAR(CPR_Moves), []]) param [2, "ACME_CPR_Hold"]]] call CBA_fnc_globalEvent;};
                    [LLSTRING(CPR_Paused), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                };
                [LLSTRING(CPR_Stop), LLSTRING(CPR_Continue), (["", LLSTRING(CPR_SwapToBVM)] select (GVAR(MedicHasBVM) && isNull (_patient getVariable [QEGVAR(breathing,BVM_Medic), objNull])))] call ACEFUNC(interaction,showMouseHint);
                GVAR(CPRActive) = false;
                GVAR(loopCPR) = false;
                _medic setVariable [QGVAR(CPR_Loop), false, false];
            };
        } else {
            if (_bvmNow) then {
                [LLSTRING(CPR_Stop), "", ""] call ACEFUNC(interaction,showMouseHint);
                GVAR(BVMActive) = true;
                GVAR(CPRActive) = _cprNow;
                GVAR(loopCPR) = GVAR(CPRActive);
                _medic setVariable [QGVAR(CPR_Loop), GVAR(CPRActive), false];
            } else {
                GVAR(BVMActive) = false;
                if (_cprNow) then {
                    if (_cprChanged) then {
                        [LLSTRING(CPR_Continued), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                    };
                    [LLSTRING(CPR_Stop), LLSTRING(CPR_Pause), ""] call ACEFUNC(interaction,showMouseHint);
                    GVAR(CPRActive) = true;
                    GVAR(loopCPR) = true;
                    _medic setVariable [QGVAR(CPR_Loop), true, false];
                    if (_cprChanged && {_notInVehicle}) then {[_medic, _epoch] call _fnc_doCPRAnimation;};
                } else {
                    _medic setVariable [QGVAR(CPR_Loop), false, false];
                    if (_cprChanged) then {
                        if (_notInVehicle && {missionNamespace getVariable ["ACME_interventionAnimations", true]}) then {[QACEGVAR(common,switchMove), [_medic, (_medic getVariable [QGVAR(CPR_Moves), []]) param [2, "ACME_CPR_Hold"]]] call CBA_fnc_globalEvent;};
                        [LLSTRING(CPR_Paused), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                    };
                    [LLSTRING(CPR_Stop), LLSTRING(CPR_Continue), (["", LLSTRING(CPR_SwapToBVM)] select (GVAR(MedicHasBVM) && isNull (_patient getVariable [QEGVAR(breathing,BVM_Medic), objNull])))] call ACEFUNC(interaction,showMouseHint);
                    GVAR(CPRActive) = false;
                    GVAR(loopCPR) = false;
                    _medic setVariable [QGVAR(CPR_Loop), false, false];
                };
            };
        };
        _medic setVariable [QGVAR(isPerformingCPR), GVAR(CPRActive), true];
    };
}, 0, [_medic, _patient, _notInVehicle, _readyAt, _CPRStartTime, _fnc_doCPRAnimation, _epoch, _needsLower, _lowerDeadline, _lowerRetryAt, _lowerRetries, _lowerOwner, _localityEpoch, _grant, serverTime + ([0,5] select (!(_grant isEqualTo [])))]] call CBA_fnc_addPerFrameHandler;

GVAR(CPR_ControllerPFH) = _controller;
