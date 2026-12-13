// ACME eFAST (dev only): one frame of a running scan. Runs from the mission's EachFrame handler that
// ACME_fnc_efastBegin adds (every rendered frame: the camera keeps its place only when it is given every frame).
// The order is the contract's: chest frame, camera, cursor input, clamp, probe, reach pose, panel (15 a second, the
// picture's loop phases kept here), sync, watchdog.
// Proof 2 measured the probe part at 0.3 ms a frame (EFP_tick, with the hand following by the nearest pose).
disableSerialization;
if (!ACME_EFAST_on) exitWith {};
private _tick0 = diag_tickTime;
private _med = ACME_EFAST_med; private _cas = ACME_EFAST_cas;
// a unit that is gone: nothing below can be worked out without both
if (isNull _cas) exitWith {["casualty gone"] call ACME_fnc_efastStop;};
if (isNull _med) exitWith {["medic gone"] call ACME_fnc_efastStop;};

// 1. the chest frame of this frame, from the casualty's bones
private _fr = call ACME_EFAST_frame;

// 2. the medic's view, held (the test's own camera has the view while ACME_EFAST_camPause is set)
private _view = [_fr] call ACME_EFAST_viewNow;
if !(missionNamespace getVariable ["ACME_EFAST_camPause", false]) then {_view call ACME_EFAST_camPut;};

// 3. cursor mode: the probe goes to the cursor. (Relative mode moves it in the mouse handler, as wheel notches
//    turn it in theirs.) Not while another camera has the view (ACME_EFAST_camPause): the cursor step reads the
//    screen through worldToScreen, which is then that other camera's, and would walk the probe somewhere else.
if ((missionNamespace getVariable ["ACME_EFAST_mouseMode", 0]) == 0 && {!(missionNamespace getVariable ["ACME_EFAST_camPause", false])}) then {[_fr] call ACME_EFAST_chase;};

// 4. inside the box, clear of the lying arms
call ACME_EFAST_clampState;

// 5. the probe on the skin (sets ACME_EFAST_cur and ACME_EFAST_fr)
[_fr] call ACME_EFAST_place;

// 6. the hand follows by the nearest built pose; a pose 6 mm nearer than the one shown takes over (proof 2: no
//    flicker between two poses at that margin). playActionNow: the other players see the arm too.
private _i = [ACME_EFAST_th, ACME_EFAST_v] call ACME_EFAST_nodeAt;
if (_i != ACME_EFAST_reachCur) then {
    private _sw = ACME_EFAST_reachCur < 0;
    if (!_sw) then {_sw = ([ACME_EFAST_th, ACME_EFAST_v, _i] call ACME_EFAST_nodeDist) < (([ACME_EFAST_th, ACME_EFAST_v, ACME_EFAST_reachCur] call ACME_EFAST_nodeDist) - 0.006);};
    if (_sw) then {
        ACME_EFAST_reachCur = _i;
        ACME_EFAST_reachAt = _tick0;
        _med playActionNow (format ["ACME_EFAST_R%1", _i]);
    };
};

// 7. the picture, about 15 times a second. It is a loop (ACME_fnc_efastImage): one breath, one heartbeat, or grain.
//    The phases are kept here, on the scanning machine, and advanced by the rates of the last state: breathPhase by
//    rr / 60 per second, pulsePhase by hr / 60 (a rate of 0 holds the frame). They carry on wherever the probe goes,
//    so the chest keeps one rhythm. flickerT is the plain time for the loops of grain only.
if (_tick0 >= ACME_EFAST_panelNext) then {
    ACME_EFAST_panelNext = _tick0 + (1 / 15);
    if (!isNil "ACME_fnc_efastState" && {!isNil "ACME_fnc_efastPanel"}) then {
        private _dtp = ((_tick0 - ACME_EFAST_phAt) max 0) min 0.5;
        ACME_EFAST_phAt = _tick0;
        ACME_EFAST_breathPh = (ACME_EFAST_breathPh + (ACME_EFAST_rrNow / 60) * _dtp) % 1;
        ACME_EFAST_pulsePh = (ACME_EFAST_pulsePh + (ACME_EFAST_hrNow / 60) * _dtp) % 1;
        private _st = [_cas, ACME_EFAST_th, ACME_EFAST_v] call ACME_fnc_efastState;
        if (_st isEqualType createHashMap) then {
            private _rr = _st getOrDefault ["rr", 0];
            private _hr = _st getOrDefault ["hr", 0];
            ACME_EFAST_rrNow = if (_rr isEqualType 0) then {(_rr max 0) min 80} else {0};
            ACME_EFAST_hrNow = if (_hr isEqualType 0) then {(_hr max 0) min 260} else {0};
            _st set ["breathPhase", ACME_EFAST_breathPh];
            _st set ["pulsePhase", ACME_EFAST_pulsePh];
            _st set ["flickerT", _tick0];
        };
        ["update", _st] call ACME_fnc_efastPanel;
    };
};

// 8. the other players (the sender keeps its own rate)
if (!isNil "ACME_fnc_efastSyncSend") then {["tick"] call ACME_fnc_efastSyncSend;};

// 9. watchdog: each way out with its own reason
private _why = call {
    if (!alive _med) exitWith {"medic dead"};
    if (_med getVariable ["ACE_isUnconscious", false]) exitWith {"medic unconscious"};
    if (!isNull objectParent _cas) exitWith {"casualty in a vehicle"};
    // (attached, or held in place by the mod's free-look watch: ACME_EFAST_heldBy)
    if !([_med, _cas] call ACME_EFAST_heldBy) exitWith {"medic no longer attached to the casualty"};
    if (!isNull attachedTo _cas || {!isNull (_cas getVariable ["acme_sked_litter", objNull])}) exitWith {"casualty attached to something"};
    if (((getPosWorld _cas) distance ACME_EFAST_casAt) > 0.25) exitWith {"casualty moved"};
    if !([_cas] call ACME_EFAST_lying) exitWith {"casualty no longer lying"};
    if (isNull (uiNamespace getVariable ["ACME_EFAST_display", displayNull])) exitWith {"dialog gone"};
    ""
};
if (_why != "") exitWith {[_why] call ACME_fnc_efastStop;};

// once a second: the medic's own pose kept (something else played over the kneel or the arm), the debug line
if (_tick0 >= ACME_EFAST_animNext) then {
    ACME_EFAST_animNext = _tick0 + 1;
    // (not while a new pose is still blending in; and not for ever when the gestures are not there at all)
    if ((_tick0 - ACME_EFAST_reachAt) > 0.5) then {
        if ((toLowerANSI (gestureState _med)) == (format ["acme_efast_r%1", ACME_EFAST_reachCur])) then {
            ACME_EFAST_gestFix = 0;
        } else {
            if (ACME_EFAST_gestFix < 5) then {
                // (a gesture of the mod's own, the exam gloves coming off after the treatment, ends on the empty gesture)
                ACME_EFAST_gestFix = ACME_EFAST_gestFix + 1;
                if (ACME_EFAST_debug) then {(format ["tick|the arm left its pose for %1: put back (%2 of 5)", gestureState _med, ACME_EFAST_gestFix]) call ACME_EFAST_log;};
                _med playActionNow (format ["ACME_EFAST_R%1", ACME_EFAST_reachCur]);
                _med switchGesture (format ["ACME_EFAST_R%1", ACME_EFAST_reachCur]);
            };
        };
    };
    if ((toLowerANSI (animationState _med)) != (toLowerANSI ACME_EFAST_kneel) && {ACME_EFAST_animFix < 3}) then {
        ACME_EFAST_animFix = ACME_EFAST_animFix + 1;
        if (ACME_EFAST_debug) then {(format ["tick|the medic left the kneel for %1: put back (%2 of 3)", animationState _med, ACME_EFAST_animFix]) call ACME_EFAST_log;};
        ["ace_common_switchMove", [_med, ACME_EFAST_kneel]] call CBA_fnc_globalEvent;
    };
};
private _dt = diag_tickTime - _tick0;
ACME_EFAST_costSum = ACME_EFAST_costSum + _dt; ACME_EFAST_costMax = ACME_EFAST_costMax max _dt; ACME_EFAST_costN = ACME_EFAST_costN + 1;
if (ACME_EFAST_debug && {_tick0 >= ACME_EFAST_logNext}) then {
    ACME_EFAST_logNext = _tick0 + 1;
    private _gap = call ACME_EFAST_gapNow;
    (format ["tick|th %1 v %2 psi %3|pose %4, gesture %5, hand to its hold %6 cm|cursor %7, px off %8, at rest %9|probe axis off the skin normal %10 deg|frame ms mean %11 max %12 over %13|panel %14",
        ACME_EFAST_th call ACME_EFAST_r1, ACME_EFAST_v call ACME_EFAST_r3, ACME_EFAST_psi, ACME_EFAST_reachCur, gestureState _med, ((_gap select 0) * 100) call ACME_EFAST_r1,
        (call ACME_EFAST_cursorNow) call ACME_EFAST_r3, ACME_EFAST_chaseErr call ACME_EFAST_r1, ACME_EFAST_chaseDone,
        ([ACME_EFAST_cur select 1, ACME_EFAST_cur select 2] call ACME_EFAST_ang) call ACME_EFAST_r1,
        (ACME_EFAST_costSum / (ACME_EFAST_costN max 1) * 1000) call ACME_EFAST_r2, (ACME_EFAST_costMax * 1000) call ACME_EFAST_r2, ACME_EFAST_costN,
        missionNamespace getVariable ["ACME_EFAST_panelKey", ""]]) call ACME_EFAST_log;
    ACME_EFAST_costSum = 0; ACME_EFAST_costMax = 0; ACME_EFAST_costN = 0;
};
