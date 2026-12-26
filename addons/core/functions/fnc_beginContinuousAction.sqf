#include "..\script_component.hpp"
/*
 * Author: Blue
 * Begin continuous action
 *
 * Arguments:
 * 0: Arguments <ARRAY>
 *   0: Medic <OBJECT>
 *   1: Patient <OBJECT>
 *   2: Body Part <STRING>
 * 1: On Start <CODE>
 * 2: On Cancel <CODE>
 * 3: Per Frame Code <CODE>
 * 4: Legacy allowed-prone hint <BOOL> (generic holds now always preserve prone)
 * 5: Dialog ID <NUMBER>
 * 6: Suppress provider animation <BOOL>
 * 7: Reopen medical menu when this action ends <BOOL>
 *
 * Return Value:
 * Started <BOOL>
 *
 * Example:
 * [[player, cursorTarget, "Head"], {}, {}, {}] call ACM_core_fnc_beginContinuousAction;
 *
 * Public: No
 */

// B390: the per-frame worker is registered before OnStart runs and treats an unfinished start as a cancel. From a
// scheduled caller the start can be suspended in between (createDialog), and the worker then closed the new dialog
// at once. The whole start runs unscheduled.
if (canSuspend) exitWith {private _started = false; isNil {private _r = _this call FUNC(beginContinuousAction); if (!isNil "_r") then {_started = _r;};}; _started};

params [
    "_args", "_onStart", "_onCancel", "_perFrame",
    ["_allowProne", false],
    ["_dialogID", -1],
    ["_suppressProviderAnim", false, [false]],
    ["_reopenOnEnd", false, [false]]
];
_args params ["_medic", "_patient", "_bodyPart", ["_extraArgs", []]];
private _onCarrier = !isNil "ACME_fnc_patientOnCarrier" && {([_patient] call ACME_fnc_patientOnCarrier)};
_suppressProviderAnim = _suppressProviderAnim || {_onCarrier} || {!(missionNamespace getVariable ["ACME_interventionAnimations", true])};

// Preserve native exclusivity. An incoming provider's absent heartbeat says nothing about the current owner.
// The existing reconciliation pass recovers the recorded controller through its own cancellation callback.
// (B451: and no start by a provider in handcuffs or with his hands up, ACE captives)
if (isNull _medic || {isNull _patient} || {!local _medic} || {!alive _medic}
    || {_medic getVariable [QACEGVAR(captives,isHandcuffed), false]} || {_medic getVariable [QACEGVAR(captives,isSurrendering), false]}
    || {IS_UNCONSCIOUS(_medic)} || {missionNamespace getVariable [QGVAR(ContinuousAction_Active), false]}
    || {!([_medic,_patient] call ACME_fnc_patientInteractionContact)}) exitWith {false};

// Bind only a session started by the local controlled unit. AI/local scripted
// providers retain their existing behavior when the player changes units.
private _playerBound = hasInterface && {_medic isEqualTo (call ACME_fnc_controlledProvider)};
// B252: a continuous-action generation is machine-local. The same provider can
// leave and return before its PFH samples a nonlocal frame, so bind this action
// to the locality generation advanced by ACME_fnc_ownerInit on both edges.
private _localityEpoch = _medic getVariable ["ACME_providerLocalityEpoch", 0];

// B127: every continuous action gets a generation. The old implementation used only the shared Active boolean, so
// a delayed stance callback or PFH from action A could wake back up after action B set Active=true and then animate,
// cancel, close or reopen the newer action. Generation checks make every delayed callback belong to one episode.
private _epoch = (missionNamespace getVariable [QGVAR(ContinuousAction_Epoch), 0]) + 1;
GVAR(ContinuousAction_Epoch) = _epoch;
_medic setVariable [QGVAR(ContinuousAction_Session), [_patient, _epoch], true];
_medic setVariable [QGVAR(ContinuousAction_LastSeen), CBA_missionTime, true];
private _isDialog = (_dialogID != -1);
GVAR(ContinuousAction_IsDialog) = _isDialog;
GVAR(ContinuousAction_Active) = true;
// This accepted maneuver is patient-specific care, so its reopened medical menu
// may retain ACM's animated crouch. Merely opening a menu never enables it.
_medic setVariable ["ACME_menuPoseAfterTreatment", _patient];
if (!isNil "ACME_fnc_menuPoseStop") then {[_medic, true] call ACME_fnc_menuPoseStop;};
GVAR(ContinuousAction_ShouldReopen) = _reopenOnEnd;

ACEGVAR(medical_gui,pendingReopen) = false; // Prevent medical menu from reopening

// Clear any key handler left behind by an interrupted older generation before installing this one's handler. The
// PFH also removes its own id, but doing this synchronously prevents one stale ESC/H handler from touching the new
// action during the one-frame handoff.
private _oldOpenID = missionNamespace getVariable [QGVAR(ContinuousAction_OpenMedicalMenu_ID), -1];
if (!(_oldOpenID isEqualTo -1) && {!(_oldOpenID isEqualTo "")}) then {[_oldOpenID, "keydown"] call CBA_fnc_removeKeyHandler;};
private _oldEscapeID = missionNamespace getVariable [QGVAR(ContinuousAction_Cancel_EscapeID), -1];
if (!(_oldEscapeID isEqualTo -1) && {!(_oldEscapeID isEqualTo "")}) then {[_oldEscapeID, "keydown"] call CBA_fnc_removeKeyHandler;};
GVAR(ContinuousAction_OpenMedicalMenu_ID) = -1;
GVAR(ContinuousAction_Cancel_EscapeID) = -1;

// Non-dialog continuous actions (BVM, head tilt, etc.) are commonly started FROM ACE's medical/progress
// dialog. On a listen server closeDialog 0 is not guaranteed to make "dialog" false before the next PFH frame.
// Give only that startup handoff a bounded grace so the source dialog cannot immediately cancel the action.
private _dialogStartupUntil = diag_tickTime + 0.75;
if (dialog) then {
    closeDialog 0;
};

private _epochVar = QGVAR(ContinuousAction_Epoch);
private _activeVar = QGVAR(ContinuousAction_Active);
private _reopenVar = QGVAR(ContinuousAction_ShouldReopen);
private _keyID = -1;
if (_isDialog) then {
    // Embed the generation in the handler itself. If removal is ever missed, an old H handler becomes a no-op rather
    // than changing the reopen state of a later action.
    private _keyCode = compile format [
        "if ((missionNamespace getVariable ['%1', -1]) == %2) then {missionNamespace setVariable ['%3', true];}; false",
        _epochVar, _epoch, _reopenVar
    ];
    _keyID = [0x23, [false, false, false], _keyCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;
    GVAR(ContinuousAction_OpenMedicalMenu_ID) = _keyID;
} else {
    private _keyCode = compile format [
        "if ((missionNamespace getVariable ['%1', -1]) == %2) then {missionNamespace setVariable ['%3', false];}; false",
        _epochVar, _epoch, _activeVar
    ];
    _keyID = [0x01, [false, false, false], _keyCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;
    GVAR(ContinuousAction_Cancel_EscapeID) = _keyID;
};

// A finite assessment can still own a zero-speed hold when the next maneuver starts.
// Retire that owner before this action takes over, including its observer/JIP freeze.
if (!isNil "ACME_fnc_treatmentPoseStop") then {[_medic, "", -1, true] call ACME_fnc_treatmentPoseStop;};
private _choreographyRate = if (isNil "ACME_fnc_choreographyRate") then {1.5} else {call ACME_fnc_choreographyRate};
if (!_suppressProviderAnim) then {
    _medic setAnimSpeedCoef _choreographyRate;
    [QACEGVAR(common,setAnimSpeedCoef), [_medic, _choreographyRate]] call CBA_fnc_globalEvent;
    // Only for the way into the pose. It stayed for the whole action, and ACE's fatigue ended it on the provider's own
    // machine alone: everyone else saw him squeeze the bag 1.5 times too fast, out of step with it (2026-12-24).
    [{
        params ["_medic", "_epoch", "_localityEpoch", "_rate"];
        if (GVAR(ContinuousAction_Epoch) != _epoch || {!GVAR(ContinuousAction_Active)}) exitWith {};
        if (isNull _medic || {(_medic getVariable ["ACME_providerLocalityEpoch", 0]) != _localityEpoch}) exitWith {};
        [_medic, _rate] call ACME_fnc_animSpeedRelease;
    }, [_medic, _epoch, _localityEpoch, _choreographyRate], 0.85 / _choreographyRate] call CBA_fnc_waitAndExecute;
};

private _notInVehicle = isNull objectParent _medic;

private _medicStance = stance _medic;
// B212: every generic continuous hold has an authored prone equivalent. The old false/default
// _allowProne hint silently stood BVM, head tilt, BP and surgical-airway providers up into a kneel.
// Keep the argument slot for addon callers, but never use it to override a prone provider. CPR owns
// its separate compressor controller and remains the deliberate kneeling exception.
private _medicAnimation = toLowerANSI animationState _medic;
private _isProne = _medicStance == "PRONE" || {(_medicAnimation find "prone") >= 0}
    || {(_medicAnimation find "ppne") >= 0 && {(_medicAnimation find "pknl") < 0}};
if (_isProne) then {_medicStance = "PRONE";};

// (B440: a provider who will treat standing, at a litter on the wheeled carrier (ACM breathing useBVM), is not knelt first)
private _standEntry = CBA_missionTime < (_medic getVariable ["ACME_standEntryUntil", -1]);
_medic setVariable ["ACME_standEntryUntil", nil];
if (_standEntry && {_medicStance != "PRONE"}) then {_medicStance = "";};
if (_notInVehicle && {!_suppressProviderAnim}) then {
    switch (_medicStance) do {
        case "STAND": {
            [_medic, "AmovPercMstpSnonWnonDnon_AmovPknlMstpSnonWnonDnon", 1] call ACEFUNC(common,doAnimation); // 0.650

            [{
                params ["_medic", "_epoch", "_playerBound", "_localityEpoch"];
                if ((missionNamespace getVariable ["ACME_interventionAnimations", true]) && {GVAR(ContinuousAction_Active)} && {GVAR(ContinuousAction_Epoch) == _epoch}
                    && {local _medic} && {alive _medic} && {isNull objectParent _medic}
                    && {!_playerBound || {_medic isEqualTo (call ACME_fnc_controlledProvider)}}
                    && {(_medic getVariable ["ACME_providerLocalityEpoch", 0]) == _localityEpoch}) then {
                    // The provider can go prone while the standing entry is still queued.
                    private _current = toLowerANSI animationState _medic;
                    private _proneNow = stance _medic == "PRONE" || {(_current find "prone") >= 0}
                        || {(_current find "ppne") >= 0 && {(_current find "pknl") < 0}};
                    [_medic, ["ACM_GenericContinuous", "ACM_ProneContinuous"] select _proneNow, 1] call ACEFUNC(common,doAnimation);
                };
            }, [_medic, _epoch, _playerBound, _localityEpoch], 0.65 / _choreographyRate] call CBA_fnc_waitAndExecute;
        };
        case "PRONE": {
            [_medic, "ACM_ProneContinuous", 1] call ACEFUNC(common,doAnimation);
        };
        case "CROUCH": {
            [_medic, "ACM_GenericContinuous", 1] call ACEFUNC(common,doAnimation);
        };
        default {};
    };
};

if ((missionNamespace getVariable ["ACME_interventionAnimations", true]) && {currentWeapon _medic != ""}) then {
    [_medic] call ACEFUNC(weaponselect,putWeaponAway);
};

private _worker = {
    params ["_args", "_idPFH"];
    _args params ["_medic", "_patient", "_bodyPart", "_extraArgs", "_notInVehicle", "_isProne", "_perFrame", "_onCancel", "_dialogID", "_epoch", "_keyID", "_isDialog", "_dialogStartupUntil", "_playerBound", "_suppressProviderAnim", "_reopenOnEnd", "_startupComplete", "_localityEpoch"];

    // Superseded action. Retire only this PFH and its own key id. Never run the old cancellation/reopen path against
    // the newer generation.
    if ((missionNamespace getVariable [QGVAR(ContinuousAction_Epoch), -1]) != _epoch) exitWith {
        [_idPFH] call CBA_fnc_removePerFrameHandler;
        if (!(_keyID isEqualTo -1) && {!(_keyID isEqualTo "")}) then {[_keyID, "keydown"] call CBA_fnc_removeKeyHandler;};
    };
    // Cancellation retires the local record before callbacks run. A queued/repeated old worker cannot run
    // the same clinical cancellation twice, even when no successor has incremented the generation yet.
    private _controller = missionNamespace getVariable [QGVAR(ContinuousAction_Controller), []];
    if ((_controller param [2, -2]) != _epoch) exitWith {
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _patientCondition = (isNull _patient);
    private _identityChanged = _playerBound && {!(_medic isEqualTo (call ACME_fnc_controlledProvider))};
    private _localityChanged = (_medic getVariable ["ACME_providerLocalityEpoch", 0]) != _localityEpoch;
    // (B451: handcuffed, or with his hands up, he stops as one who is knocked out does: no way out of the pose is played,
    // ACE has put him into its own, and no menu comes back)
    private _medicCondition = (isNull _medic || {!local _medic} || {_localityChanged} || {!(alive _medic)} || {IS_UNCONSCIOUS(_medic)}
        || {_medic getVariable [QACEGVAR(captives,isHandcuffed), false]} || {_medic getVariable [QACEGVAR(captives,isSurrendering), false]});
    // (B451: beside a litter on its way he has his own watch, ACME_fnc_bvmWalk: put back beside the face after a hang, and
    // stopped beyond 8 m or when the casualty gets into a vehicle. After such a hang this one saw him left behind first.)
    private _vehicleCondition = (_medic getVariable ["ACME_bvmWalkMark", ""]) == "" && {!([_medic,_patient] call ACME_fnc_patientInteractionContact)};
    private _enteredVehicle = _notInVehicle && {!isNull objectParent _medic};
    private _distanceCondition = _vehicleCondition;

    private _dialogCondition = false;
    if (_isDialog) then {
        _dialogCondition = isNull (findDisplay _dialogID);
    } else {
        // The source ACE dialog may still report live for a few frames on locally hosted/listen-server clients.
        // During this bounded startup window the continuous maneuver owns the interface: suppress stale reopen state
        // and keep asking the old dialog to close. After the window expires, any new dialog again cancels normally.
        // (An action whose provider first walks to his place, the BVM, asks for a longer window with
        // ACME_continuousDialogGraceUntil: ACE's medical menu can come back seconds after the click. 2026-11-27.)
        if (diag_tickTime < (_dialogStartupUntil max (missionNamespace getVariable ["ACME_continuousDialogGraceUntil", 0])) && {GVAR(ContinuousAction_Active)}) then {
            ACEGVAR(medical_gui,pendingReopen) = false;
            // Preserve this episode's explicit end behavior. B166 reset this to false every frame, which meant
            // non-dialog hands-on actions could never return to the medical menu even when they opted in.
            GVAR(ContinuousAction_ShouldReopen) = _reopenOnEnd;
            if (dialog) then {closeDialog 0;};
        } else {
            // If the provider explicitly reopened the medical menu, the menu-open handler may already have set
            // Active=false. In that case never close the new display as though it were the stale source progress
            // dialog; cleanup below will retire the hold while leaving this menu intact.
            _dialogCondition = dialog;
        };
    };

    if (!_startupComplete || _patientCondition || _medicCondition || _identityChanged || _enteredVehicle || !GVAR(ContinuousAction_Active) || _dialogCondition || {(!_notInVehicle && _vehicleCondition) || {(_notInVehicle && _distanceCondition)}}) exitWith {
        [_idPFH] call CBA_fnc_removePerFrameHandler;

        // Release the shared ownership state before touching CBA handler cleanup. CBA currently returns string key-handler
        // ids, and a cleanup failure must never leave the global continuous-action gate latched (which would make the
        // Narc Box play its SFX but refuse to open any later continuous-action dialog).
        if (_isDialog) then {
            if (GVAR(ContinuousAction_OpenMedicalMenu_ID) == _keyID) then {GVAR(ContinuousAction_OpenMedicalMenu_ID) = -1;};
        } else {
            if (GVAR(ContinuousAction_Cancel_EscapeID) == _keyID) then {GVAR(ContinuousAction_Cancel_EscapeID) = -1;};
        };
        if ((missionNamespace getVariable [QGVAR(ContinuousAction_PFH), -1]) == _idPFH) then {
            GVAR(ContinuousAction_PFH) = -1;
        };
        // The generation check above guarantees this cleanup still owns the global gate.
        GVAR(ContinuousAction_Active) = false;
        GVAR(ContinuousAction_Controller) = [];
        if ((_medic getVariable [QGVAR(ContinuousAction_Session), []]) isEqualTo [_patient, _epoch]) then {
            _medic setVariable [QGVAR(ContinuousAction_Session), [], true];
        };

        if (!(_keyID isEqualTo -1) && {!(_keyID isEqualTo "")}) then {[_keyID, "keydown"] call CBA_fnc_removeKeyHandler;};

        // A window that ends because the casualty is out of reach says so, in the words of ACME_fnc_windowContact, on the
        // next frame: over what the cancel callback says.
        if (_isDialog && {_startupComplete} && {!_dialogCondition} && {!_medicCondition} && {!_identityChanged} && {_vehicleCondition}) then {
            [{_this call ACEFUNC(common,displayTextStructured);}, [format ["Closed: the casualty is %1.", ["out of reach", "gone"] select _patientCondition], 2, _medic]] call CBA_fnc_execNextFrame;
        };
        [_medic, _patient, _bodyPart, _extraArgs, _notInVehicle] call _onCancel;

        // (not while a pose that the cancel callback just ended plays its own way out: ACME_fnc_bvmPose "stop")
        // (nor as he picks something up with ACE's Carry, which ends such a hold: ACE has just asked him to stand up, waits
        // 5 s for it before it puts a crate into his arms, and this kneel came in between, 2026-12-24)
        if (_notInVehicle && {!_medicCondition} && {isNull objectParent _medic} && {!_suppressProviderAnim}
            && {CBA_missionTime >= (_medic getVariable ["ACME_poseOwnsExitUntil", -1])}
            && {!(_medic getVariable [QACEGVAR(dragging,isCarrying), false])}
            && {GVAR(ContinuousAction_Epoch) == _epoch} && {!GVAR(ContinuousAction_Active)}) then {
            private _rate = if (isNil "ACME_fnc_choreographyRate") then {1.5} else {call ACME_fnc_choreographyRate};
            _medic setAnimSpeedCoef _rate;
            [QACEGVAR(common,setAnimSpeedCoef), [_medic, _rate]] call CBA_fnc_globalEvent;
            _medic setUnitPos "AUTO";
            private _current = toLowerANSI animationState _medic;
            private _proneNow = _isProne || {stance _medic == "PRONE"} || {(_current find "prone") >= 0}
                || {(_current find "ppne") >= 0 && {(_current find "pknl") < 0}};
            private _animation = ["AmovPknlMstpSnonWnonDnon", "AmovPpneMstpSnonWnonDnon"] select _proneNow;
            [_medic, _animation, 1] call ACEFUNC(common,doAnimation);
            [{
                params ["_medic", "_epoch", "_poseEpoch", "_localityEpoch", "_rate"];
                if (isNull _medic || {!local _medic}) exitWith {};
                if ((_medic getVariable ["ACME_providerLocalityEpoch", 0]) != _localityEpoch) exitWith {};
                if (GVAR(ContinuousAction_Epoch) != _epoch || {GVAR(ContinuousAction_Active)}) exitWith {};
                if ((_medic getVariable ["ACME_treatmentPoseEpoch", -1]) != _poseEpoch) exitWith {};
                // (a medical menu that opened again in its own crouch ends the speed itself; any other holder of his
                // stance never touches it)
                private _menuPose = _medic getVariable ["ACME_menuPose", []];
                if (_menuPose isNotEqualTo [] && {(_menuPose select 0) == (_medic getVariable ["ACME_menuPoseGenericEpoch", -1])}) exitWith {};
                [_medic, _rate] call ACME_fnc_animSpeedRelease;
            }, [_medic, _epoch, _medic getVariable ["ACME_treatmentPoseEpoch", -1], _localityEpoch, _rate], 0.85 / _rate] call CBA_fnc_waitAndExecute;
        } else {
            if (!_suppressProviderAnim && {local _medic} && {GVAR(ContinuousAction_Epoch) == _epoch}
                && {!GVAR(ContinuousAction_Active)}) then {
                _medic setAnimSpeedCoef 1;
                [QACEGVAR(common,setAnimSpeedCoef), [_medic, 1]] call CBA_fnc_globalEvent;
            };
        };

        ["ace_treatmentFailed", [_medic, _patient, _bodyPart, "ACM_ContinuousAction", "", "", false]] call CBA_fnc_localEvent;

        if (GVAR(ContinuousAction_Epoch) == _epoch && {!GVAR(ContinuousAction_Active)}
            && {GVAR(ContinuousAction_ShouldReopen)} && {!isNull _patient} && {!_medicCondition} && {!_identityChanged}) then {
            disableSerialization;
            private _medicalMenu = uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull];
            private _medicalTarget = missionNamespace getVariable ["ace_medical_gui_target", objNull];
            // Opening the medical menu is itself a valid way to leave a hands-on hold. Do not destroy/recreate an
            // already-live menu just to satisfy the reopen contract.
            if (isNull _medicalMenu || {_medicalTarget isNotEqualTo _patient}) then {
                [QGVAR(openMedicalMenu), _patient] call CBA_fnc_localEvent;
            };
        };
    };

    _args call _perFrame;

    // Publish the liveness heartbeat only after this generation's per-frame body completed successfully. If an
    // action-specific callback throws, the heartbeat now ages out and the B166/B167 stale-gate recovery can clear
    // the orphan instead of considering a broken PFH healthy forever.
    if (GVAR(ContinuousAction_Active)
        && {GVAR(ContinuousAction_Epoch) == _epoch}
        && {CBA_missionTime - (_medic getVariable [QGVAR(ContinuousAction_LastSeen), -100]) >= 2}) then {
        _medic setVariable [QGVAR(ContinuousAction_LastSeen), CBA_missionTime, true];
    };
};
private _workerArgs = [_medic, _patient, _bodyPart, _extraArgs, _notInVehicle, _isProne, _perFrame, _onCancel, _dialogID, _epoch, _keyID, _isDialog, _dialogStartupUntil, _playerBound, _suppressProviderAnim, _reopenOnEnd, false, _localityEpoch];
private _pfh = [_worker, 0, _workerArgs] call CBA_fnc_addPerFrameHandler;

GVAR(ContinuousAction_PFH) = _pfh;
// Machine-local only: record the actual actor and the existing worker, including before OnStart can fail.
GVAR(ContinuousAction_Controller) = [_medic, _patient, _epoch, _worker, _workerArgs, _pfh];
_args call _onStart;
if (_onCarrier && {!_standEntry} && {GVAR(ContinuousAction_Active)}) then {
    [_medic, _patient] call ACME_fnc_carrierReach;
};
// A surviving PFH must cancel an interrupted OnStart, even if later per-frame callbacks would succeed.
_workerArgs set [16, true];
true
