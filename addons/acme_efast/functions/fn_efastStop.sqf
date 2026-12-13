// ACME eFAST (dev only): the scan ends.
// [reason] call ACME_fnc_efastStop -> true when it took a scan (or a half set-up one) down.
// Safe to call any number of times and from every path: the right mouse button, the window's onUnload (Esc), the
// tick's watchdog, the medic's death, a failed begin. It works on whatever is there: with the medic dead or
// unconscious, with the casualty deleted. The window's onUnload calls it again while it is closing the window
// itself: that second call returns at once. The casualty is left as he lies.
disableSerialization;
params [["_reason", "", [""]]];

if (missionNamespace getVariable ["ACME_EFAST_stopping", false]) exitWith {false};
private _fromUnload = (toLowerANSI _reason) == "dialog closed";

if !((missionNamespace getVariable ["ACME_EFAST_live", false]) || {missionNamespace getVariable ["ACME_EFAST_on", false]}) exitWith {
    // Nothing is set up. A start may still be waiting for the casualty to lie still (ACME_fnc_efastStart): called
    // off too, but not by the late onUnload of the window an earlier stop closed.
    if (!_fromUnload && {missionNamespace getVariable ["ACME_EFAST_pending", false]}) then {
        [ACME_EFAST_pendCas, ACME_EFAST_pendMed, "", format ["stop asked: %1", _reason]] call ACME_EFAST_startAbort;
        ACME_EFAST_pendMed = objNull; ACME_EFAST_pendCas = objNull;
        ACME_EFAST_stopReason = _reason;
    };
    false
};

ACME_EFAST_stopping = true;
private _med = ACME_EFAST_med; private _cas = ACME_EFAST_cas;
private _wasOn = ACME_EFAST_on;

// ---- the handlers ----------------------------------------------------------------------------------------------------
if (ACME_EFAST_efh >= 0) then {removeMissionEventHandler ["EachFrame", ACME_EFAST_efh];};
ACME_EFAST_efh = -1;
if (ACME_EFAST_killEH >= 0 && {!isNull _med}) then {_med removeEventHandler ["Killed", ACME_EFAST_killEH];};
ACME_EFAST_killEH = -1;

// ---- the other players: told while the session variables still name the two -----------------------------------------
if (_wasOn && {!isNil "ACME_fnc_efastSyncSend"}) then {["end"] call ACME_fnc_efastSyncSend;};
ACME_EFAST_on = false;
ACME_EFAST_pending = false;

// ---- the window (the surface control and the display take their handlers with them) ---------------------------------
private _disp = uiNamespace getVariable ["ACME_EFAST_display", displayNull];
uiNamespace setVariable ["ACME_EFAST_display", displayNull];
// (from its own onUnload it is closing already)
if (!isNull _disp && {!_fromUnload}) then {_disp closeDisplay 2;};

// ---- the camera: back to the medic's own view ----------------------------------------------------------------------
if (!isNull ACME_EFAST_cam) then {
    ACME_EFAST_cam cameraEffect ["terminate", "back"];
    camDestroy ACME_EFAST_cam;
    // (a dead medic: the game's own view of that is left alone. Through a weapon's sights he was only before
    // the weapon went away.)
    if (!isNull _med && {alive _med} && {local _med}) then {
        _med switchCamera (if (ACME_EFAST_view0 in ["INTERNAL", "EXTERNAL"]) then {ACME_EFAST_view0} else {"INTERNAL"});
    };
};
ACME_EFAST_cam = objNull;

// ---- the probe and the phone -------------------------------------------------------------------------------------------
{if (!isNull _x) then {deleteVehicle _x;};} forEach [ACME_EFAST_probe, ACME_EFAST_phone];
ACME_EFAST_probe = objNull; ACME_EFAST_phone = objNull;

// ---- the medic -----------------------------------------------------------------------------------------------------------
if (!isNull _med && {local _med}) then {
    // the arm gesture ended the way the mod ends its held gestures: the empty gesture. Through an action where
    // the main addon has one for it, so that the other players see the arm go down too (playActionNow), and set
    // at once here.
    if ((toLowerANSI (gestureState _med)) find "acme_efast" == 0) then {
        if (isArray (configFile >> "CfgMovesBasic" >> "ManActions" >> "ACME_HangBagArmNone")) then {_med playActionNow "ACME_HangBagArmNone";};
        _med switchGesture ["GestureEmpty", 0, 0.1, false];
    };
    if (ACME_EFAST_posed) then {
        private _awake = alive _med && {!(_med getVariable ["ACE_isUnconscious", false])};
        // The mod's free-look watch may hold him in place unattached (ACME_EFAST_heldBy): attached again first, the
        // way the mod's own CPR and BVM code does before it moves or releases a provider, so the detach below finds
        // him as it expects and the watch's hold ends (it restores collision once he has left the place).
        if (!isNil "ACME_fnc_poseReattach") then {[_med] call ACME_fnc_poseReattach;};
        // detached where he is (a detached unit stays at its place; CPR lets its provider go the same way),
        // facing as he was (his forward read from two of his own points while he is still fixed: his direction
        // was given relative to the casualty)
        if (!isNull attachedTo _med && {isNull _cas || {(attachedTo _med) isEqualTo _cas}}) then {
            private _f = (_med modelToWorldWorld [0, 1, 0]) vectorDiff (_med modelToWorldWorld [0, 0, 0]);
            private _dir = (_f select 0) atan2 (_f select 1);
            detach _med;
            if (alive _med) then {
                _med setDir _dir;
                // (a direction set in the frame of an attach or detach does not always hold: once more a frame later)
                [{
                    params ["_m", "_d"];
                    if (!isNull _m && {alive _m} && {isNull attachedTo _m} && {isNull objectParent _m} && {!(missionNamespace getVariable ["ACME_EFAST_live", false])}) then {_m setDir _d;};
                }, [_med, _dir]] call CBA_fnc_execNextFrame;
            };
        };
        // Alive and awake: up into the unarmed kneel, where CPR leaves its provider (fnc_beginCPR.sqf; global, as
        // the mod switches moves). Only out of the scan's own kneel: whatever else holds him by now keeps him. The
        // weapon stays away, as after CPR: the mod does not draw it again by itself.
        // An unconscious medic gets no animation here, as CPR gives its provider none (fnc_beginCPR.sqf): the
        // game's own fall is left to lay him down. NOT MEASURED: he is fixed to the casualty when ACE knocks him
        // out, and a fixed unit does not fall; whether the fall starts once he is let go here is unknown. If a run
        // shows him still kneeling while he is down, lay him down from here half a second later (ACE's table
        // ace_medical_engine_animations, key "ace_medical_engine_uncon_anim_faceup", through
        // ace_medical_engine_fnc_applyAnimAfterRagdoll). On waking the mod puts him prone either way.
        if (_awake && {isNull objectParent _med} && {(toLowerANSI (animationState _med)) == (toLowerANSI ACME_EFAST_kneel)}) then {
            ["ace_common_switchMove", [_med, "AmovPknlMstpSnonWnonDnon"]] call CBA_fnc_globalEvent;
        };
    };
};
ACME_EFAST_posed = false;

// ---- the casualty: free for the next scan ----------------------------------------------------------------------------
[_cas, _med] call ACME_EFAST_release;

// ---- every session variable idle ----------------------------------------------------------------------------------------
ACME_EFAST_med = objNull; ACME_EFAST_cas = objNull;
ACME_EFAST_pendMed = objNull; ACME_EFAST_pendCas = objNull;
ACME_EFAST_th = 0; ACME_EFAST_v = 0; ACME_EFAST_psi = 0;
ACME_EFAST_fr = []; ACME_EFAST_cur = []; ACME_EFAST_reachCur = -1;
ACME_EFAST_cursor = []; ACME_EFAST_cursorTest = []; ACME_EFAST_camPause = false;
ACME_EFAST_chaseCur = []; ACME_EFAST_chaseDone = false; ACME_EFAST_chaseErr = -1;
ACME_EFAST_camSet = [];
ACME_EFAST_panelKey = "";
ACME_EFAST_weapon0 = ""; ACME_EFAST_view0 = ""; ACME_EFAST_anim0 = "";
ACME_EFAST_stopReason = _reason;
ACME_EFAST_live = false;
ACME_EFAST_stopping = false;

(format ["stop|%1|was running %2|medic %3|casualty %4", _reason, _wasOn, _med, _cas]) call ACME_EFAST_log;
true
