// ACME eFAST (dev only): multiplayer sync, the scanning machine's side.
// NOT TESTED in this round (multiplayer; see fn_efastSyncInit.sqf). Returns quietly on anything unexpected.
//
// ["begin"] call ACME_fnc_efastSyncSend    from ACME_fnc_efastBegin, sent at once (no probe place yet)
// ["tick"] call ACME_fnc_efastSyncSend     from ACME_fnc_efastTick every frame; sends about 10 times a second
// ["end"] call ACME_fnc_efastSyncSend      from ACME_fnc_efastStop, sent at once
// Returns true when a packet went out.
//
// Reads the scan core's session variables: ACME_EFAST_on, _med, _cas, _cur, _psi, _reachCur.
// The probe as the scan core places it (proof 2, EFP_tick -> EFP_put): its contact face at the skin point
// (ACME_EFAST_cur select 0), its z axis along the probe axis (select 2), its y axis along axis x marker direction
// (select 3), which leaves the marker ridge (the model's +x side) on the marker direction. The packet carries that
// point and those two axes in the casualty's model space.

if (isNil "_this") exitWith {false};
// single player: nobody to tell. This is the whole cost there.
if (!isMultiplayer && {!(missionNamespace getVariable ["ACME_EFAST_syncLoop", false])}) exitWith {false};
private _mode = _this param [0, "tick"];
if !(_mode isEqualType "") exitWith {false};
private _now = diag_tickTime;
// not time yet: the every-frame call ends here
if (_mode == "tick" && {_now < (missionNamespace getVariable ["ACME_EFAST_syncNext", 0])}) exitWith {false};
if (!hasInterface || {isNil "CBA_fnc_globalEvent"}) exitWith {false};

private _med = missionNamespace getVariable ["ACME_EFAST_med", objNull];
private _cas = missionNamespace getVariable ["ACME_EFAST_cas", objNull];
if !(_med isEqualType objNull) then {_med = objNull;};
if !(_cas isEqualType objNull) then {_cas = objNull;};
private _count = missionNamespace getVariable ["ACME_EFAST_syncCount", 0];
if !(_count isEqualType 0) then {_count = 0;};

if (_mode == "end") exitWith {
    // ACME_fnc_efastStop may run any number of times and may already have set the session variables idle: the units
    // are remembered from the last "begin" / "tick", and without one of those there is nothing to end
    private _self = missionNamespace getVariable ["ACME_EFAST_syncSelf", []];
    ACME_EFAST_syncSelf = [];
    if !(_self isEqualType [] && {(count _self) >= 2}) exitWith {false};
    if (isNull _med) then {_med = _self select 0;};
    if (isNull _cas) then {_cas = _self select 1;};
    if (isNull _med) exitWith {false};     // a deleted medic: the receivers drop their probe by themselves
    ACME_EFAST_syncCount = _count + 1;
    ACME_EFAST_syncOut = true;
    ["ACME_efast_sync", [_med, _cas, "end", _count + 1, [], [], [], 0, -1]] call CBA_fnc_globalEvent;
    ACME_EFAST_syncOut = false;
    true
};

if !(_mode in ["begin", "tick"]) exitWith {false};
if (isNull _med || {isNull _cas}) exitWith {false};
private _iv = missionNamespace getVariable ["ACME_EFAST_syncInterval", 0.1];
if !(_iv isEqualType 0) then {_iv = 0.1;};

private _posM = []; private _dirM = []; private _upM = [];
if (_mode == "tick") then {
    if !(missionNamespace getVariable ["ACME_EFAST_on", false]) exitWith {};
    private _cur = missionNamespace getVariable ["ACME_EFAST_cur", []];
    if !(_cur isEqualType [] && {(count _cur) >= 4}) exitWith {};
    private _ps = _cur select 0; private _ax = _cur select 2; private _m = _cur select 3;
    if !(_ps isEqualTypeArray [0, 0, 0] && {_ax isEqualTypeArray [0, 0, 0]} && {_m isEqualTypeArray [0, 0, 0]}) exitWith {};
    // the scan core builds its world points from the casualty's bones with modelToWorldVisualWorld, so the Visual
    // commands are the exact way back into his model space
    _posM = _cas worldToModelVisual (ASLToAGL _ps);
    _dirM = _cas vectorWorldToModelVisual (_ax vectorCrossProduct _m);
    _upM = _cas vectorWorldToModelVisual _ax;
};
// a "tick" with no probe place yet (the first frames) says nothing; try again next frame
if (_mode == "tick" && {_posM isEqualTo []}) exitWith {false};

if (_mode == "begin") then {
    // a new scan: the counter starts over, and no place is sent (ACME_EFAST_cur may still hold the last scan's)
    _count = 0;
    ACME_EFAST_syncNext = _now + _iv;
} else {
    _count = _count + 1;
    // hold the average rate although a send can only happen on a frame
    ACME_EFAST_syncNext = ((missionNamespace getVariable ["ACME_EFAST_syncNext", 0]) + _iv) max (_now + _iv * 0.5);
};
ACME_EFAST_syncCount = _count;
ACME_EFAST_syncSelf = [_med, _cas];

private _psi = missionNamespace getVariable ["ACME_EFAST_psi", 0];
if !(_psi isEqualType 0) then {_psi = 0;};
private _reach = missionNamespace getVariable ["ACME_EFAST_reachCur", -1];
if !(_reach isEqualType 0) then {_reach = -1;};

// CBA runs the event on this machine first, inside this call: the flag lets ACME_fnc_efastSyncRecv drop it
ACME_EFAST_syncOut = true;
["ACME_efast_sync", [_med, _cas, _mode, _count, _posM, _dirM, _upM, _psi, _reach]] call CBA_fnc_globalEvent;
ACME_EFAST_syncOut = false;
true
