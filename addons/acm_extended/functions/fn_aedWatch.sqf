/* Once a second on the machine that owns the casualty, while a sensor of the LifePak is on: marks whose own timer is gone
   are taken off. They are set for everybody, but each is cleared only on the machine that set it, so a medic who lost the
   connection while the LifePak analyzed or charged locked it for the whole mission.
   _this is [_patient]. */
params ["_patient"];
private _now = CBA_missionTime;
if (_now < (_patient getVariable ["ACME_aed_watchAt", -1])) exitWith {};
_patient setVariable ["ACME_aed_watchAt", _now + 1, false];

// a mark that has been there for longer than _longest seconds, as seen from here
private _stale = {
    params ["_set", "_since", "_longest"];
    if (!_set) exitWith {_patient setVariable [_since, nil, false]; false};
    private _from = _patient getVariable [_since, -1];
    if (_from < 0) exitWith {_patient setVariable [_since, _now, false]; false};
    _now - _from > _longest
};

// a cuff reading takes 10 s
if ([_patient getVariable ["ACM_circulation_AED_PressureCuffBusy", false], "ACME_aed_cuffSince", 15] call _stale) then {
    [_patient, [["aedPressureCuffBusy", false]]] call ACM_circulation_fnc_setRuntimeState;
};
// the two minutes of CPR after an analysis or a shock
if ((_patient getVariable ["ACM_circulation_AED_TrackingCPR", false])
    && {(_patient getVariable ["ACM_circulation_AED_TrackedCPR_Time", -1]) + 125 < _now}) then {
    [_patient, [["aedTrackingCPR", false], ["aedTrackedCPRTime", -1]]] call ACM_circulation_fnc_setRuntimeState;
};
// an analysis or a charge whose medic is no longer in the game
private _operator = _patient getVariable ["ACME_aed_operator", ""];
private _left = (_patient getVariable ["ACM_circulation_AED_InUse", false]) && {_operator != ""}
    && {(allPlayers findIf {(getPlayerUID _x) == _operator}) < 0};
if ([_left, "ACME_aed_leftSince", 4] call _stale) then {
    [_patient, ["aedCharged", "aedInUse", "aedAnalyzeBusy", "aedMotionDetected", "aedAnalyzeRhythmState"] apply {[_x, false]}] call ACM_circulation_fnc_setRuntimeState;
    _patient setVariable ["ACME_aed_operator", nil, true];
    playSound3D ["\x\acm\addons\circulation\sound\aed_3beep.wav", _patient, false, getPosASL _patient, 15, 1, 15];
};
