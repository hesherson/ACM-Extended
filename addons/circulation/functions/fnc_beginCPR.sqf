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
// A click that cannot start CPR says why (these exits were silent, "starting CPR is unreliable at times", 2026-11-27).
// Only for a fresh request by a provider who can read it; a granted start keeps its own checks below.
private _refusal = "";
if (_grant isEqualTo [] && {!isNull _medic} && {!isNull _patient} && {local _medic} && {alive _medic}
    && {[_medic] call ACEFUNC(common,isAwake)}) then {
    _refusal = switch (true) do {
        case (alive _patient && {!IS_UNCONSCIOUS(_patient)}): {"CPR not started: the patient is awake."};
        case (!([_medic, _patient] call ACME_fnc_patientInteractionContact)): {"CPR not started: too far from the patient."};
        // (a litter in somebody's hands: the provider would be fixed to the bearer and walk off with him kneeling)
        case (!isNull attachedTo _patient && {private _top = _patient; while {!isNull attachedTo _top} do {_top = attachedTo _top;}; _top isKindOf "CAManBase" || {_top getVariable ["acme_drag_carrier", false]}}): {"CPR not started: the patient is being carried. Put the litter down first."};
        // (taken in hand while the carrier came off, or in the change from bagging: fnc_treatment.sqf asked before that)
        case (!isNil "acme_sked_fnc_holding" && {[_medic, "moves"] call acme_sked_fnc_holding}): {"CPR not started: your hands are full. Let go first."};
        case (isMultiplayer && {_medic getVariable [QGVAR(isPerformingCPR), false]}): {"CPR not started: you are already doing CPR."};
        case (isMultiplayer && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}): {"CPR not started: finish the current treatment first."};
        case (isMultiplayer && {(_medic getVariable ["ACME_resusPending", []]) isNotEqualTo []}): {"CPR already requested: waiting for confirmation."};
        default {""};
    };
};
if (_refusal != "") exitWith {[_refusal, 2, _medic] call ACEFUNC(common,displayTextStructured);};
// The carrier always comes off before compressions. The treatment path (menu, BVM swap) removes it first and then
// calls here with the chest bare; any other caller with a vested casualty is sent through that same preparation.
// The 10 s guard stops a carrier that cannot be removed from bouncing between the two.
if (_grant isEqualTo [] && {!isNull _patient} && {local _medic} && {vest _patient != ""} && {isNull objectParent _patient}
    && {!(_medic getVariable ["ACME_chestAccessPreflightActive", false])}
    && {CBA_missionTime > (_medic getVariable ["ACME_cprVestRouteAt", -100]) + 10}) exitWith {
    _medic setVariable ["ACME_cprVestRouteAt", CBA_missionTime, false];
    [_medic, _patient, "Body", "CPR"] call ACEFUNC(medical_treatment,treatment);
};
// The 0.01 s CPR treatment that called here reopens ACE's medical menu once it returns, unless told not to. A grant
// that arrived after that reopened menu ended the start at once (the controller below stops on any open dialog),
// with nothing said: one cause of "doesn't always immediately start" when there was no vest (the chest preparation
// path already clears this). So clear it here as every other hand-off does, once the request is on its way.
if (isMultiplayer && {_grant isEqualTo []}) exitWith {
    if (["cpr",_medic,_patient] call ACME_fnc_resusRequest) then {
        ACEGVAR(medical_gui,pendingReopen) = false;
    } else {
        ["CPR could not be requested. Try again.", 2, _medic] call ACEFUNC(common,displayTextStructured);
    };
};

if (isNull _medic || {isNull _patient} || {!local _medic} || {!alive _medic}
    || {!([_medic] call ACEFUNC(common,isAwake))}
    || {_medic getVariable [QACEGVAR(captives,isHandcuffed), false]} || {_medic getVariable [QACEGVAR(captives,isSurrendering), false]}
    || {_grant isEqualTo [] && {alive _patient && {!IS_UNCONSCIOUS(_patient)}}}
    || {!([_medic,_patient] call ACME_fnc_patientInteractionContact)}) exitWith {};
// Held in place without the attachment so that he can look around (ACME_fnc_poseFreeWatch, after a swap from the
// BVM): attached again first, everything below works with the attachment.
[_medic] call ACME_fnc_poseReattach;
_medic setVariable [QGVAR(CPR_PatientAt), getPosWorld _patient, false];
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
    if (_patient getVariable ["ACME_seizure_motionActive",false]) then {[_patient,false] call ACME_fnc_seizureMotion;};
};
_medic setVariable [QGVAR(isPerformingCPR), true, true];

GVAR(CPRTarget) = _patient;
GVAR(CPRActive) = false;
GVAR(BVMActive) = false;
GVAR(MedicHasBVM) = false;
GVAR(MedicHasBVMType) = "";
GVAR(SwapToBVM) = false;

// Compressions take both hands: an IV bag he holds up comes down by itself, as on a ladder (fn_hangBagTick.sqf). Until
// 2026-12-24 he compressed with one arm still in the air. (Not refused: with no pulse he need not let go of it first.)
if (_medic getVariable ["ACME_hang_Active", false]) then {
    [true, _medic] call ACME_fnc_hangBagStop;
    ["Both hands on the chest. Bag lowered.", 2, _medic] call ACEFUNC(common,displayTextStructured);
};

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
    "private _m = (call ACME_fnc_controlledProvider); if (isNull _m || {(_m getVariable ['ACM_circulation_CPR_Epoch', -2]) != %1}) exitWith {false}; if ((_m getVariable ['ACM_circulation_CPR_StartedEpoch', -2]) != %1) exitWith {false}; private _p = _m getVariable ['ACM_circulation_CPR_Patient', objNull]; if (isNull _p) exitWith {false}; (findDisplay 46) setVariable ['ACME_cancelMouseUp',true]; if (isMultiplayer) exitWith {private _s=_m getVariable ['ACME_resusToken_cpr',[]]; if (count _s==6) then {[_p,'resus',['toggle','cpr',_m,_s select 1,_s select 2,_s select 3,_s select 4,_s select 5,serverTime,[]]] call ACME_fnc_ownerDispatch;}; true}; private _owner = _p getVariable ['ace_medical_CPR_provider', objNull]; if (isNull _owner) then {_p setVariable ['ace_medical_CPR_provider', _m, true];} else {if (_owner isEqualTo _m) then {_p setVariable ['ace_medical_CPR_provider', objNull, true];};}; true",
    _epoch
];
GVAR(CPRToggle_MouseID) = [0xF1, [false, false, false], _toggleCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;

private _swapCode = compile format [
    "private _m = (call ACME_fnc_controlledProvider); if (isNull _m || {(_m getVariable ['ACM_circulation_CPR_Epoch', -2]) != %1}) exitWith {false}; if ((_m getVariable ['ACM_circulation_CPR_StartedEpoch', -2]) != %1) exitWith {false}; private _p = _m getVariable ['ACM_circulation_CPR_Patient', objNull]; if (isNull _p) exitWith {false}; if (isNull (_p getVariable ['ace_medical_CPR_provider', objNull]) && {isNull (_p getVariable ['ACM_breathing_BVM_Medic', objNull])} && {missionNamespace getVariable ['ACM_circulation_MedicHasBVM', false]}) then {private _why = if (isNil 'ACME_fnc_airwayConflict') then {''} else {['check', _m, _p, 'UseBVM'] call ACME_fnc_airwayConflict}; if (_why == '') then {missionNamespace setVariable ['ACM_circulation_SwapToBVM', true];} else {[_why, 2.5, _m] call ace_common_fnc_displayTextStructured;};}; false",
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
if (_notInVehicle && {(_patient getVariable ["ACME_lido_seizureState",""]) == "active"}
    && {isNull objectParent _patient} && {(isNull attachedTo _patient && {isNull (_patient getVariable ["acme_sked_litter",objNull])})}
    && {isNull (_patient getVariable ["acme_sked_litter",objNull])}
    && {(_patient getVariable ["ACME_hpmk_state",""]) == ""}
    && {!(_patient getVariable ["ACME_headElevated",false])}
    && {!(_patient getVariable ["ACM_airway_RecoveryPosition_State",false])}
    && {!([_patient] call ACME_fnc_patientAnimHeld)}) then {
    [_patient,missionNamespace getVariable ["ACME_uncon_faceUp","ACM_LyingState"],2,"cpr-faceup",_medic,1,1] call ACME_fnc_patientAnimRequest;
};
private _initialAnimation = animationState _medic;
private _startDelay = 2;
GVAR(loopCPR) = false;

// B373: authored compressions. Their hands meet the sternum from one place beside the chest only, so the
// provider is brought there while kneeling down: [entry state, loop state], and the slide to the place.
// The place is inside the collision shape of the casualty: a free provider put there is thrown back and knocked
// out (measured in game, 2026-11-17). So the provider is attached to the casualty for the episode, which also
// keeps the hands on the chest if the casualty is moved. fnc_cprCleanupLocal detaches.
private _cprMoves = ["ACME_CPR_In", "ACME_CPR"];
// The walk to the place (2026-11-27), tuned here only. CPR_WALK_MIN (m): further than this he walks, nearer he
// shuffles while kneeling. CPR_WALK_SPEED (m/s): how fast the place moves while he walks (match it to the feet in
// game). CPR_WALK_MOVE: the unarmed walk loop. CPR_SHUFFLE_TIME (s): the longest shuffle (at CPR_WALK_MIN).
// CPR_TURN_TIME (s): on arrival, the turn to the final direction. CPR_KNEEL_TIME (s): from the stand to the kneel,
// before the hands come down. CPR_PREP_TIME (s): the longest wait for the weapon to go away (and again to stand up).
#define CPR_WALK_MIN 0.5
#define CPR_WALK_SPEED 1.95
#define CPR_WALK_MOVE "ACME_WalkIn"
// crouched (kneeling) when he starts: he goes there crouched instead of standing up into a walk
#define CPR_CROUCH_MOVE "ACME_CrouchWalkIn"
#define CPR_CROUCH_SPEED 1.27
#define CPR_CROUCH_KNEEL_TIME 0.35
#define CPR_SHUFFLE_TIME 0.4
#define CPR_TURN_TIME 0.3
#define CPR_KNEEL_TIME 0.9
#define CPR_PREP_TIME 1.5
// with a weapon in his hands he puts it away first, where he is: this long before the first step
#define CPR_STOW_MIN 0.9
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
private _placeProvider = {
    params ["_medic", "_patient", "_epoch"];
    private _walkPlanned = false;
    private _alignUntil = 0;
    private _spot = if (isNil QFUNC(cprSpot) || {!isNull attachedTo _medic}) then {[]} else {[_medic, _patient] call FUNC(cprSpot)};
    if (_spot isNotEqualTo []) then {
        _spot params ["_spotPos", "_spotDir", "_spotLoop", "_spotEntry", ["_spotHold", "ACME_CPR_Hold"], ["_spotOut", "ACME_CPR_Out"], ["_spotRest", "AmovPknlMstpSnonWnonDnon"]];
        // (B439: [entry, loop, hold, exit, rest]: rest is the plain state he goes to and comes back from, the kneel, or
        // the stand for the standing set at a litter on the wheeled carrier)
        _medic setVariable [QGVAR(CPR_Moves), [_spotEntry, _spotLoop, _spotHold, _spotOut, _spotRest], false];
        // (B385: to what the casualty lies on when he is fixed to it, a litter: a unit attached to something
        // that is itself attached plays its animations at twice their speed, measured in game 2026-11-21:
        // 217 compressions a minute on the Talon II, 111 on the ground and when attached to the litter itself.)
        // (on his own anchor beside a parked carrier, acme_sked_ace fn_freeHold.sqf: from the litter, as if he
        // hung on it; that anchor is deleted whenever he is put back, and nobody may be fixed to it)
        private _anchor = _patient getVariable ["acme_sked_freeOn", objNull];
        // (his machine names the litter a moment after it attaches him to the anchor: go by what he hangs on too)
        if (isNull _anchor && {(attachedTo _patient) isKindOf "Logic"}) then {_anchor = _patient getVariable ["acme_sked_litter", objNull];};
        if (isNull _anchor) then {_anchor = _patient;};
        while {!isNull attachedTo _anchor} do {_anchor = attachedTo _anchor;};
        private _from = _anchor worldToModel (ASLToAGL getPosASL _medic);
        // (The place's height comes from fnc_cprSpot, from the casualty's body and the ground: it is no longer
        // pinned to the height the provider stood at, which left the hands above or inside the chest on a slope.)
        private _to = _anchor worldToModel (ASLToAGL _spotPos);
        private _fromDir = (getDir _medic) - (getDir _anchor);
        // ("not make the person glide into place to do CPR ... show an animation of them walking instead",
        // 2026-11-27.) Further than CPR_WALK_MIN: he walks there standing, unarmed, then turns and kneels (the
        // controller below runs it). Nearer: a short shuffle of at most CPR_SHUFFLE_TIME while he kneels, as before.
        private _alignDist = _from distance2D _to;
        private _walkThere = _alignDist > CPR_WALK_MIN;
        private _alignStart = CBA_missionTime + 0.15;
        _alignUntil = if (_walkThere) then {
            // An estimate only (the walk waits for the weapon to go away and for him to stand): the entry waits
            // for the controller to finish the walk, turn and kneel, whatever this says.
            _alignStart + (_alignDist / CPR_WALK_SPEED) + CPR_TURN_TIME + CPR_KNEEL_TIME
        } else {
            _alignStart + ((CPR_SHUFFLE_TIME * (_alignDist / CPR_WALK_MIN)) max 0.1)
        };
        // (twice: after one attachTo + setDir a unit shows facing along what it is attached to for some frames and then turns; done twice it faces right at once, measured in game B403)
        _medic attachTo [_anchor, _from];
        _medic setDir _fromDir;
        _medic attachTo [_anchor, _from];
        _medic setDir _fromDir;
        _medic setVariable [QGVAR(CPR_Attached), _patient, false];
        _medic setVariable [QGVAR(CPR_Anchor), _anchor, false];
        if (_walkThere) then {
            // [.., start: -1 until the weapon is away and he stands, then the walk's start; end: the deadline
            // for that preparation, then the arrival; "walk"; the walking direction; last re-assert of the walk;
            // stand asked; kneel asked]
            _walkPlanned = true;
            private _hadWeapon = currentWeapon _medic != "";
            private _walkDir = ((_to select 0) - (_from select 0)) atan2 ((_to select 1) - (_from select 1));
            _medic setVariable [QGVAR(CPR_Align), [_epoch, _from, _fromDir, _to, _spotDir - (getDir _anchor), -1, _alignStart + CPR_PREP_TIME, "walk", _walkDir, -1, false, false, false, _hadWeapon], false];
        } else {
            _medic setVariable [QGVAR(CPR_Align), [_epoch, _from, _fromDir, _to, _spotDir - (getDir _anchor), _alignStart, _alignUntil, "shuffle"], false];
        };
    };
    if (currentWeapon _medic != "") then {[_medic] call ACEFUNC(weaponselect,putWeaponAway);};
    // A provider who walks there kneels when he arrives (the controller asks for it).
    if (!_walkPlanned) then {[_medic, ((_medic getVariable [QGVAR(CPR_Moves), []]) param [4, "AmovPknlMstpSnonWnonDnon"]), 1] call ACEFUNC(common,doAnimation);};
};
private _planPlacement = _notInVehicle && {_fromBVM isEqualTo []} && {missionNamespace getVariable ["ACME_interventionAnimations", true]};
if (_notInVehicle && {_fromBVM isEqualTo []}) then {
    GVAR(loopCPR) = true;
    _medic setVariable [QGVAR(CPR_Loop), true, false];
} else {
    if ((missionNamespace getVariable ["ACME_interventionAnimations", true]) && {currentWeapon _medic != ""}) then {[_medic] call ACEFUNC(weaponselect,putWeaponAway);};
};

if (_initialAnimation in ["amovpercmstpsnonwnondnon", "amovpknlmstpsnonwnondnon_gear", "amovpknlmstpsnonwnondnon"]) then {
    _startDelay = 1.8;
};
if (_fromBVM isNotEqualTo []) then {_startDelay = 0.2;};

private _readyAt = CBA_missionTime + _startDelay;
_medic setVariable [QGVAR(CPR_Moves), _cprMoves, false];
private _CPRStartTime = _readyAt;
// The provider replica may be stale. Ask the owner to confirm flat even on an apparently supine patient.
private _needsLower = true;
private _lowerDeadline = CBA_missionTime + 10;
private _lowerOwner = clientOwner;
// Retries at 0.25, 0.75, 1.75 and 3.75 s (gaps 0.25, 0.5, 1, 2): the casualty's owner now also waits up to 3 s
// for this episode's state to arrive, so a retry is a backstop and a lost first request costs a quarter second.
private _lowerRetryAt = CBA_missionTime + 0.25;
private _lowerRetries = 4;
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
    _args params ["_medic", "_patient", "_notInVehicle", "_readyAt", "_CPRStartTime", "_fnc_doCPRAnimation", "_epoch", "_needsLower", "_lowerDeadline", "_lowerRetryAt", "_lowerRetries", "_lowerOwner", "_localityEpoch", "_grant", "_admitUntil", ["_begunAt", -100]];

    // A newer CPR episode owns the provider. The newer start synchronously removed these old input hooks, so the old
    // PFH retires itself only. It must not remove possibly reused handler ids or mutate any current client globals.
    if !((missionNamespace getVariable [QGVAR(CPR_LocalSession), []]) isEqualTo [_medic, _patient, _epoch]) exitWith {
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _patientCondition = isNull _patient || {(!(IS_UNCONSCIOUS(_patient)) && alive _patient)};
    private _medicCondition = isNull _medic || {!(alive _medic)} || {IS_UNCONSCIOUS(_medic)} || {!local _medic}
        || {(_medic getVariable ["ACME_providerLocalityEpoch", 0]) != _localityEpoch}
        || {_medic getVariable [QACEGVAR(captives,isHandcuffed), false]} || {_medic getVariable [QACEGVAR(captives,isSurrendering), false]};
    private _vehicleCondition = !([_medic,_patient] call ACME_fnc_patientInteractionContact);
    private _enteredVehicle = _notInVehicle && {!isNull objectParent _medic};
    private _distanceCondition = _vehicleCondition;
    private _ownsCPR = !isNull _patient
        && {(_patient getVariable [QGVAR(CPR_session), []]) isEqualTo [_medic, _epoch]}
        && {(_patient getVariable [QGVAR(CPR_Medic), objNull]) isEqualTo _medic};
    private _swapToBVM = GVAR(SwapToBVM);
    if (_needsLower) then {
        private _ack = _patient getVariable ["ACME_cprLowerReady", []];
        if ((_ack param [0, objNull]) isEqualTo _medic && {(_ack param [1, -1]) == _epoch}
            && {(_ack param [2, -1]) >= 0} && {serverTime >= (_ack select 2)}
            && {!(_patient getVariable ["ACME_headElevated", false])}) then {
            _needsLower = false;
            _args set [7, false];
        };
    };
    private _lowerTimedOut = _needsLower && {CBA_missionTime >= _lowerDeadline}
        && {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) != _epoch};
    // A window that opens between the click and the first compression is closed instead of ending the start
    // ("it says CPR cancelled a window was opened", 2026-11-27). ACE's medical menu comes back after a treatment
    // (ace_treatmentSucceded with its "reopen" pending), and since the provider walks to the chest and kneels first
    // that can be seconds after the click: the 1.5 s this allowed before were not enough. The same for the first
    // second of compressions. After that an open window ends CPR, as it always did; before it, the left button
    // and Escape cancel.
    // And the window CPR is started FROM, the medical menu itself, is still there on the next frames: closeDialog
    // does not take it away at once. The stop below read "dialog" in the same frame it had just been told to
    // close, so a start from the menu without a carrier ended at once, every time (measured in game 2026-11-28
    // with the menu open as a player has it: with a carrier it worked, because taking that off closes the menu
    // earlier; this is "doesn't always immediately start or initiate CPR if the person has no vest on"). During
    // this window an open dialog is never a reason to stop.
    private _startedAt = [-1, _args select 4] select ((_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch);
    private _dialogGrace = (_startedAt < 0 || {CBA_missionTime < _startedAt + 1}) && {_medic isEqualTo (call ACME_fnc_controlledProvider)};
    if (dialog && {_dialogGrace}) then {
        ACEGVAR(medical_gui,pendingReopen) = false;
        closeDialog 0;
    };
    private _dialogOpen = dialog && {!_dialogGrace};
    // The casualty is dragged, carried or driven away on his litter (review 2026-11-27): the provider is held at him
    // and went along in the pose with the compressions still counting. More than 1.5 m from where it began ends it.
    private _patientMoved = _notInVehicle && {!isNull _patient} && {isNull objectParent _patient}
        && {((getPosWorld _patient) distance (_medic getVariable [QGVAR(CPR_PatientAt), getPosWorld _patient])) > 1.5};

    if (_patientCondition || _medicCondition || (!_ownsCPR && {serverTime >= _admitUntil}) || _swapToBVM || _lowerTimedOut || _dialogOpen
        || {_medic getVariable [QGVAR(CPR_Cancel), false]} || {_patientMoved}
        || {_enteredVehicle} || {(!_notInVehicle && _vehicleCondition) || {(_notInVehicle && _distanceCondition)}}) exitWith {
        private _started = (_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch;
        // (held free for the look, ACME_fnc_poseFreeWatch: attached again before the stop or swap below reads it)
        if (local _medic) then {[_medic] call ACME_fnc_poseReattach;};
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
                    // (B439: the standing set's exit ends standing)
                    [{
                        params ["_medic", "_rest"];
                        if (isNull _medic || {(_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []}) exitWith {};
                        [_medic, _rest, 0] call ACEFUNC(common,doAnimation);
                    }, [_medic, ["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select ("ACME_CPR_S_" in toUpper _out)], 1.3] call CBA_fnc_waitAndExecute;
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
                [_medic, ((_medic getVariable [QGVAR(CPR_Moves), []]) param [4, "AmovPknlMstpSnonWnonDnon"]), 0] call ACEFUNC(common,doAnimation);
            };
            _medic setVariable [QGVAR(CPR_Align), [], false];
        } else {
            // The release above is skipped when the episode ends on a locality or player change while he is still
            // here, alive and awake (review 2026-11-27): the compression loop has no way out by itself, so he would
            // stay in it, unable to move. Not on a swap to the bag, which starts from this pose.
            if (!_keepForBVM && {!isNull _medic} && {local _medic} && {alive _medic} && {isNull objectParent _medic}
                && {[_medic] call ACEFUNC(common,isAwake)} && {((toLowerANSI animationState _medic) select [0, 8]) == "acme_cpr"}) then {
                [QACEGVAR(common,switchMove), [_medic, ((_medic getVariable [QGVAR(CPR_Moves), []]) param [4, "AmovPknlMstpSnonWnonDnon"])]] call CBA_fnc_globalEvent;
            };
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
            // with the oxygen he had before he swapped to compressions, if its source is still there
            private _ox = _medic getVariable ["ACME_bvmSwapOxygen", []];
            private _useOxygen = false;
            private _portable = false;
            if ((_ox param [0, objNull]) isEqualTo _patient && {_ox param [1, false]} && {CBA_missionTime < (_ox param [3, -1e6]) + 1800}) then {
                _portable = _ox param [2, false];
                _useOxygen = if (_portable) then {[_medic, _patient, "portable"] call ACME_fnc_bvmOxygenSourceAllowed} else {
                    ([_medic, _patient, "facility"] call ACME_fnc_bvmOxygenSourceAllowed) || {[_medic, _patient, "vehicle"] call ACME_fnc_bvmOxygenSourceAllowed}
                };
                if (!_useOxygen) then {_portable = false;};
            };
            [_medic, _patient, _useOxygen, _portable] call EFUNC(breathing,useBVM);
        } else {
            if (_started) then {[[LLSTRING(CPR_Stopped), "CPR stopped: the patient was moved."] select _patientMoved, [1.5, 2] select _patientMoved, _medic] call ACEFUNC(common,displayTextStructured);} else {
                // A start that ends before the first compression says why, unless the player cancelled it himself.
                private _why = switch (true) do {
                    case (isNull _patient): {""};
                    case (_patientCondition): {"CPR not started: the patient is awake."};
                    case (_lowerTimedOut): {"CPR could not start: the patient could not be laid flat. Try again."};
                    case (_enteredVehicle || {_vehicleCondition}): {"CPR not started: too far from the patient."};
                    case (!_ownsCPR): {"CPR not started: the patient's chest is taken by another provider."};
                    case (_patientMoved): {"CPR not started: the patient was moved."};
                    case (_dialogOpen): {"CPR start cancelled: a window was opened."};
                    default {""};
                };
                if (_why != "") then {[_why, 2, _medic] call ACEFUNC(common,displayTextStructured);};
            };
            if (!_medicCondition && {!isNull _patient}) then {[QEGVAR(core,openMedicalMenu), _patient] call CBA_fnc_localEvent;};
        };
    };

    // Keep paused sessions alive too. The server expires a controller that stops running.
    if (CBA_missionTime - (_medic getVariable [QGVAR(CPR_lastSeen), -100]) >= 2) then {
        _medic setVariable [QGVAR(CPR_lastSeen), CBA_missionTime, true];
    };

    // At most four retries cover a request observed before its replicated episode state. The casualty owner
    // deduplicates accepted episodes, so retries cannot replay the lower or publish a second animation.
    if (_needsLower && {_lowerRetries > 0} && {CBA_missionTime >= _lowerRetryAt}) then {
        private _ack = _patient getVariable ["ACME_cprLowerReady", []];
        if (!((_ack param [0, objNull]) isEqualTo _medic) || {(_ack param [1, -1]) != _epoch}) then {
            [_patient, "headElevStop", [_medic, _patient, false, false, true, true, _epoch, _lowerOwner]] call ACME_fnc_ownerDispatch;
        };
        _args set [9, CBA_missionTime + 0.25 * (2 ^ (5 - _lowerRetries))];
        _args set [10, _lowerRetries - 1];
    };

    if (_args select 16) then {
        if (!_needsLower && {[_patient, _args select 18] call ACME_fnc_resusPoseSettled}) then {
            [_medic, _patient, _epoch] call (_args select 17);
            _args set [16, false];
        };
    };
    if (_args select 16) exitWith {};

    // B373: bring the kneeling provider to the place beside the chest, smoothly, before the hands come down.
    private _align = _medic getVariable [QGVAR(CPR_Align), []];
    if (_align isNotEqualTo []) then {
        _align params ["_alignEpoch", "_alignFrom", "_alignFromDir", "_alignTo", "_alignToDir", "_alignStart", "_alignEnd", ["_alignMode", "shuffle"], ["_walkDir", 0], ["_walkAsserted", -1], ["_standAsked", false], ["_kneelAsked", false], ["_crouched", false], ["_hadWeapon", false]];
        if (_alignEpoch != _epoch) exitWith {_medic setVariable [QGVAR(CPR_Align), [], false];};
        private _alignAnchor = _medic getVariable [QGVAR(CPR_Anchor), _patient];
        private _fnc_turn = {params ["_a", "_b", "_k"]; _a + _k * ((((_b - _a) mod 360) + 540) mod 360 - 180)};
        // The walk (2026-11-27). He stays attached the whole way (the place is inside the casualty's shape); the
        // attach offset moves at CPR_WALK_SPEED in a straight line, height included, while he plays the walk loop.
        if (_alignMode == "walk") exitWith {
            if (_alignStart < 0) exitWith {
                // First the weapon goes away, then he stands up (if he knelt or lay), each for at most CPR_PREP_TIME.
                if (currentWeapon _medic != "" && {CBA_missionTime < _alignEnd}) exitWith {};
                // (the game counts a weapon as away at once: give the hands the time to put it there)
                if (_hadWeapon && {CBA_missionTime < _alignEnd - CPR_PREP_TIME + CPR_STOW_MIN}) exitWith {};
                // Crouched or kneeling he goes there crouched, standing he walks upright, lying he comes up to the
                // kneel first and then goes crouched ("make sure that we can crouch walk into place if we are
                // currently crouched", 2026-11-27: before, everyone stood up into the walk).
                if (stance _medic == "PRONE" && {CBA_missionTime < _alignEnd + CPR_PREP_TIME}) exitWith {
                    if (!_standAsked) then {
                        _align set [10, true];
                        [_medic, "AmovPknlMstpSnonWnonDnon", 1] call ACEFUNC(common,doAnimation);
                    };
                };
                _crouched = stance _medic != "STAND";
                _align set [12, _crouched];
                _align set [5, CBA_missionTime];
                _align set [6, CBA_missionTime + ((_alignFrom distance2D _alignTo) / ([CPR_WALK_SPEED, CPR_CROUCH_SPEED] select _crouched))];
                _align set [9, CBA_missionTime];
                // (blended from the pose he is in: he does not appear in the walk)
                ["ACME_poseMove", [_medic, [CPR_WALK_MOVE, CPR_CROUCH_MOVE] select _crouched]] call CBA_fnc_globalEvent;
            };
            private _walkMove = [CPR_WALK_MOVE, CPR_CROUCH_MOVE] select _crouched;
            private _turned = _alignEnd + CPR_TURN_TIME;
            if (CBA_missionTime < _alignEnd) exitWith {
                _medic attachTo [_alignAnchor, vectorLinearConversion [_alignStart, _alignEnd, CBA_missionTime, _alignFrom, _alignTo, true]];
                // he turns to where he walks over the first CPR_TURN_TIME
                _medic setDir ([_alignFromDir, _walkDir, linearConversion [_alignStart, _alignStart + CPR_TURN_TIME, CBA_missionTime, 0, 1, true]] call _fnc_turn);
                // Without walking input the engine takes a unit out of a walk loop: put it back, at most 4 times a second.
                if ((toLowerANSI animationState _medic) != (toLowerANSI _walkMove) && {CBA_missionTime >= _walkAsserted + 0.25}) then {
                    _align set [9, CBA_missionTime];
                    ["ACME_poseMove", [_medic, _walkMove]] call CBA_fnc_globalEvent;
                };
            };
            _medic attachTo [_alignAnchor, _alignTo];
            if (CBA_missionTime < _turned) exitWith {
                _medic setDir ([_walkDir, _alignToDir, linearConversion [_alignEnd, _turned, CBA_missionTime, 0, 1, true]] call _fnc_turn);
            };
            _medic setDir _alignToDir;
            // (B439: or stands, for the standing set: the stand from a crouch takes the kneel's time)
            private _rest = ((_medic getVariable [QGVAR(CPR_Moves), []]) param [4, "AmovPknlMstpSnonWnonDnon"]);
            if (!_kneelAsked) then {
                _align set [11, true];
                [_medic, _rest, 1] call ACEFUNC(common,doAnimation);
            };
            // The entry (below) waits until this is cleared: walk, turn and kneel are over.
            if (CBA_missionTime >= _turned + ([CPR_KNEEL_TIME, CPR_CROUCH_KNEEL_TIME] select (_crouched && {_rest == "AmovPknlMstpSnonWnonDnon"}))) then {_medic setVariable [QGVAR(CPR_Align), [], false];};
        };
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
        if (_needsLower) exitWith {};
        // Still walking, turning or kneeling to the place (or shuffling to it): the hands come down after that.
        if ((_medic getVariable [QGVAR(CPR_Align), []]) isNotEqualTo []) exitWith {};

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
        if (_medic isEqualTo (call ACME_fnc_controlledProvider)) then {[true] call ACME_fnc_bvmWatch;};

        if (_grant isEqualTo []) then {
            [QGVAR(handleCPR), [_patient, _CPRStartTime], _patient] call CBA_fnc_targetEvent;
        } else {
            [_patient,"resus",["start","cpr",_medic,_grant select 1,_grant select 2,_grant select 3,_grant select 4,_epoch,serverTime,[]]] call ACME_fnc_ownerDispatch;
        };
        if (_notInVehicle) then {[_medic, _epoch] call _fnc_doCPRAnimation;};
    };

    // Multiplayer (review 2026-11-27): the "start" above went to the casualty's owner once. If it is dropped there
    // (the owner had the provider somewhere else for a moment, or it came late) nothing delivers compressions and
    // the hint says "paused" right after the start. Ask again every half second for the first seconds, as the BVM
    // does with its "activate"; the owner takes only the first one.
    if (_grant isNotEqualTo [] && {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch}
        && {CBA_missionTime < (_args select 4) + 6}
        && {!((_patient getVariable [QACEGVAR(medical,CPR_provider), objNull]) isEqualTo _medic)}
        && {CBA_missionTime >= (missionNamespace getVariable ["ACME_cprStartNext", 0])}) then {
        missionNamespace setVariable ["ACME_cprStartNext", CBA_missionTime + 0.5];
        [_patient,"resus",["start","cpr",_medic,_grant select 1,_grant select 2,_grant select 3,_grant select 4,_epoch,serverTime,[]]] call ACME_fnc_ownerDispatch;
    };

    // The ventilator intentionally publishes through ACM's BVM provider channel so native gas-exchange code sees
    // mechanical ventilation. That provider may appear/disappear as delivered minute ventilation crosses its
    // validity threshold. A BVM/ventilation-state change is not a CPR pause/resume event: only a real change in
    // cprActive may announce "Continued CPR"/"CPR paused" or restart/stop the compression animation.
    private _cprNow = [_patient] call EFUNC(core,cprActive);
    // Sample confirmed compressions, never the animation or the network grace
    // period below. The controller retires before this point on locality loss.
    private _lastSample = _args param [19, -1];
    if (_cprNow && {(_patient getVariable [QACEGVAR(medical,CPR_provider), objNull]) isEqualTo _medic}
        && {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch}) then {
        // Seed both stamina systems on entry or resume. Arma regenerates while
        // kneeling, so update its local bar more often than the public effort.
        // ACE handles subsequent deductions on its own recovery tick.
        if (_lastSample < 0 || {!(missionNamespace getVariable [QACEGVAR(advanced_fatigue,enabled), false])
            && {CBA_missionTime - (_args param [20, -1]) >= 0.1}}) then {
            [_medic, _lastSample < 0] call FUNC(cprStamina);
            _args set [20, CBA_missionTime];
        };
        if (_lastSample < 0 || {CBA_missionTime - _lastSample >= 1}) then {
            [_medic, _lastSample] call FUNC(cprEffort);
            _args set [19, CBA_missionTime];
        };
    } else {
        if (_lastSample >= 0) then {
            _args set [19, -1];
            _medic setVariable [QGVAR(cprStaminaSample), [], false];
        };
    };
    // The casualty's owner takes the start and tells everyone who compresses: until that has come back (the way there
    // and back over the network) nobody seems to, and he was shown "CPR paused", put in the resting pose and then
    // "Continued CPR" (measured 2026-12-24). For up to 2 s from the start it counts as going on.
    if (_cprNow) then {
        if ((_medic getVariable [QGVAR(CPR_SeenEpoch), -1]) != _epoch) then {_medic setVariable [QGVAR(CPR_SeenEpoch), _epoch, false];};
    } else {
        if (_grant isNotEqualTo [] && {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch}
            && {(_medic getVariable [QGVAR(CPR_SeenEpoch), -1]) != _epoch}
            && {CBA_missionTime < (_args select 4) + 2}) then {_cprNow = true;};
    };
    private _bvmNow = [_patient] call EFUNC(core,bvmActive);
    private _cprWasActive = GVAR(CPRActive);
    private _bvmWasActive = GVAR(BVMActive);
    private _cprChanged = _cprNow isNotEqualTo _cprWasActive;
    private _bvmChanged = _bvmNow isNotEqualTo _bvmWasActive;

    // Not before the compressions have started (review 2026-11-27): with somebody already bagging, or a ventilator
    // running, the first tick saw "BVM changed" and wrote CPR_Loop and isPerformingCPR false for the whole episode
    // (the start below sets CPRActive itself, so no later tick saw a change). That is the usual two-provider case.
    if ((_cprChanged || _bvmChanged) && {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch}) then {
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
                // (the right button pauses and continues here too: say so, and show it, as without a bagger)
                [LLSTRING(CPR_Stop), [LLSTRING(CPR_Continue), LLSTRING(CPR_Pause)] select _cprNow, ""] call ACEFUNC(interaction,showMouseHint);
                GVAR(BVMActive) = true;
                GVAR(CPRActive) = _cprNow;
                GVAR(loopCPR) = GVAR(CPRActive);
                _medic setVariable [QGVAR(CPR_Loop), GVAR(CPRActive), false];
                if (_cprChanged) then {
                    if (_cprNow) then {
                        [LLSTRING(CPR_Continued), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                        if (_notInVehicle) then {[_medic, _epoch] call _fnc_doCPRAnimation;};
                    } else {
                        if (_notInVehicle && {missionNamespace getVariable ["ACME_interventionAnimations", true]}) then {[QACEGVAR(common,switchMove), [_medic, (_medic getVariable [QGVAR(CPR_Moves), []]) param [2, "ACME_CPR_Hold"]]] call CBA_fnc_globalEvent;};
                        [LLSTRING(CPR_Paused), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
                    };
                };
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
}, 0, [_medic, _patient, _notInVehicle, _readyAt, _CPRStartTime, _fnc_doCPRAnimation, _epoch, _needsLower, _lowerDeadline, _lowerRetryAt, _lowerRetries, _lowerOwner, _localityEpoch, _grant, serverTime + ([0,5] select (!(_grant isEqualTo []))), CBA_missionTime, _planPlacement, _placeProvider, []]] call CBA_fnc_addPerFrameHandler;

GVAR(CPR_ControllerPFH) = _controller;
