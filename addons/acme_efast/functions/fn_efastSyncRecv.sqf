// ACME eFAST (dev only): multiplayer sync, the body of the CBA event "ACME_efast_sync" on every machine.
// NOT TESTED in this round (multiplayer; see fn_efastSyncInit.sqf). Returns quietly on anything unexpected.
//
// _this = [medic, casualty, mode ("begin" | "tick" | "end"), counter, posModel, dirModel, upModel, psi, reachIndex]
// On the first packet of a medic this machine makes its own local probe and phone for him; every packet with a
// place is kept (the last two), and ACME_fnc_efastSyncFrame places the probe between them every frame.
// "end" only marks the entry: all deleting is done in ACME_fnc_efastSyncFrame.
//
// The entry of a medic in ACME_EFAST_syncMap (key: hashValue of the medic). THE SAME LIST IS IN fn_efastSyncFrame.sqf:
// keep the two alike (a shared .hpp is not packed into the PBO).
#define EFS_PROBE 0
#define EFS_PHONE 1
#define EFS_MED 2
#define EFS_CAS 3
#define EFS_TIP 4
#define EFS_P0 5
#define EFS_P1 6
#define EFS_LAST 7
#define EFS_REACH 8
#define EFS_REACHT 9
#define EFS_GNEXT 10
#define EFS_COUNT 11
#define EFS_END 12
#define EFS_PSI 13
#define EFS_HIDDEN 14
//  0 probe          local simple object (objNull when no model could be made)
//  1 phone          local simple object fixed to the medic
//  2 medic, 3 casualty
//  4 tip            the probe model's contact face in its own axes (from its bounding box, as proof 2's EFP_tip)
//  5 older packet, 6 newer packet: [diag_tickTime it came, posModel, dirModel, upModel], or [] for none
//  7 diag_tickTime of the last packet taken
//  8 reach pose index (-1 none), 9 diag_tickTime it last changed, 10 diag_tickTime of the next look at the gesture
// 11 counter of the last packet taken
// 12 true = "end" came: to be removed
// 13 psi (degrees; the two axes already carry the rotation, kept for the picture later)
// 14 true = the probe is still hidden (no place yet)

if (!hasInterface) exitWith {};
if (isNil "_this") exitWith {};
if !(_this isEqualType []) exitWith {};
private _loop = missionNamespace getVariable ["ACME_EFAST_syncLoop", false];
// this machine's own packet (CBA runs a global event on the sender too, inside the send call)
if (!_loop && {missionNamespace getVariable ["ACME_EFAST_syncOut", false]}) exitWith {};

private _med = _this param [0, objNull];
private _cas = _this param [1, objNull];
private _mode = _this param [2, ""];
private _count = _this param [3, 0];
private _posM = _this param [4, []];
private _dirM = _this param [5, []];
private _upM = _this param [6, []];
private _psi = _this param [7, 0];
private _reach = _this param [8, -1];
if !(_med isEqualType objNull && {_cas isEqualType objNull} && {_mode isEqualType ""} && {_count isEqualType 0}) exitWith {};
if (isNull _med) exitWith {};
// second guard for the same thing: the medic of the scan running here is never shown from packets
if (!_loop && {missionNamespace getVariable ["ACME_EFAST_on", false]}
    && {_med isEqualTo (missionNamespace getVariable ["ACME_EFAST_med", objNull])}) exitWith {};

private _map = missionNamespace getVariable ["ACME_EFAST_syncMap", 0];
if !(_map isEqualType createHashMap) then {
    _map = createHashMap;
    ACME_EFAST_syncMap = _map;
};
private _key = hashValue _med;
if (isNil "_key") then {_key = netId _med;};
private _e = _map getOrDefault [_key, []];

if (_mode == "end") exitWith {
    if (_e isNotEqualTo []) then {_e set [EFS_END, true];};
};
if !(_mode in ["begin", "tick"]) exitWith {};
if (isNull _cas) exitWith {};

private _now = diag_tickTime;
private _debug = missionNamespace getVariable ["ACME_EFAST_debug", false];

if (_e isEqualTo []) then {
    // the first packet of this medic: his probe and phone, on this machine only.
    // createSimpleObject wants the model path without the leading backslash a config value has (measured).
    private _probe = createSimpleObject ["acme_efast\data\probe.p3d", getPosASL _cas, true];
    if (isNull _probe) then {_probe = createSimpleObject ["\acme_efast\data\probe.p3d", getPosASL _cas, true];};
    private _own = !isNull _probe;
    // proof 2's stand-in when the model is missing
    if (!_own) then {_probe = createSimpleObject ["Land_MobilePhone_old_F", getPosASL _cas, true];};
    // the contact face exactly as proof 2 (EFP_p_props) takes it from the model: the middle of the underside, on
    // the own model 25 mm in from its -x side (the marker ridge widens the +x side)
    private _tip = [0, 0, 0];
    if (!isNull _probe) then {
        _probe hideObject true;        // not seen before it has a place
        private _bb = boundingBoxReal _probe;
        private _mn = _bb select 0; private _mx = _bb select 1;
        _tip = [(_mn select 0) + 0.025, ((_mn select 1) + (_mx select 1)) / 2, _mn select 2];
        if (!_own) then {_tip set [0, ((_mn select 0) + (_mx select 0)) / 2];};
    };
    // the phone in his left hand: fixed to the medic at the place the reach poses hold it (proof 2, EFP_p_props).
    // It is local here, so setVectorDirAndUp after attachTo takes.
    private _phone = objNull;
    private _pp = missionNamespace getVariable ["ACME_EFAST_phonePose", []];
    if (_pp isEqualType [] && {(count _pp) >= 3}) then {
        _phone = createSimpleObject ["Land_MobilePhone_smart_F", getPosASL _med, true];
        if (!isNull _phone) then {
            _phone attachTo [_med, _pp select 0];
            _phone setVectorDirAndUp [_pp select 1, _pp select 2];
        };
    };
    _e = [_probe, _phone, _med, _cas, _tip, [], [], _now, -1, _now, _now, -1, false, 0, true];
    _map set [_key, _e];
    if (_debug) then {
        diag_log text format ["ACME_EFAST| sync: showing the scan of %1 on %2 (own probe model %3, tip %4, phone %5)", _med, _cas, _own, _tip, !isNull _phone];
    };
};

if (_mode == "begin") then {
    // a new scan of a medic already shown: forget the old places
    _e set [EFS_P0, []]; _e set [EFS_P1, []];
    _e set [EFS_COUNT, -1];
    _e set [EFS_END, false];
    if (!(_e select EFS_HIDDEN) && {!isNull (_e select EFS_PROBE)}) then {
        (_e select EFS_PROBE) hideObject true;
        _e set [EFS_HIDDEN, true];
    };
};
// a "tick" that is older than what is shown, or that follows this scan's "end"
if (_mode == "tick" && {(_e select EFS_END) || {_count <= (_e select EFS_COUNT)}}) exitWith {};

if (_cas isNotEqualTo (_e select EFS_CAS)) then {
    // another casualty: the kept places are in the old one's axes
    _e set [EFS_CAS, _cas];
    _e set [EFS_P0, []]; _e set [EFS_P1, []];
};
_e set [EFS_LAST, _now];
_e set [EFS_COUNT, _count];
if (_psi isEqualType 0) then {_e set [EFS_PSI, _psi];};
if (_reach isEqualType 0) then {
    _reach = round _reach;
    if (_reach < 0 || {_reach >= (count (missionNamespace getVariable ["ACME_EFAST_nodes", []]))}) then {_reach = -1;};
    if (_reach != (_e select EFS_REACH)) then {
        _e set [EFS_REACH, _reach];
        _e set [EFS_REACHT, _now];
    };
};
if (_posM isEqualTypeArray [0, 0, 0] && {_dirM isEqualTypeArray [0, 0, 0]} && {_upM isEqualTypeArray [0, 0, 0]}) then {
    _e set [EFS_P0, _e select EFS_P1];
    _e set [EFS_P1, [_now, _posM, _dirM, _upM]];
};

// one EachFrame handler for all the scans shown here; ACME_fnc_efastSyncFrame removes it when the map is empty
if ((missionNamespace getVariable ["ACME_EFAST_syncFrameEH", -1]) < 0) then {
    ACME_EFAST_syncFrameEH = addMissionEventHandler ["EachFrame", {call ACME_fnc_efastSyncFrame}];
};
