// ======== v1.4.1.2 smoke, block D: equipment on a packaged casualty (mavis's report), NIBP, direct pressure + carry.
// MP: dedicated server + this actor + an observer (watch). SP (local host): the same script, the actor is the server. ========
call compile preprocessFileLineNumbers "log.sqf";
call compile preprocessFileLineNumbers "lib.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"} && {!isNil "ACME_fnc_equipmentMonitorAction"}};
"join actor" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3996, 3996, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_actor = player; publicVariable "MPX_actor";
waitUntil {sleep 0.5; !isNil "MPX_pat3"};
private _t = time;
if (isMultiplayer) then {waitUntil {sleep 0.5; !isNil "MPX_watchIn" || {time - _t > 180}}};
(format ["players in: watch %1 mp %2 server %3", !isNil "MPX_watchIn", isMultiplayer, isServer]) call MPS_log;
sleep 5;
"start" call MPS_log;
private _pat = MPX_pat; private _pat2 = MPX_pat2;
private _side = [1.6, -1.2, 1.3];
player addBackpack "B_Carryall_khk";
{player addItemToBackpack _x} forEach ["ACME_ACCUVAC", "ACME_TempusPro_Item", "ACME_TempusLS_Item", "ACE_fieldDressing"];
MPS_waitDev = {
    params ["_p", "_k"];
    [compile format ["private _d = MPX_pat getVariable ['ACME_eq_%1', objNull]; !isNull _d && {!(_d getVariable ['ACME_eq_busy', false])}", _k], 25] call MPS_wait
};
MPS_sensorOn = {
    params ["_kind", "_index"];
    private _dev = MPX_pat getVariable ["ACME_eq_" + _kind, objNull];
    if (isNull _dev) exitWith {false};
    if (_kind == "ls") exitWith {_dev getVariable [["acme_tempusls_ecg", "acme_tempusls_pads"] select (_index == 5), _index == 5]};
    (_dev getVariable ["acme_tempus_sensors", [true, false, false, false, false]]) select _index
};
MPS_proAttach = [["ACME_TempusProECGAttach", "body", "pro", 0], ["ACME_TempusProSpO2Attach", "rightarm", "pro", 1],
    ["ACME_TempusProNIBPAttach", "rightarm", "pro", 2], ["ACME_TempusProCapnoAttach", "head", "pro", 3],
    ["ACME_TempusProTemperatureAttach", "body", "pro", 4]];
MPS_lsAttach = [["ACME_TempusLSECGAttach", "body", "ls", 0], ["ACME_TempusLSPadsAttach", "body", "ls", 5]];
// the menu as it stands: every action this medic is offered on the casualty, minus the monitors' own
MPS_generic = {(MPX_pat call MPS_treatable) select {!("Tempus" in _x)}};
MPS_treat = {
    params ["_cls", "_part", "_kind", "_index"];
    private _started = [player, MPX_pat, _part, _cls] call ace_medical_treatment_fnc_treatment;
    sleep 0.5;
    [{isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}, 15] call MPS_wait;
    private _on = [compile format ["['%1', %2] call MPS_sensorOn", _kind, _index], 12] call MPS_wait;
    sleep 1;
    [_started, _on]
};
MPS_after = {
    params ["_list", "_tag", "_gen0"];
    private _left = _list select {!([_x select 2, _x select 3] call MPS_sensorOn)};
    private _bad = _left select {!([player, MPX_pat, _x select 1, _x select 0] call ace_medical_treatment_fnc_canTreatCached)};
    private _view = ["ACME_TempusProView", "ACME_TempusLSView"] select ((_list select 0 select 2) == "ls");
    private _gen = call MPS_generic;
    private _lost = _gen0 - _gen;
    [_bad isEqualTo [] && {[player, MPX_pat, "body", _view] call ace_medical_treatment_fnc_canTreatCached} && {_lost isEqualTo []} && {count _gen > 10},
        format ["monitor actions left %1 missing %2, view %3, other medical actions %4 (lost %5)", count _left - count _bad, _bad apply {_x select 0},
            [player, MPX_pat, "body", _view] call ace_medical_treatment_fnc_canTreatCached, count _gen, _lost]]
};

// ---- floor: ACCUVAC, Tempus Pro and LS set up beside casualty 1, vomit in his airway ----
[_pat] call MPS_side; sleep 0.5;
(format ["casualty down %1 s", (serverTime - (_pat getVariable ["MPS_downAt", 0])) toFixed 0]) call MPS_log;
["params ['_p']; [_p, [['vomit', 2], ['vomitCount', 3]], true] call ACM_airway_fnc_setAirwayState; true", [_pat]] call MPS_srv;
["D3floor", [_pat]] call MPS_set;
[player, _pat, "accu", "setup"] remoteExecCall ["ACME_fnc_equipmentRequest", 2];
[_pat, "accu"] call MPS_waitDev; sleep 2;
[player, _pat, "pro", "setup", true] call ACME_fnc_equipmentMonitorAction;
[_pat, "pro"] call MPS_waitDev; sleep 2;
[player, _pat, "ls", "setup", true] call ACME_fnc_equipmentMonitorAction;
[_pat, "ls"] call MPS_waitDev; sleep 2;
private _gen0 = call MPS_generic;
(format ["floor: generic actions %1: %2", count _gen0, _gen0]) call MPS_log;
["D3 floor setup", !isNull (_pat getVariable ["ACME_eq_accu", objNull]) && {!isNull (_pat getVariable ["ACME_eq_pro", objNull])} && {!isNull (_pat getVariable ["ACME_eq_ls", objNull])} && {[player, _pat] call ACME_fnc_equipmentAvailable},
    format ["accu %1 pro %2 ls %3, ACCUVAC available %4, other actions %5", typeOf (_pat getVariable ["ACME_eq_accu", objNull]), typeOf (_pat getVariable ["ACME_eq_pro", objNull]), typeOf (_pat getVariable ["ACME_eq_ls", objNull]), [player, _pat] call ACME_fnc_equipmentAvailable, count _gen0]] call MPS_case;

// ---- packaged in a Talon II ----
private _tl = ["ACME_Talon_Open", (getPosATL _pat) vectorAdd [0, 2.2, -((getPosATL _pat) select 2)], 0] call MPS_mk;
sleep 2;
[_tl, [-3.5, -3.5, 2]] call MPS_camNear;
["D2pack", [_pat, _tl]] call MPS_set;
[player, "strap", _pat, _tl] call acme_sked_fnc_request;
[{typeOf (MPX_pat getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}, 20] call MPS_wait;
private _mounted = {
    private _ok = true;
    {private _d = MPX_pat getVariable ["ACME_eq_" + _x, objNull];
     if (isNull _d || {isNull attachedTo _d} || {(attachedTo _d) isNotEqualTo (_d getVariable ["ACME_eq_litterMount", objNull])}) then {_ok = false};} forEach ["accu", "pro", "ls"];
    _ok
};
private _m = [_mounted, 25] call MPS_wait;
private _lit = _pat getVariable ["acme_sked_litter", objNull];
[_lit modelToWorld [-0.95, 0, 0], getDir _lit + 90] call MPS_place;
sleep 3;
private _gen1 = call MPS_generic;
(format ["talon: generic actions %1, lost vs floor %2, new %3", count _gen1, _gen0 - _gen1, _gen1 - _gen0]) call MPS_log;
["D2 packaged", _m && {count _gen1 > 10} && {[player, _pat] call ACME_fnc_equipmentAvailable}, format ["units on the litter %1, ACCUVAC available %2, other actions %3 (vs %4 on the floor; lost %5)", _m, [player, _pat] call ACME_fnc_equipmentAvailable, count _gen1, count _gen0, _gen0 - _gen1]] call MPS_case;

// ---- D2: every Tempus Pro and LS sensor in turn; after each, everything else still offered ----
{
    private _r = _x call MPS_treat;
    ([MPS_proAttach, "pro", _gen1] call MPS_after) params ["_ok", "_txt"];
    [format ["D2 after %1", _x select 0], (_r select 0) && (_r select 1) && _ok, format ["started %1 on %2; %3", _r select 0, _r select 1, _txt]] call MPS_case;
} forEach MPS_proAttach;
{
    private _r = _x call MPS_treat;
    ([MPS_lsAttach, "ls", _gen1] call MPS_after) params ["_ok", "_txt"];
    [format ["D2 after %1", _x select 0], (_r select 0) && (_r select 1) && _ok, format ["started %1 on %2; %3", _r select 0, _r select 1, _txt]] call MPS_case;
} forEach (MPS_lsAttach select {!([_x select 2, _x select 3] call MPS_sensorOn)});

// ---- D3: suction on the packaged casualty ----
["D3suction", [_pat, _lit]] call MPS_set;
private _fluid0 = [_pat] call ACME_fnc_laryngoFluidState;
[player, _pat, 1] call ACME_fnc_suctionOpen;
sleep 2;
private _dlg = uiNamespace getVariable ["ACME_laryngo_dlg", displayNull];
private _held = uiNamespace getVariable ["ACME_laryngo_held", ""];
(uiNamespace getVariable ["ACME_laryngo_rect", [0,0,1,1]]) params ["_rx", "_ry", "_rw", "_rh"];
(uiNamespace getVariable ["ACME_Laryngo_ShakeBase_off", [0,0]]) params ["_dx", "_dy"];
(uiNamespace getVariable ["ACME_laryngo_mouthZone", [0.502, 0.172, 0.16]]) params ["_mu", "_mv"];
MPS_mouth = [_rx + _mu * _rw + _dx, _ry + _mv * _rh + _dy];
isNil {uiNamespace setVariable ["ACME_laryngo_cur", MPS_mouth]; [] call ACME_fnc_laryngoSuctionPin;};
sleep 0.5;
private _pin = uiNamespace getVariable ["ACME_laryngo_sucPinned", false];
private _cleared = [{((MPX_pat getVariable ["ACM_airway_AirwayObstructionVomit_State", 0]) == 0) && {(([MPX_pat] call ACME_fnc_laryngoFluidState) select 1) == ""}}, 30] call MPS_wait;
[] call ACME_fnc_laryngoSuctionPin;
sleep 0.5;
_dlg = uiNamespace getVariable ["ACME_laryngo_dlg", displayNull];
if (!isNull _dlg) then {_dlg closeDisplay 2;};
sleep 2;
private _gen2 = call MPS_generic;
["D3 suction", _held == "suction" && {_pin} && {_cleared},
    format ["vomit before %1, catheter in hand '%2', parked %3, cleared %4", _fluid0, _held, _pin, _cleared]] call MPS_case;
["D3 menus after suction", (_gen1 - _gen2) isEqualTo [] && {[player, _pat] call ACME_fnc_equipmentAvailable} && {[player, _pat, "body", "ACME_TempusProView"] call ace_medical_treatment_fnc_canTreatCached},
    format ["other actions %1 (lost %2), ACCUVAC available %3, Pro view %4", count _gen2, _gen1 - _gen2, [player, _pat] call ACME_fnc_equipmentAvailable, [player, _pat, "body", "ACME_TempusProView"] call ace_medical_treatment_fnc_canTreatCached]] call MPS_case;

// ---- D5: NIBP from the medical menu, then from the screen's START ----
private _pro = _pat getVariable ["ACME_eq_pro", objNull];
MPS_bpDev = _pro; publicVariable "MPS_bpDev";
[_pro, true] call ACME_fnc_tempusPower;
// the screen admits readings after its 10.8 s start-up; the menu row waits as long
sleep 12;
_pro setVariable ["acme_tempus_pw", [true, (_pro getVariable ["acme_tempus_pw", [true, 0]]) select 1, true], true];
sleep 2;
MPS_row = {
    private _e = []; [MPX_pat, 1, _e] call ACME_fnc_tempusMenuEntry;
    private _r = _e findIf {"BP" in (_x select 0)};
    if (_r < 0) then {""} else {(_e select _r) select 0}
};
(format ["D5 row before %1 bp %2", call MPS_row, _pro getVariable ["acme_tempus_bp", []]]) call MPS_log;
["D5menu", [_pat, _lit]] call MPS_set;
private _bp0 = _pro getVariable ["acme_tempus_bp", []];
private _t0 = CBA_missionTime;
[player, _pat, "pro", "nibp", true, _pro] call ACME_fnc_equipmentMonitorAction;
private _got = [{(MPS_bpDev getVariable ["acme_tempus_bp", []]) isNotEqualTo _bp0}, 35] call MPS_wait;
private _dt = CBA_missionTime - _t0;
private _bp = _pro getVariable ["acme_tempus_bp", []];
private _plan = _pro getVariable ["acme_tempus_nibpPlan", []];
sleep 0.5;
private _row = call MPS_row;
private _vit = _pro getVariable ["acme_tempus_v", []];
(format ["D5 menu BP: result %1 after %2 s, plan %3, vitals sys/dia %4/%5, row '%6'", _bp, _dt toFixed 2, _plan, _vit param [3, -1], _vit param [4, -1], _row]) call MPS_log;
["D5 menu BP", _got && {_dt > 17} && {_dt < 22.5} && {count _bp == 4} && {(_bp select 0) > 40} && {(format ["%1/%2", _bp select 0, _bp select 1]) in _row},
    format ["result %1/%2 after %3 s (cycle 1+top/80+0.6+steps*0.8+1.2, feed every 1.5 s), row '%4'", _bp param [0, "?"], _bp param [1, "?"], _dt toFixed 1, _row]] call MPS_case;
// the screen (local browser): START in the page, the device gets the start and the result comes to the menu
// (no JSDialog handler of the test's own on the control: only the last one added is called, so the mod's own would be cut off)
[_pro] call ACME_fnc_tempusUse;
private _open = [{!isNull (uiNamespace getVariable ["ACME_Tempus_dlg", displayNull])}, 8] call MPS_wait;
private _b = (uiNamespace getVariable ["ACME_Tempus_dlg", displayNull]) displayCtrl 100;
private _ready = [{(((uiNamespace getVariable ["ACME_Tempus_dlg", displayNull]) displayCtrl 100) getVariable ["acme_tempus_ready", false])}, 20] call MPS_wait;
(format ["D5 screen open %1 ready %2", _open, _ready]) call MPS_log;
if (_ready) then {
    sleep 4;
    ["D5screen", [_pat, _lit]] call MPS_set;
    _bp0 = _pro getVariable ["acme_tempus_bp", []];
    private _start0 = _pro getVariable ["acme_tempus_nibp", -1];
    _t0 = CBA_missionTime;
    _b ctrlWebBrowserAction ["ExecJS", "tp.nibp(0)"];
    private _heard = [compile format ["(MPS_bpDev getVariable ['acme_tempus_nibp', -1]) > %1", _start0], 5] call MPS_wait;
    _got = [{(MPS_bpDev getVariable ["acme_tempus_bp", []]) isNotEqualTo _bp0}, 35] call MPS_wait;
    _dt = CBA_missionTime - _t0;
    sleep 0.5;
    _bp = _pro getVariable ["acme_tempus_bp", []];
    ["D5 screen START", _heard && {_got} && {_dt > 17} && {_dt < 23} && {(_bp param [0, 0]) > 40} && {(format ["%1/%2", _bp param [0, 0], _bp param [1, 0]]) in (call MPS_row)},
        format ["the device heard START %1, result %2 after %3 s, row '%4'", _heard, _bp, _dt toFixed 1, call MPS_row]] call MPS_case;
    (uiNamespace getVariable ["ACME_Tempus_dlg", displayNull]) closeDisplay 2;
} else {["D5 screen START", false, "the page did not report ready"] call MPS_case;};
sleep 2;

// ---- D1: Tempus Pro + LS leads on, the Talon lifted in front and carried: no fling ----
_lit = _pat getVariable ["acme_sked_litter", _lit];
private _hs = (getArray (configOf _lit >> "acmeLitterHandles")) apply {_lit modelToWorldWorld (_lit selectionPosition [_x, "Memory"])};
private _a = ((_hs select 0) vectorAdd (_hs select 1)) vectorMultiply 0.5;
private _bb = ((_hs select 2) vectorAdd (_hs select 3)) vectorMultiply 0.5;
private _out = _a vectorDiff _bb; _out set [2, 0]; _out = vectorNormalized _out;
[_a vectorAdd (_out vectorMultiply 0.6), ((_out select 0) atan2 (_out select 1)) + 180] call MPS_place;
sleep 1;
["D1lift", [_pat, _lit]] call MPS_set;
[player, "frontLift", _lit] call acme_sked_fnc_request;
private _fl = [{!isNull (player getVariable ["acme_frontObject", objNull])}, 10] call MPS_wait;
sleep 2;
private _zmax = 0;
MPS_zOn = true;
[] spawn {MPS_zmax = 0; while {MPS_zOn} do {MPS_zmax = MPS_zmax max ((getPosATL MPX_pat) select 2); sleep 0.02}};
["D1", [["walk", 6], ["turn", 90, 45], ["walk", 3], ["hold", 1]], [_pat, _lit]] call MPS_walk;
["D1down", [_pat, _lit]] call MPS_set;
[player, "frontPlace", _lit] call acme_sked_fnc_request;
sleep 4;
MPS_zOn = false;
_lit = _pat getVariable ["acme_sked_litter", _lit];
["D1 carry with leads", _fl && {MPS_zmax < 1.9} && {(attachedTo _pat) isEqualTo _lit} && {call _mounted},
    format ["lifted %1, casualty highest ATL %2 m, on %3, units still mounted %4, ropes on units %5", _fl, MPS_zmax toFixed 2, typeOf attachedTo _pat, call _mounted,
        (["accu", "pro", "ls"] apply {count ropes (_pat getVariable ["ACME_eq_" + _x, objNull])})]] call MPS_case;

// ---- D4: direct pressure on casualty 2, then an ACE carry ----
[_pat2] call MPS_side; sleep 0.5;
["D4", [_pat2]] call MPS_set;
private _dp = [player, _pat2, "leftleg", "ACME_DirectPressure"] call ace_medical_treatment_fnc_treatment;
private _on = [{player getVariable ["ACME_DP_Active", false]}, 10] call MPS_wait;
sleep 3;
(format ["D4 DP started %1 active %2 anim %3", _dp, _on, call MPS_anim]) call MPS_log;
["D4carry", [_pat2]] call MPS_set;
[player, _pat2] call ace_dragging_fnc_startCarry;
private _car = [{player getVariable ["ace_dragging_isCarrying", false]}, 15] call MPS_wait;
[{(attachedTo _pat2) isEqualTo player}, 25] call MPS_wait;
sleep 2;
private _pa = toLowerANSI animationState _pat2;
["D4 DP then carry", _on && _car && {!(player getVariable ["ACME_DP_Active", false])} && {(attachedTo _pat2) isEqualTo player} && {"carried" in _pa},
    format ["DP on %1, carrying %2, DP still active %3, casualty on %4 anim %5, medic anim %6", _on, _car, player getVariable ["ACME_DP_Active", false], attachedTo _pat2, _pa, call MPS_anim]] call MPS_case;
if (player getVariable ["ace_dragging_isCarrying", false]) then {[player, _pat2] call ace_dragging_fnc_dropObject_carry; sleep 4;};

// ---- D5b: no pulse: NIBP fails, the row reads --/-- ----
_pro = _pat getVariable ["ACME_eq_pro", objNull];
["params ['_p']; [_p, true] call ace_medical_status_fnc_setCardiacArrestState; true", [_pat]] call MPS_srv;
sleep 6;
["D5nopulse", [_pat]] call MPS_set;
_bp0 = _pro getVariable ["acme_tempus_bp", []];
[_pat] call MPS_side; sleep 1;
(format ["D5b nibp allowed %1, distance %2", [player, _pat, "pro", "nibp", true, _pro] call ACME_fnc_equipmentMonitorAction, player distance _pat]) call MPS_log;
(format ["D5b request at %1, bp before %2, dev %3 pro %4, sensors %5, vitals %6", CBA_missionTime, _bp0, MPS_bpDev, _pro, _pro getVariable ["acme_tempus_sensors", []], _pro getVariable ["acme_tempus_v", []]]) call MPS_log;
for "_i" from 1 to 9 do {sleep 5; (format ["D5b +%1 s: req %2 nibp %3 bp %4 stop %5", _i * 5, _pro getVariable ["ACME_eq_nibpRequest", -1], _pro getVariable ["acme_tempus_nibp", -1], _pro getVariable ["acme_tempus_bp", []], _pro getVariable ["acme_tempus_nibpStop", -1]]) call MPS_log; if ((_pro getVariable ["acme_tempus_bp", []]) isNotEqualTo _bp0) exitWith {};};
_got = (_pro getVariable ["acme_tempus_bp", []]) isNotEqualTo _bp0;
sleep 1;
_bp = _pro getVariable ["acme_tempus_bp", []];
_row = call MPS_row;
_vit = _pro getVariable ["acme_tempus_v", []];
["D5 no pulse", _got && {(_bp param [0, 0]) < 0} && {"--/--" in _row}, format ["cardiac arrest %1, HR %2, result %3, row '%4'", _pat getVariable ["ace_medical_inCardiacArrest", false], _vit param [0, -1], _bp, _row]] call MPS_case;

// ---- D6: the Tempus LS from its own screen: CHARGE and SHOCK in the page, the shock reaches him once ----
private _ls = _pat getVariable ["ACME_eq_ls", objNull];
MPS_lsDev = _ls;
["params ['_p']; [_p, 2] call ACME_fnc_arrestLocal; true", [_pat]] call MPS_srv;
sleep 3;
private _rh0 = [_pat] call ACME_fnc_rhythmGet;
if !((_ls getVariable ["acme_tempusls_pw", [false]]) select 0) then {[_ls, true] call ACME_fnc_tempusLsPower; sleep 12;};
[_pat] call MPS_side; sleep 1;
[_ls] call ACME_fnc_tempusLsUse;
_open = [{!isNull (uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull])}, 8] call MPS_wait;
_b = (uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull]) displayCtrl 100;
_ready = [{(((uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull]) displayCtrl 100) getVariable ["acme_tempusls_ready", false])}, 20] call MPS_wait;
sleep 6;
private _shocks0 = count (_ls getVariable ["acme_tempusls_shocks", []]);
private _last0 = _pat getVariable ["ACM_circulation_AED_LastShock", -60];
_b ctrlWebBrowserAction ["ExecJS", "tls.key('charge')"];
private _armed = [{MPS_lsDev getVariable ["acme_tempusls_armed", false]}, 15] call MPS_wait;
private _joule = (_ls getVariable ["acme_tempusls_charge", []]) param [4, -1];
sleep 1;
_b ctrlWebBrowserAction ["ExecJS", "tls.key('shock')"];
private _fired = [compile format ["count (MPS_lsDev getVariable ['acme_tempusls_shocks', []]) > %1", _shocks0], 6] call MPS_wait;
sleep 3;
_b ctrlWebBrowserAction ["ExecJS", "tls.key('shock')"];
sleep 2;
private _n = count (_ls getVariable ["acme_tempusls_shocks", []]) - _shocks0;
["D6 LS charge and shock", _open && _ready && _armed && _fired && {_n == 1} && {!(_ls getVariable ["acme_tempusls_armed", false])} && {(_pat getVariable ["ACM_circulation_AED_LastShock", -60]) > _last0},
    format ["open %1 ready %2, charged %3 to %4 J, shocks %5 (one is right, SHOCK was pressed again without a charge), rhythm %6 then %7", _open, _ready, _armed, _joule, _n, _rh0, [_pat] call ACME_fnc_rhythmGet]] call MPS_case;
(uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull]) closeDisplay 2;
sleep 1;

// ======== H1: the blood cooler prop. The actor carries a cooler, opens the transfusion menu on casualty 2, picks a
// cooled unit and draws it; a closed cooler is set down at his right, opens, a unit lifts out, and it goes when the menu
// closes; the observer logs what it draws (CPROP lines); the server counts objects before and after ========
if !(isNull (findDisplay 86000)) then {closeDialog 0; sleep 1};
[_pat2] call MPS_side; sleep 0.5;
player addItemToBackpack "ACME_BloodCooler_CSWB4U";
private _tc = time;
private _rowsOk = [{count ([player] call ACME_fnc_coolerRows) > 0}, 25] call MPS_wait;
(format ["H1 timing %1, cooler rows %2 after %3 s", ["enabled"] call ACME_fnc_bloodTiming, count ([player] call ACME_fnc_coolerRows), (time - _tc) toFixed 1]) call MPS_log;
private _o0 = ["[count allMissionObjects '', count (allSimpleObjects []), count (entities [[], [], true, false])]", []] call MPS_srv;
["H1", [_pat2]] call MPS_set;
[player, _pat2, "leftarm"] call ACM_circulation_fnc_openTransfusionMenu;
private _open = [{!isNull (findDisplay 86000)}, 10] call MPS_wait;
sleep 2;
isNil {call ACME_fnc_updateTransfusionControls};
sleep 1;
private _list = (findDisplay 86000) displayCtrl 86005;
private _rows = []; for "_i" from 0 to (lbSize _list - 1) do {_rows pushBack (_list lbData _i)};
private _ci = _rows findIf {((_x splitString "|") param [2, ""]) == "COOLER"};
(format ["H1 menu %1 rows %2 cooled row %3", _open, _rows, _ci]) call MPS_log;
private _bag = ((_rows param [_ci, ""]) splitString "|") param [0, ""];
_list lbSetCurSel _ci;
private _picked = false;
isNil {_picked = [player, "pick"] call ACME_fnc_coolerPropCue};
private _tPick = time;
sleep 0.2;
private _mine = {private _e = (missionNamespace getVariable ["ACME_coolerProps", createHashMap]) getOrDefault [hashValue player, []]; _e};
private _e1 = call _mine; // (picking the row already set it down: by now its lid may be up)
sleep 1.2;
private _e2 = call _mine;
private _m1 = if (count _e1 > 3 && {!isNull (_e1 select 3)}) then {(getModelInfo (_e1 select 3)) select 0} else {"-"};
private _m2 = if (count _e2 > 3 && {!isNull (_e2 select 3)}) then {(getModelInfo (_e2 select 3)) select 0} else {"-"};
private _rel = if (count _e2 > 3 && {!isNull (_e2 select 3)}) then {player worldToModel ASLToAGL getPosASL (_e2 select 3)} else {[]};
[player, [1.4, 1.6, 1.4], [0.5, 0, 0.1], "H1: cooler set down and open beside the medic", [_pat2]] call MPS_lookAt;
private _bags0 = {(_x find "ACME_BloodBag_") == 0} count (items player);
private _dr = false;
isNil {_dr = [player, _bag] call ACME_fnc_coolerDraw};
sleep 0.6;
private _e3 = call _mine;
private _lifted = if (count _e3 > 4) then {count (_e3 select 4)} else {-1};
sleep 2;
private _bags1 = {(_x find "ACME_BloodBag_") == 0} count (items player);
closeDialog 0;
sleep 2.5;
private _gone = (call _mine) isEqualTo [];
private _o1 = ["[count allMissionObjects '', count (allSimpleObjects []), count (entities [[], [], true, false])]", []] call MPS_srv;
["H1 cooler prop (actor's view)", _open && {_ci >= 0} && {_picked} && {"bloodcooler4u" in _m1} && {"open" in _m2} && {_lifted >= 1} && {_gone} && {_o0 isEqualTo _o1},
    format ["menu %1, cooled row %2 (%3), pick cue %4; model at 0.2 s %5, at 1.4 s %6, at %7 (medic axes, + = right); draw %8 bags %9 -> %10, lifted parts %11; gone after close %12; server objects/simple/entities before %13 after %14",
        _open, _ci, _bag, _picked, _m1, _m2, _rel apply {_x toFixed 2}, _dr, _bags0, _bags1, _lifted, _gone, _o0, _o1]] call MPS_case;
["H1 observer", "INFO", "see the watch's CPROP lines"] call MPS_case;

["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
