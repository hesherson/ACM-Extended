// opens ACM's own syringe-draw dialog, idd 84000, at the requested size, then injects our left-side syringe-size
// list and flushes list onto it once it exists. the size is baked into ACM's dialog at open, because its switch
// on _size sets the textures and the plunger limits, so switching size means re-opening at the new size, and this
// wrapper is what the size list calls back into.
// Args: size, patient, body part, optional flush item. A null patient opens a self draw.
params [["_size", 10], ["_patient", objNull], ["_bodyPart", ""], ["_flushClass", "", [""]], ["_navigation", [], [[]]]];
private _medic = call ACME_fnc_controlledProvider;
private _flow = +(missionNamespace getVariable ["ACME_infusion_pendingPausedFlow", []]);
private _context = +(missionNamespace getVariable ["ACME_infusion_pendingContext", []]);
private _serial = 1 + (uiNamespace getVariable ["ACME_SK_DrawLaunchSerial", 0]);
uiNamespace setVariable ["ACME_SK_DrawLaunchSerial", _serial];
private _restore = uiNamespace getVariable ["ACME_SK_RestoreMouse", []];
uiNamespace setVariable ["ACME_SK_RestoreMouse", []];
if (_navigation isEqualTo [] && {count _restore == 2}) then {
    private _epoch = 1 + (uiNamespace getVariable ["ACME_pageTransitionEpoch",0]);
    uiNamespace setVariable ["ACME_pageTransitionEpoch",_epoch];
    _navigation = [_epoch,_restore];
};
private _launch = [_serial, _medic, _flow, _context, _navigation];
uiNamespace setVariable ["ACME_SK_DrawLaunch", _launch];
private _abort = {
    params ["_launch"];
    if (_launch isNotEqualTo (uiNamespace getVariable ["ACME_SK_DrawLaunch", []])) exitWith {};
    uiNamespace setVariable ["ACME_SK_DrawLaunch", []];
    // (B452: a window that did not open does not leave "open the body map on this syringe" for the next one)
    uiNamespace setVariable ["ACME_SK_OpenCarouselId", ""];
    _launch params ["", "", "_flow", "_context"];
    if (_flow isNotEqualTo [] && {_flow isEqualTo (missionNamespace getVariable ["ACME_infusion_pendingPausedFlow", []])}) then {
        call ACME_fnc_restorePausedFlow;
    };
    if (_context isNotEqualTo [] && {_context isEqualTo (missionNamespace getVariable ["ACME_infusion_pendingContext", []])}) then {
        ACME_infusion_pendingContext = nil;
    };
};
if (isNull _medic || {!local _medic} || {!alive _medic}
    || {_medic getVariable ["ACE_isUnconscious", false]}
    || {_medic getVariable ["ACME_persistenceFrozen", false]}
    || {count _flow == 11 && {(_flow select 2) isNotEqualTo _medic}}) exitWith {[_launch] call _abort;};
ACE_player = _medic;
// A prefilled flush carries its own syringe and never requires an empty 10 mL item.
if (_flushClass != "") then {_size = 10;};
if (isNil "ACM_circulation_fnc_Syringe_Draw") exitWith {
    [_launch] call _abort;
    ["ACM syringe-draw isn't available.", 2, ACE_player] call ace_common_fnc_displayTextStructured;
};

// the narc box open sfx, only on a genuine open. a size switch, through skPickSize, stashes the mouse position
// into ACME_SK_RestoreMouse right before it closes and reopens at the new size, so a pending restore means a size
// switch and therefore a mute.
private _rmPending = _restore;
if !((_rmPending isEqualType []) && {count _rmPending == 2}) then {
    // B60: every genuine new preparation starts with no tag; size-switch reopens preserve the current tag draft.
    uiNamespace setVariable ["ACME_SK_PendingTagColor", "none"];
    uiNamespace setVariable ["ACME_SK_PendingTagText", ["","",""]];
    playSound "ACME_NarcBoxOpen";
    // defensive: a genuine open clears any stale return-suppress flag so it can never carry over from a prior close
    // and wrongly suppress this session's return routing.
    uiNamespace setVariable ["ACME_SK_suppressReturn", false];
};

uiNamespace setVariable ["ACME_SK_CurSize", _size];
uiNamespace setVariable ["ACME_SK_Patient", _patient];
uiNamespace setVariable ["ACME_SK_BodyPart", _bodyPart];

// Keep the real return patient while native infusion drawing remains non-injectable.
private _infusion = !((missionNamespace getVariable ["ACME_infusion_pendingContext", []]) isEqualTo []);
ace_medical_gui_pendingReopen = false;
private _beforeDisplay = findDisplay 84000;
// Inject the requested page after native geometry is ready, before its first paint.
// The deferred watchdog below remains responsible for setup/cleanup and failed opens.
private _ready = [_serial,{
    params ["_serial","_display"];
    private _launch = uiNamespace getVariable ["ACME_SK_DrawLaunch",[]];
    if (count _launch < 5 || {(_launch select 0) != _serial} || {_display isNotEqualTo (findDisplay 84000)}) exitWith {};
    private _navigation = _launch select 4;
    if (count _navigation != 2) exitWith {};
    private _medic = _launch select 1;
    if (isNull _medic || {!local _medic} || {!alive _medic}
        || {_medic isNotEqualTo (call ACME_fnc_controlledProvider)}
        || {_medic getVariable ["ACE_isUnconscious",false]}
        || {_medic getVariable ["ACME_persistenceFrozen",false]}
        || {(_launch select 3) isNotEqualTo (missionNamespace getVariable ["ACME_infusion_pendingContext",[]])}) exitWith {};
    if (!((_navigation select 0) isEqualTo (uiNamespace getVariable ["ACME_pageTransitionEpoch",-1]))) exitWith {};
    call ACME_fnc_skInject;
    if ((_display getVariable ["ACME_SK_Provider",objNull]) isNotEqualTo _medic
        || {(_display getVariable ["ACME_SK_CloseEpoch",-1]) < 0}) exitWith {};
    [_display,_navigation] call ACME_fnc_restorePageCursor;
}];
[ACE_player, if (_infusion) then {objNull} else {_patient}, _bodyPart, _size, _ready] call ACM_circulation_fnc_Syringe_Draw;

// Bind the injector to this launch. A failed or superseded constructor cannot
// inject a later dialog or keep its patient flow paused indefinitely.
// Complete setup once the dialog exists; the native ready hook has already selected its first visible page.
[{
    params ["_args", "_h"];
    _args params ["_tries", "_flushClass", "_launch", "_abort", "_beforeDisplay", "_deadline"];
    private _medic = _launch select 1;
    if (_launch isNotEqualTo (uiNamespace getVariable ["ACME_SK_DrawLaunch", []])) exitWith {[_h] call CBA_fnc_removePerFrameHandler;};
    if (isNull _medic || {!local _medic} || {!alive _medic}
        || {_medic isNotEqualTo (call ACME_fnc_controlledProvider)}
        || {_medic getVariable ["ACE_isUnconscious", false]}
        || {_medic getVariable ["ACME_persistenceFrozen", false]}
        || {(_launch select 3) isNotEqualTo (missionNamespace getVariable ["ACME_infusion_pendingContext", []])}) exitWith {
        [_h] call CBA_fnc_removePerFrameHandler;
        [_launch] call _abort;
    };
    if (!isNull (findDisplay 84000) && {(findDisplay 84000) isNotEqualTo _beforeDisplay}) exitWith {
        [_h] call CBA_fnc_removePerFrameHandler;
        private _drawDisplayB51 = findDisplay 84000;
        private _barrel10B51 = _drawDisplayB51 displayCtrl 84012;
        if (!isNull _barrel10B51) then {
            // B51: the replacement artwork is the SALINE FLUSH barrel, not the generic 10 mL medication syringe.
            // Only a selected prefilled flush and the separate intubation cuff syringe use it.
            private _barrelTexture = if (_flushClass != "") then {
                "\acm_extended\ui\syringe\syringe_flush_10_barrel_ca.paa"
            } else {
                "\x\ACM\addons\circulation\ui\syringe\syringe_10_barrel_ca.paa"
            };
            _barrel10B51 ctrlSetText _barrelTexture;
        };
        if ((_drawDisplayB51 getVariable ["ACME_SK_Provider",objNull]) isNotEqualTo _medic
            || {(_drawDisplayB51 getVariable ["ACME_SK_CloseEpoch",-1]) < 0}) then {call ACME_fnc_skInject;};
        if ((_drawDisplayB51 getVariable ["ACME_SK_Provider",objNull]) isNotEqualTo _medic
            || {(_drawDisplayB51 getVariable ["ACME_SK_CloseEpoch",-1]) < 0}) exitWith {
            [_launch] call _abort;
            if (_drawDisplayB51 isEqualTo (findDisplay 84000)) then {_drawDisplayB51 closeDisplay 2;};
        };
        uiNamespace setVariable ["ACME_SK_DrawLaunch", []];
        // B70 hard guarantee: create Select Syringe Tag immediately after the complete ACME control injection,
        // before compound/infusion mode setup can execute. The button is the FIRST control created by Ensure, so a
        // later setup script error can no longer leave the main syringe page without its selector. A second render
        // below repositions/repaints it after successful mode setup.
        private _tagDisplayEarly = findDisplay 84000;
        if (!isNull _tagDisplayEarly) then {
            _tagDisplayEarly setVariable ["ACME_SK_PendingTagReady", true];
            call ACME_fnc_skPendingTagEnsure;
            call ACME_fnc_skPendingTagRender;
        };
        // B121: reopening a running one-handed push must not initialize a fresh preparation session. The active
        // stable syringe already owns this dialog and its flow state lives outside every menu.
        private _hcPushOpen = missionNamespace getVariable ["ACME_HCMedPushJob",createHashMap];
        if (_hcPushOpen isEqualType createHashMap && {count _hcPushOpen > 0}) then {
            call ACME_fnc_hardcorePushRestoreUi;
        } else {
            // if an infusion bag context is pending, this draw is an INFUSION prep: repurpose the dialog's buttons
            // for "Inject Into Bag" (and set the infusion vial list + top text). re-applied here on every open AND
            // every size-switch reopen, so size switching stays in infusion mode. a plain narc-box draw has no
            // pending context and keeps the normal draw/push buttons.
            if !((missionNamespace getVariable ["ACME_infusion_pendingContext", []]) isEqualTo []) then {
                call ACME_fnc_patchDrawDialog;
            } else {
                // PLAIN narc-box draw: compounding is the DEFAULT.
                if ((uiNamespace getVariable ["ACME_SK_View","syringe"]) != "body" && {_flushClass != ""} && {([ACE_player, uiNamespace getVariable ["ACME_SK_Patient",objNull], _flushClass] call ACME_fnc_treatmentSupplyCount) > 0}) then {
                    [_flushClass] call ACME_fnc_skWasteBegin;
                } else {
                    if ((uiNamespace getVariable ["ACME_SK_WasteStage", ""]) == "" && {(uiNamespace getVariable ["ACME_SK_View","syringe"]) != "body"}) then {
                        [] call ACME_fnc_skCompoundBegin;
                    };
                };
            };
        };
        // Repaint after successful compound/flush/infusion setup. On the normal Narc Box path those routines do not
        // create controls, so the selector remains the topmost ACME control created after skInject.
        private _tagDisplay = findDisplay 84000;
        if (!isNull _tagDisplay) then {
            call ACME_fnc_skPendingTagEnsure;
            call ACME_fnc_skPendingTagRender;
        };
    };
    _args set [0, _tries + 1];
    if (diag_tickTime >= _deadline) then {
        [_h] call CBA_fnc_removePerFrameHandler;
        [_launch] call _abort;
    };
}, 0, [0, _flushClass, _launch, _abort, _beforeDisplay, diag_tickTime + 5]] call CBA_fnc_addPerFrameHandler;
