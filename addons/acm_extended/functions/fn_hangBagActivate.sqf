// Presentation begins only after the patient owner accepts the exact Hang Bag claim.
// Original bag, rope, pose, log and observer art are retained from hangBagStart.
params ["_medic", "_patient", "_bodyPart", "_fluidType"];
if (isNull _medic || {!local _medic} || {!(_medic getVariable ["ACME_hang_Active", false])}
    || {!(_medic getVariable ["ACME_hang_Claimed", false])}) exitWith {};
// A short raise timer or a slow weapon mod can deliver the clinical ACK before provider preflight finishes.
// The claim/heartbeat remains valid while presentation waits. No props or pose start until empty hands and
// the preparation handoff are ready. Capture the exact episode so cancellation/restart cannot revive this job.
if ((missionNamespace getVariable ["ACME_interventionAnimations", true]) && {
    (_medic getVariable ["ACME_hang_Raising", false] && {!(_medic getVariable ["ACME_hang_PrepComplete", false])})
        || {!([_medic] call ACME_fnc_medicAnimationReady)}
}) exitWith {
    private _episode = _medic getVariable ["ACME_hang_Start", -1];
    private _locality = _medic getVariable ["ACME_providerLocalityEpoch", 0];
    private _kitEpoch = _medic getVariable ["ACME_equipmentKitEpoch", 0];
    private _until = CBA_missionTime + 3.8;
    _medic setVariable ["ACME_hang_PoseRetryAt", _until];
    private _retry = {
        params ["_medic", "_patient", "_bodyPart", "_fluidType", "_episode", "_locality", "_kitEpoch", "_until", "_again"];
        if (isNull _medic || {!local _medic}
            || {(_medic getVariable ["ACME_hang_Start", -2]) != _episode}
            || {(_medic getVariable ["ACME_providerLocalityEpoch", 0]) != _locality}
            || {(_medic getVariable ["ACME_equipmentKitEpoch", 0]) != _kitEpoch}
            || {!(_medic getVariable ["ACME_hang_Active", false])}
            || {!(_medic getVariable ["ACME_hang_Claimed", false])}) exitWith {};
        private _ready = !(missionNamespace getVariable ["ACME_interventionAnimations", true]) || {
            [_medic] call ACME_fnc_medicAnimationReady && {
                !(_medic getVariable ["ACME_hang_Raising", false]) || {_medic getVariable ["ACME_hang_PrepComplete", false]}
            }
        };
        if (_ready) exitWith {[_medic, _patient, _bodyPart, _fluidType] call ACME_fnc_hangBagActivate;};
        if (CBA_missionTime >= _until) exitWith {[true, _medic] call ACME_fnc_hangBagStop;};
        [_again, _this, 0.05] call CBA_fnc_waitAndExecute;
    };
    [_retry, [_medic, _patient, _bodyPart, _fluidType, _episode, _locality, _kitEpoch, _until, _retry], 0.05]
        call CBA_fnc_waitAndExecute;
};
_medic setVariable ["ACME_hang_Raising", false];
if (dialog) then { closeDialog 0; };

private _match = [_patient, _bodyPart, _medic getVariable ["ACME_hang_Line", []]] call ACME_fnc_ivRunningBag;
if (_match isEqualTo []) exitWith {[true, _medic] call ACME_fnc_hangBagStop;};
_match params ["_part", "_row"];
private _line = [_row param [3, -1], _row param [4, true], _row param [8, ""]];
_medic setVariable ["ACME_hang_Part", _part];
_medic setVariable ["ACME_hang_Line", _line];
_medic setVariable ["ACME_hang_sawFlow", true];
_fluidType = [_patient, _part, _line select 0, _row] call ACME_fnc_hangBagFluidType;
private _volume = _row param [6, _row select 1];
private _vol = if (_volume <= 375) then {250} else { if (_volume <= 750) then {500} else {1000} };

private _texFluid = switch (_fluidType) do {
    case "blood":  {"blood"};
    case "plasma": {"plasma"};
    default        {"saline"};
};
private _bagModelClass = switch (_vol) do {
    case 250:  {"ACME_IVBagObject_250"};
    case 1000: {"ACME_IVBagObject_1000"};
    default    {"ACME_IVBagObject"};
};
// an explicit bagclass override still wins if it is set to a non-default class. it is a tuning hook.
private _override = missionNamespace getVariable ["ACME_hang_bagClass", "ACME_IVBagObject"];
if (_override != "" && {_override != "ACME_IVBagObject"}) then { _bagModelClass = _override; };

// Cosmetic-only local simple object. A networked ThingX hanging from a player's hand can participate in local
// collision/ownership updates and is unnecessary for presentation. Reading the configured model preserves the
// exact ACE bag art while making the hand prop geometry-free and non-physical.
private _bagModel = getText (configFile >> "CfgVehicles" >> _bagModelClass >> "model");
// B395: made from the class (not the model path): only then does the engine know the bag's texture slot ("camo"), and
// saline or plasma showed with the model's own blood texture.
if (_bagModel != "") then {_bagModel = _bagModelClass;};
private _bag = if (_bagModel != "") then { createSimpleObject [_bagModel, [0,0,0], true] } else { objNull };
private _bagTexture = if (_fluidType == "plasmalyte") then {
    format ["\acm_extended\data\iv_bag\IVBag_plasmalyte_%1ml_ca.paa", _vol]  // B396: Plasma-Lyte's own label (tools/build_plasmalyte_bag.py)
} else {format ["\z\ace\addons\medical_treatment\data\IVBag_%1_%2ml_ca.paa", _texFluid, _vol]};
if (!isNull _bag) then { _bag setObjectTexture [0, _bagTexture]; };
_medic setVariable ["ACME_hang_FluidType", _fluidType, true];
// the per-volume hand placement, from the live tuner. the bag euler is shared across volumes.
private _handOffset = missionNamespace getVariable [
    format ["ACME_hang_handOffset_%1", _vol],
    [-0.186979, -0.0842273, -0.0190512]  // a 500 ml fallback.
];
_bag attachTo [_medic,
    _handOffset,
    (missionNamespace getVariable ["ACME_hang_handSel", "RightHand"]), true];
[_bag, missionNamespace getVariable ["ACME_hang_bagEuler", [-106.246,70.3435,179.392]]] call BIS_fnc_setObjectRotation;
_medic setVariable ["ACME_hang_Bag", _bag];

// the weapon was already stowed by fn_hangbagprep. do not issue another asynchronous SwitchWeapon here, because
// that second command was completing after the pose started and knocking the raised arm animation back out.
// B395: standing or crouching, the arm alone raises the bag (right-arm gesture, the old hold's own raise RTM) and
// the provider keeps their stance, movement (walking pace) and head. Prone, or with gesture mode off, the old
// full-body hold below.
private _gestureMode = (_medic getVariable ["ACME_hang_GestureMode", false]) && {stance _medic != "PRONE"}
    && {missionNamespace getVariable ["ACME_interventionAnimations", true]};
_medic setVariable ["ACME_hang_GestureMode", _gestureMode];
if (_gestureMode) then {
    // The transfusion menu can hand off its fixed crouch to the new hold.
    // Retire its deferred pose, release the stance and leave a stationary medical loop once.
    [_medic, true] call ACME_fnc_menuPoseStop;
    _medic setUnitPos "AUTO";
    if ((toLowerANSI animationState _medic) in ["acm_genericcontinuous","acm_pronecontinuous"]) then {
        ["ace_common_switchMove", [_medic, "AmovPknlMstpSnonWnonDnon"]] call CBA_fnc_globalEvent;
    };
    private _inTime = missionNamespace getVariable ["ACME_hang_gestureInTime", 1.0];
    _medic setVariable ["ACME_hang_Prone", false];
    _medic setVariable ["ACME_hang_Pose", "gesture"];
    _medic setVariable ["ACME_hang_PoseRetryAt", CBA_missionTime + _inTime + 0.2];
    _medic setVariable ["ACME_hang_GestureAssertAt", CBA_missionTime + _inTime - 0.05];
    [_medic, missionNamespace getVariable ["ACME_hang_gestureIn", "ACME_HangBagArmUp"]] call ACME_fnc_hangBagGesture;
    _medic setVariable ["ACME_hang_GestureShareAt", CBA_missionTime + _inTime + 0.3];
    [_medic, "forceWalk", "ACME_hangBag", true] call ace_common_fnc_statusEffect_set;
    [_medic, true, true] call ACME_fnc_hangBagInputLock;
} else {
    private _prone = _medic getVariable ["ACME_hang_Prone", stance _medic == "PRONE"];
    private _pose = [_medic, missionNamespace getVariable ["ACME_hang_poseAnim", "ACME_Acts_JetsCrewaidFCrouchThumbup_loop"], _prone] call ACME_fnc_providerAnimation;
    _prone = _prone || {_pose == "ACM_ProneContinuous"};
    _medic setVariable ["ACME_hang_Prone", _prone];
    private _episodeStart = _medic getVariable ["ACME_hang_Start", -1];
    private _localityEpoch = _medic getVariable ["ACME_providerLocalityEpoch", 0];
    // The stock Acts_* _in RTM contains cinematic root translation. That movement was being applied to the live
    // provider and is the source of the ground slide. The progress-bar/prep sequence already supplies the visible
    // crouch entry, so blend directly from that in-place crouch into the stationary raised-bag hold. Keep the local
    // variable name for the existing animation contract test: the Hang Bag "in" request is now deliberately the hold.
    private _inAnim = _pose;
    private _inTime = 0.45;
    _medic setVariable ["ACME_hang_Pose", _pose];
    _medic setVariable ["ACME_hang_PoseRetryAt", CBA_missionTime + _inTime + 0.5];
    [_medic, _inAnim, 1.4, 1, true] call ACME_fnc_doAnimHeld;
    // One failsafe only. There is no position correction, setPos/setDir loop, or repeated pose wrestling.
    [{
        params ["_medic", "_pose", "_episodeStart", "_localityEpoch"];
        if (!isNull _medic && {local _medic}
            && {(_medic getVariable ["ACME_hang_Start", -2]) == _episodeStart}
            && {(_medic getVariable ["ACME_providerLocalityEpoch", 0]) == _localityEpoch}
            && {_medic getVariable ["ACME_hang_Active", false]}
            && {(toLower animationState _medic) != toLower _pose}) then {
            _pose = [_medic, _pose] call ACME_fnc_providerAnimation;
            if (stance _medic == "PRONE" || {_pose == "ACM_ProneContinuous"}) then {_medic setVariable ["ACME_hang_Prone", true];};
            _medic setVariable ["ACME_hang_Pose", _pose];
            [_medic, _pose, 1] call ACME_fnc_doAnim;
        };
    }, [_medic, _pose, _episodeStart, _localityEpoch], _inTime] call CBA_fnc_waitAndExecute;
    [_medic, true] call ACME_fnc_hangBagInputLock;
};

private _endpoint = [_part, _line select 0, _line select 1] call ACME_fnc_ivPatientEndpoint;
_endpoint params ["_bone", "_lineEnd"];
private _offsetKey = format ["ACME_hang_siteOffset_%1_%2_%3", _part, _line select 0, _line select 1];
_lineEnd = missionNamespace getVariable [_offsetKey, _lineEnd];
private _anchor = if (_bone == "") then {objNull} else {[_patient, _lineEnd, _bone] call ACME_fnc_ivLineAnchor};
_medic setVariable ["ACME_hang_LineAnchor", _anchor];
_medic setVariable ["ACME_hang_TuneContext", [_vol, _bone, _offsetKey, _lineEnd]];
private _bagOut = getArray (configFile >> "CfgVehicles" >> _bagModelClass >> "ACME_lineOutlet");
private _bagHelper = [_bag, _bagOut] call ACME_fnc_ivLineAnchor;
if (!isNull _bagHelper) then {
    _bagHelper disableCollisionWith _medic;
    if (!isNull _anchor) then {_bagHelper disableCollisionWith _anchor;};
};
_medic setVariable ["ACME_hang_BagHelper", _bagHelper];
private _ropeClass = switch (_fluidType) do {
    case "blood":  { "ACME_IVLine_Rope_Blood" };
    case "plasma": { "ACME_IVLine_Rope_Plasma" };
    default        { missionNamespace getVariable ["ACME_hang_ropeClass", "ACME_IVLine_Rope"] };
};
private _rope = objNull;
if ((missionNamespace getVariable ["ACME_hang_useRope", true]) && {!isNull _anchor} && {!isNull _bagHelper}) then {
    _rope = [
        _anchor,
        [0, 0, 0],
        _bagHelper,
        [0, 0, 0],
        (missionNamespace getVariable ["ACME_hang_lineLength", 3]),
        (missionNamespace getVariable ["ACME_hang_lineSagSegs", 24]),
        _ropeClass
    ] call ACME_fnc_ivLineCreate;
};
_medic setVariable ["ACME_hang_Rope", _rope];
if (!isNull _rope) then {_rope setVariable ["ACME_ivLineBinding", [_medic, "ACME_hang_Rope"]];};
_medic setVariable ["ACME_hang_RopeShown", !isNull _rope, true];

// Replicate the visual description, never the IDs of local props. Each observing client builds its own
// matching hand bag, endpoints and custom rope, including clients which join during this hold.
private _visualEpoch = (_medic getVariable ["ACME_hang_VisualEpoch", 0]) + 1;
_medic setVariable ["ACME_hang_VisualEpoch", _visualEpoch, true];
_medic setVariable ["ACME_hang_VisualEpisode", [_visualEpoch, true], true];
private _visualJip = format ["ACME_hangVisual_%1_%2", netId _medic, _visualEpoch];
_medic setVariable ["ACME_hang_VisualJip", _visualJip];
private _deployed = ([_anchor, _bagHelper, _rope] call ACME_fnc_ivLineSpan) select 1;
private _visualData = [_patient, _bagModel, _bagTexture, _handOffset,
    missionNamespace getVariable ["ACME_hang_handSel", "RightHand"],
    missionNamespace getVariable ["ACME_hang_bagEuler", [-106.246,70.3435,179.392]],
    _bone, _lineEnd, _bagOut, _ropeClass, _deployed,
    missionNamespace getVariable ["ACME_hang_lineSagSegs", 24],
    missionNamespace getVariable ["ACME_hang_useRope", true]];
["ACME_hangBagVisualSync", [_medic, _visualEpoch, "show", _visualData, clientOwner], _visualJip] call CBA_fnc_globalEventJIP;
[_visualJip, _medic] call CBA_fnc_removeGlobalEventJIP;

// a persistent on-screen cancel prompt, up for the whole hold.
[true] call ACME_fnc_hangBagHint;

private _debugOn = missionNamespace getVariable ["ACME_debug_enabled", false];
[format ["Bag up. Flow boosted x%1. IV line: %2 m.%3",
    (_patient getVariable ["ACME_hang_flowMult", 1.75]) toFixed 2,
    _deployed toFixed 2,
    (if (_debugOn) then { " F2 opens placement tuning." } else { "" })], 5, _medic] call ace_common_fnc_displayTextStructured;
if (!isNil "ace_medical_treatment_fnc_addToLog") then {
    [_patient, "activity",
 "%1 raised the IV bag (gravity-assisted high flow)",
 "IV bag elevated, gravity high flow, %1",
 [[_medic, false, true] call ace_common_fnc_getName]] call ACME_fnc_medLog;
};

// the placement tuner is a debug dev tool, so only auto-open it when debug features are enabled and the toggle is
// on. in normal play, hanging a bag must not pop the slider dialog.
if (_debugOn && {missionNamespace getVariable ["ACME_hang_autoTuner", true]}) then {
    [{ if ((call ACME_fnc_controlledProvider) getVariable ["ACME_hang_Active", false]) then { [] call ACME_fnc_hangBagTuneOpen; }; }, [], 0.8] call CBA_fnc_waitAndExecute;
};
