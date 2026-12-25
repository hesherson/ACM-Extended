// the hang bag tick. it keeps the flow boost active, hard-locks the body translation and heading, and restores the
// raised-arm loop only if another system actually knocks it out. the locomotion and stance input is consumed
// separately, so this watchdog does not repeatedly restart the animation.
params ["_args", "_pfhId"];
_args params ["_medic", "_patient"];

// B127: the stored PFH id plus patient is the Hang Bag episode identity. An old callback must never see a later
// ACME_hang_Active=true and lower the new bag because its old patient went out of range or changed state.
if (isNull _medic) exitWith {[_pfhId] call CBA_fnc_removePerFrameHandler;};
if ((_medic getVariable ["ACME_hang_PFH", -1]) != _pfhId
    || {!((_medic getVariable ["ACME_hang_Patient", objNull]) isEqualTo _patient)}) exitWith {
    [_pfhId] call CBA_fnc_removePerFrameHandler;
};
if (!alive _medic || {!(_medic getVariable ["ACME_hang_Active", false])}) exitWith {
    [false, _medic] call ACME_fnc_hangBagStop;
    [_pfhId] call CBA_fnc_removePerFrameHandler;
};
if !(local _medic) exitWith {
    [true, _medic] call ACME_fnc_hangBagStop;
    [_pfhId] call CBA_fnc_removePerFrameHandler;
};
// the system toggle. it is the same rule as direct pressure: disabling the system lowers the bag cleanly instead of
// leaving the medic locked holding it.
if !(missionNamespace getVariable ["ACME_sys_hang", true]) exitWith {
    [false, _medic] call ACME_fnc_hangBagStop;
};

private _stop = false;
private _why = "";
if (isNull _patient) then { _stop = true; _why = "Patient gone. Bag lowered."; };
private _outlet = _medic getVariable ["ACME_hang_BagHelper", objNull];
if (!_stop && {!isNull _outlet}) then {
    private _span = [_medic getVariable ["ACME_hang_LineAnchor", objNull], _outlet,
        _medic getVariable ["ACME_hang_Rope", objNull]] call ACME_fnc_ivLineSpan;
    if ([_outlet, _span select 0, _span select 1, CBA_missionTime] call ACME_fnc_ivLinePulled) then {
        // v1.4.1.2: the snapped line pulls out the field IV only, or the whole IV without one (fn_ivLineSnap.sqf)
        private _snapped = ["send", _patient, _medic getVariable ["ACME_hang_Part", ""], _medic getVariable ["ACME_hang_Line", []], _medic] call ACME_fnc_ivLineSnap;
        // (B430: with a bag in the other hand too, only this one comes down)
        if ((_medic getVariable ["ACME_hang2_Active", false]) && {[_medic, 0, _snapped + " Bag lowered."] call ACME_fnc_hangBagSecondDrop}) exitWith {};
        _stop = true;
        _why = _snapped + " Bag lowered.";
    };
};
// (B451: handcuffed, or with his hands up, he cannot hold it either)
if (!_stop && {!isNull objectParent _medic || {_medic getVariable ["ACE_isUnconscious", false]}
    || {_medic getVariable ["ace_captives_isHandcuffed", false]} || {_medic getVariable ["ace_captives_isSurrendering", false]}}) then {
    _stop = true;
    _why = "Bag lowered.";
};
// (climbing takes both hands: on a ladder the bag went up with him, the arm still raised)
if (!_stop && {"ladder" in (toLowerANSI animationState _medic)}) then {
    _stop = true;
    _why = "Both hands on the ladder. Bag lowered.";
};
// (nor while he rolls, intubates or listens to somebody: a raised bag needs one hand all the time)
if (!_stop && {[_medic] call ACME_fnc_bothHandsCare}) then {
    _stop = true;
    _why = "Both hands are needed. Bag lowered.";
};
if (_stop) exitWith {
    if (_why != "") then { [_why, 2, _medic] call ace_common_fnc_displayTextStructured; };
    [true, _medic] call ACME_fnc_hangBagStop;
};
// B430: the bag in the other hand has its own line and its own reach
if (_medic getVariable ["ACME_hang2_Active", false]) then {
    private _outlet2 = _medic getVariable ["ACME_hang2_BagHelper", objNull];
    if (isNull _outlet2) exitWith {};
    private _span2 = [_medic getVariable ["ACME_hang2_LineAnchor", objNull], _outlet2,
        _medic getVariable ["ACME_hang2_Rope", objNull]] call ACME_fnc_ivLineSpan;
    if ([_outlet2, _span2 select 0, _span2 select 1, CBA_missionTime] call ACME_fnc_ivLinePulled) then {
        private _snapped = ["send", _patient, _medic getVariable ["ACME_hang2_Part", ""], _medic getVariable ["ACME_hang2_Line", []], _medic] call ACME_fnc_ivLineSnap;
        [_medic, 1, _snapped + " Bag lowered."] call ACME_fnc_hangBagSecondDrop;
    };
};
// With a bag in each hand there is none left for a treatment: the second one comes down for it, as with one bag up from the
// start. (Not for the progress bar it was raised with, which is closing as it goes up.)
if (_medic getVariable ["ACME_hang2_Active", false] && {!isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}
    && {(CBA_missionTime - (_medic getVariable ["ACME_hang2_RaisedAt", 0])) > 1}) then {
    [_medic, 1, "A hand is needed. Second bag lowered."] call ACME_fnc_hangBagSecondDrop;
};

// The owner reply, not replicated holder writes from another client, determines acceptance.
if ((_medic getVariable ["ACME_hang_ClaimOwner", -1]) != clientOwner
    || {(_medic getVariable ["ACME_hang_ClaimEpoch", -1]) != ([_patient] call ACME_fnc_clinicalEpoch)}
    || {(_medic getVariable ["ACME_hang_PlayerBound", false]) && {!(_medic isEqualTo (call ACME_fnc_controlledProvider))}}) exitWith {
    [true, _medic] call ACME_fnc_hangBagStop;
};
if !(_medic getVariable ["ACME_hang_Claimed", false]) exitWith {
    if (serverTime - (_medic getVariable ["ACME_hang_ClaimRequestedAt", 0]) >= 5) then {
        [true, _medic] call ACME_fnc_hangBagStop;
    };
};
if (serverTime - (_medic getVariable ["ACME_hang_ClaimAckAt", 0]) >= 6) exitWith {
    [true, _medic] call ACME_fnc_hangBagStop;
};
// Reuse the existing tick, but send at most one renewal every two seconds, never at 20 Hz.
if (serverTime - (_medic getVariable ["ACME_hang_ClaimRequestedAt", 0]) >= 2) then {
    _medic setVariable ["ACME_hang_ClaimRequestedAt", serverTime, false];
    private _sequence = (_medic getVariable ["ACME_hang_ClaimSequence", 0]) + 1;
    _medic setVariable ["ACME_hang_ClaimSequence", _sequence, false];
    [_patient, "hangBagRenew", [_medic, _medic getVariable ["ACME_hang_Start", -1],
        missionNamespace getVariable ["ACME_hang_flowMult", 1.75],
        _medic getVariable ["ACME_hang_ClaimEpoch", -1], clientOwner, _sequence, serverTime]] call ACME_fnc_ownerDispatch;
};

// A local owner can reject the renewal synchronously and stop this episode.
if !(_medic getVariable ["ACME_hang_Active", false]) exitWith {};

// auto-lower when the bag confirmed at activation drains or disconnects. Other bags can keep flowing on this limb.
private _doneTransfusing = false;
if (_medic getVariable ["ACME_hang_sawFlow", false]) then {
    private _part = _medic getVariable ["ACME_hang_Part", ""];
    private _line = _medic getVariable ["ACME_hang_Line", []];
    _doneTransfusing = ([_patient, _part, _line] call ACME_fnc_ivRunningBag) isEqualTo [];
};
// B430: with two bags up, the one that ran dry or was disconnected comes down and the other stays up
if ((_medic getVariable ["ACME_hang2_Active", false])
    && {([_patient, _medic getVariable ["ACME_hang2_Part", ""], _medic getVariable ["ACME_hang2_Line", []]] call ACME_fnc_ivRunningBag) isEqualTo []}) then {
    [_medic, 1, "Transfusion complete. Bag lowered."] call ACME_fnc_hangBagSecondDrop;
};
if (_doneTransfusing && {_medic getVariable ["ACME_hang2_Active", false]}
    && {[_medic, 0, "Transfusion complete. Bag lowered."] call ACME_fnc_hangBagSecondDrop}) then {_doneTransfusing = false;};
if (_doneTransfusing) exitWith {
    ["Transfusion complete. Bag lowered.", 2, _medic] call ace_common_fnc_displayTextStructured;
    [true, _medic] call ACME_fnc_hangBagStop;  // this hides the hint. the exitwith here means the tick will not re-assert it.
};

// keep the cancel prompt up: recreate it if a HUD refresh cleared the control, and only while the hang is genuinely
// still active. during teardown, from a completed transfusion, RMB or esc, hangBagStop has already cleared
// ACME_hang_Active and hidden the hint, and without this guard a trailing tick would re-create the prompt and
// leave it stuck on screen after the bag has lowered.
if (hasInterface
    && {_medic getVariable ["ACME_hang_Active", false]}
    && {isNull (uiNamespace getVariable ["ACME_hang_HintCtrl", controlNull])}) then {
    [true] call ACME_fnc_hangBagHint;
};

// B395 arm-gesture hold: the body is the provider's own, so there is no full-body pose to watch. Keep the arm up:
// if another gesture (a hand signal, a weapon gesture) replaced the hold, play the hold again, at most every
// ACME_hang_gestureReassertSec. Going prone is held off by the input lock; if the stance is forced prone anyway,
// lower the bag (the arm pose is not made for lying).
if (_medic getVariable ["ACME_hang_GestureMode", false]) exitWith {
    if !(missionNamespace getVariable ["ACME_interventionAnimations", true]) exitWith {};
    // not before fn_hangBagActivate has raised the bag (it may still be waiting for empty hands; it ends the
    // hold itself if they never come)
    if ((_medic getVariable ["ACME_hang_Pose", ""]) != "gesture") exitWith {};
    if (stance _medic == "PRONE") exitWith {
        ["Bag lowered.", 2, _medic] call ace_common_fnc_displayTextStructured;
        [true, _medic] call ACME_fnc_hangBagStop;
    };
    if (CBA_missionTime < (_medic getVariable ["ACME_hang_GestureAssertAt", 0])) exitWith {};
    // (B430: the hold for the hands in use: right arm, left arm or both, fn_hangBagArms.sqf)
    private _hold = [_medic, "hold"] call ACME_fnc_hangBagArms;
    // Yield to an intervening action (reload, throw, weapon change, etc.).
    private _layer = toLowerANSI gestureState _medic;
    if !(_layer in ["","<none>","gestureempty"] || {_layer find "aidl" == 0} || {_layer find "acme_hangbag" == 0}) exitWith {};
    // tell the other machines (late joiners included) every few seconds; they only act if theirs differs
    if (CBA_missionTime >= (_medic getVariable ["ACME_hang_GestureShareAt", 0])) then {
        _medic setVariable ["ACME_hang_GestureShareAt", CBA_missionTime + 5];
        [_medic, _hold, true] call ACME_fnc_hangBagGesture;
    };
    // (standing or crouching: the stance's own version, so a change of stance swaps it)
    private _want = _hold + (["", "K"] select (stance _medic == "CROUCH"));
    if (_layer != toLowerANSI _want) then {
        [_medic, _hold] call ACME_fnc_hangBagGesture;
        _medic setVariable ["ACME_hang_GestureAssertAt", CBA_missionTime + (missionNamespace getVariable ["ACME_hang_gestureReassertSec", 1.5])];
    };
};

// Input-lock key handlers already consume locomotion. Never correct player translation/heading with setPosASL,
// setDir or velocity writes here: those transforms caused the reported slow rightward slide and can fight vehicle/
// animation state. Likewise, do not continuously restart the full-body pose; repeated animation assertions can
// produce the engine jump/footstep sound loop. If another system genuinely knocks the hold pose out after the
// entry grace period, lower the bag cleanly and return control instead of wrestling the animation graph.
private _graceUntil = _medic getVariable ["ACME_hang_PoseRetryAt", 0];
if ((missionNamespace getVariable ["ACME_interventionAnimations", true]) && {CBA_missionTime >= _graceUntil}) then {
    private _animNow = toLower animationState _medic;
    if (_animNow != toLower (_medic getVariable ["ACME_hang_Pose", "ACME_Acts_JetsCrewaidFCrouchThumbup_loop"])) exitWith {
        [true, _medic] call ACME_fnc_hangBagStop;
    };
};
