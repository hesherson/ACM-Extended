// ======== v1.4.1.2 smoke, block G: several players on one casualty (HPMK and visual bugs). The actor is medic A,
// the helper medic B, the observer (watch) draws and logs. Every client logs what it draws of each casualty (HPV). ========
call compile preprocessFileLineNumbers "log.sqf";
call compile preprocessFileLineNumbers "lib.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"} && {!isNil "ACME_fnc_hpmkWrap"}};
"join actor" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3996, 3996, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_actor = player; publicVariable "MPX_actor";
waitUntil {sleep 0.5; !isNil "MPX_pat4"};
private _t = time;
waitUntil {sleep 0.5; (!isNil "MPX_watchIn" && {!isNil "MPX_helperIn"}) || {time - _t > 700}};
(format ["players in: watch %1 helper %2", !isNil "MPX_watchIn", !isNil "MPX_helperIn"]) call MPS_log;
sleep 5;
"start" call MPS_log;
player addBackpack "B_Carryall_khk";
{player addItemToBackpack _x} forEach ["ACME_TempusPro_Item", "ACME_TempusPro_Item", "ACME_PocketBVM", "ACE_fieldDressing", "ACE_fieldDressing"];
{player addItem _x} forEach ["ACME_HPMK", "ACME_HPMK", "ACME_HPMK", "ACME_HPMK", "ACME_HPMK"];
private _pat = MPX_pat; private _pat2 = MPX_pat2; private _pat3 = MPX_pat3; private _pat4 = MPX_pat4;
private _side = [1.6, -1.2, 1.3];
MPS_litterOf = {params ["_p", "_d"]; _p getVariable ["acme_sked_litter", _d]};
MPS_hpmkN = {{_x == "ACME_HPMK"} count (items player)};
// the helper: a code string run on its machine with the casualty as _this select 0 (it gets its own kit first)
MPS_h = {params ["_o", "_code"]; ["run", _o, _code] call MPS_cmd};
MPS_hIdle = {["", objNull] call MPS_cmd; sleep 0.6};
MPS_hWait = {params ["_tag", ["_max", 30]]; private _n = format ["MPH_%1", _tag]; [compile format ["!isNil '%1'", _n], _max] call MPS_wait};
// A's own treatment through ACE, then its progress bar to the end
MPS_treat = {
    params ["_p", "_part", "_cls"];
    private _ok = [player, _p, _part, _cls] call ace_medical_treatment_fnc_treatment;
    private _t0 = time; sleep 0.3;
    waitUntil {sleep 0.1; isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull]) || {time - _t0 > 25}};
    (format ["ATREAT|%1|%2|started %3|took %4 s", _cls, _part, _ok, (time - _t0) toFixed 1]) call MPS_log;
    _ok
};
MPS_lookG = {params ["_o", "_cap", ["_u", []]]; [_o, _side, [0, 0, 0.2], _cap, _u] call MPS_lookAt};
// the helper: kit, then stand on the casualty's other side
[objNull, "removeAllWeapons player; player addBackpack 'B_Carryall_khk'; {player addItemToBackpack _x} forEach ['ACE_fieldDressing','ACE_fieldDressing','ACE_fieldDressing','ACE_fieldDressing','ACME_PocketBVM']; {player addItem _x} forEach ['ACME_HPMK','ACME_HPMK','ACME_HPMK']; MPH_kit = true; publicVariable 'MPH_kit'; true"] call MPS_h;
["kit", 15] call MPS_hWait; call MPS_hIdle;
// (on the far side of the casualty, facing him)
MPS_hSide = {params ["_p"]; [_p, format ["[_this select 0, -1.2] call MPS_side; MPH_side%1 = true; publicVariable 'MPH_side%1'; true", _p getVariable ["MPS_i", 0]]] call MPS_h; sleep 3; call MPS_hIdle};

// ======== G1: A preps and wraps the HPMK while B bandages, then while B puts a Tempus sensor on ========
[_pat] call MPS_side; sleep 0.5;
[_pat] call MPS_hSide;
[player, _pat, "pro", "setup", true] call ACME_fnc_equipmentMonitorAction;
[{private _d = MPX_pat getVariable ["ACME_eq_pro", objNull]; !isNull _d && {!(_d getVariable ["ACME_eq_busy", false])}}, 25] call MPS_wait;
sleep 2;
[_pat] call MPS_side; sleep 0.5;
private _n0 = call MPS_hpmkN;
["G1bandage", [_pat]] call MPS_set;
[_pat, "MPH_g1a = [_this select 0, 'leftleg', 'FieldDressing'] call MPH_treat; publicVariable 'MPH_g1a'"] call MPS_h;
sleep 0.8;
private _a1 = [_pat, "body", "ACME_PrepHPMK"] call MPS_treat;
["g1a", 25] call MPS_hWait; call MPS_hIdle;
sleep 1;
private _st1 = _pat getVariable ["ACME_hpmk_state", ""];
["G1sensor", [_pat]] call MPS_set;
[_pat, "MPH_g1b = [_this select 0, 'rightarm', 'ACME_TempusProSpO2Attach'] call MPH_treat; publicVariable 'MPH_g1b'"] call MPS_h;
sleep 0.5;
private _a2 = [_pat, "body", "ACME_WrapHPMK"] call MPS_treat;
["g1b", 25] call MPS_hWait; call MPS_hIdle;
sleep 4;
private _sens = (_pat getVariable ["ACME_eq_pro", objNull]) getVariable ["acme_tempus_sensors", []];
["G1 wrap during B's treatments", _a1 && _a2 && {_st1 == "prepped"} && {(_pat getVariable ["ACME_hpmk_state", ""]) == "wrapped"} && {vest _pat == "ACME_HPMK_Worn"} && {(_n0 - call MPS_hpmkN) == 1}
    && {!isNil "MPH_g1a"} && {!isNil "MPH_g1b"} && {isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])},
    format ["A prep %1 (state then %2) wrap %3, state %4 vest %5, HPMK used by A %6; B bandage started %7, B SpO2 started %8, sensors now %9",
        _a1, _st1, _a2, _pat getVariable ["ACME_hpmk_state", ""], vest _pat, _n0 - call MPS_hpmkN, missionNamespace getVariable ["MPH_g1a", "?"], missionNamespace getVariable ["MPH_g1b", "?"], _sens]] call MPS_case;
[_pat, "G1: wrapped while B treated", [_pat]] call MPS_lookG;

// ======== G2: A unwraps while B puts the capnography line on; then A removes the HPMK: clothes and pose back ========
["G2unwrap", [_pat]] call MPS_set;
[_pat, "MPH_g2a = [_this select 0, 'head', 'ACME_TempusProCapnoAttach'] call MPH_treat; publicVariable 'MPH_g2a'"] call MPS_h;
sleep 0.5;
private _u1 = [_pat, "body", "ACME_UnwrapHPMK"] call MPS_treat;
["g2a", 25] call MPS_hWait; call MPS_hIdle;
sleep 3;
private _st2 = _pat getVariable ["ACME_hpmk_state", ""];
["G2remove", [_pat]] call MPS_set;
[_pat, "MPH_g2b = [_this select 0, 'leftleg', 'FieldDressing'] call MPH_treat; publicVariable 'MPH_g2b'"] call MPS_h;
sleep 0.5;
private _r1 = [_pat, "body", "ACME_RemoveHPMK"] call MPS_treat;
["g2b", 25] call MPS_hWait; call MPS_hIdle;
sleep 5;
private _an = toLowerANSI animationState _pat;
["G2 unwrap/remove during B's treatments", _u1 && _r1 && {_st2 == "prepped"} && {(_pat getVariable ["ACME_hpmk_state", ""]) == ""}
    && {uniform _pat == "U_B_CombatUniform_mcam"} && {vest _pat == "V_PlateCarrier1_rgr"} && {!("litter" in _an)},
    format ["A unwrap %1 (state then %2) remove %3, state now '%4', uniform %5 vest %6 anim %7; B capno %8, B bandage %9, HPMK back to A %10",
        _u1, _st2, _r1, _pat getVariable ["ACME_hpmk_state", ""], uniform _pat, vest _pat, _an, missionNamespace getVariable ["MPH_g2a", "?"], missionNamespace getVariable ["MPH_g2b", "?"], (call MPS_hpmkN) - _n0 + 1]] call MPS_case;
[_pat, "G2: unwrapped and removed while B treated", [_pat]] call MPS_lookG;

// ======== G3: B has the medical menu open on him while A preps, wraps and loads him onto a Talon ========
["G3menu", [_pat]] call MPS_set;
[_pat, "[_this select 0] call ace_medical_gui_fnc_openMenu; sleep 1; private _t0 = time; private _seen = 0; private _n = 0;
    while {time - _t0 < 28} do {_n = _n + 1; if (!isNull (uiNamespace getVariable ['ace_medical_gui_menuDisplay', displayNull])) then {_seen = _seen + 1}; sleep 1};
    MPH_g3 = [_seen, _n, ace_medical_gui_target isEqualTo (_this select 0)]; publicVariable 'MPH_g3'; closeDialog 0; true"] call MPS_h;
sleep 1.5;
private _p3 = [_pat, "body", "ACME_PrepHPMK"] call MPS_treat; sleep 0.5;
private _w3 = [_pat, "body", "ACME_WrapHPMK"] call MPS_treat; sleep 1;
private _tl1 = ["ACME_Talon_Open", (getPosATL _pat) vectorAdd [0, 1.4, -(getPosATL _pat select 2)], 0] call MPS_mk;
sleep 2;
[_pat] call MPS_side; sleep 0.5;
[player, _tl1, _pat] call acme_sked_fnc_strapNearest;
private _l3 = [{typeOf (MPX_pat getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}, 25] call MPS_wait;
["g3", 40] call MPS_hWait; call MPS_hIdle;
sleep 3;
private _o1 = [_pat, objNull] call MPS_litterOf;
["G3 B's menu open during A's actions", _p3 && _w3 && _l3 && {((missionNamespace getVariable ["MPH_g3", [0, 1]]) select 0) >= 20},
    format ["A prep %1 wrap %2 loaded %3 (on %4, state %5); B menu open %6 of %7 s, target kept %8", _p3, _w3, _l3, typeOf attachedTo _pat, _pat getVariable ["ACME_hpmk_state", ""],
        (missionNamespace getVariable ["MPH_g3", [-1, -1, false]]) select 0, (missionNamespace getVariable ["MPH_g3", [-1, -1, false]]) select 1, (missionNamespace getVariable ["MPH_g3", [-1, -1, false]]) select 2]] call MPS_case;
[_o1, "G3: wrapped and on the Talon", [_pat]] call MPS_lookG;

// ======== G4: both medics start the same exclusive action at once ========
// (a) both prep, then both wrap casualty 2
[_pat2] call MPS_side; sleep 0.5;
[_pat2] call MPS_hSide;
[_pat2] call MPS_side; sleep 0.5;
private _hn = "MPH_hn0 = {_x == 'ACME_HPMK'} count (items player); publicVariable 'MPH_hn0'; ";
[_pat2, _hn + "true"] call MPS_h; ["hn0", 10] call MPS_hWait; call MPS_hIdle;
private _hn0 = MPH_hn0; MPH_hn0 = nil;
_n0 = call MPS_hpmkN;
["G4prep", [_pat2]] call MPS_set;
[_pat2, "MPH_g4a = [_this select 0, 'body', 'ACME_PrepHPMK'] call MPH_treat; publicVariable 'MPH_g4a'"] call MPS_h;
private _pa = [_pat2, "body", "ACME_PrepHPMK"] call MPS_treat;
["g4a", 25] call MPS_hWait; call MPS_hIdle;
sleep 2;
private _st4 = _pat2 getVariable ["ACME_hpmk_state", ""];
["G4wrap", [_pat2]] call MPS_set;
[_pat2, "MPH_g4b = [_this select 0, 'body', 'ACME_WrapHPMK'] call MPH_treat; publicVariable 'MPH_g4b'"] call MPS_h;
private _wa = [_pat2, "body", "ACME_WrapHPMK"] call MPS_treat;
["g4b", 25] call MPS_hWait; call MPS_hIdle;
sleep 4;
[_pat2, _hn + "true"] call MPS_h; ["hn0", 10] call MPS_hWait; call MPS_hIdle;
private _used = (_n0 - call MPS_hpmkN) + (_hn0 - MPH_hn0);
["G4 both prep + wrap", (_pat2 getVariable ["ACME_hpmk_state", ""]) == "wrapped" && {vest _pat2 == "ACME_HPMK_Worn"} && {_used == 1} && {_st4 == "prepped"},
    format ["A prep %1 wrap %2, B prep %3 wrap %4, state after prep %5 now %6, vest %7, HPMK used in all %8 (A %9 B %10)", _pa, _wa,
        missionNamespace getVariable ["MPH_g4a", "?"], missionNamespace getVariable ["MPH_g4b", "?"], _st4, _pat2 getVariable ["ACME_hpmk_state", ""], vest _pat2, _used, _n0 - call MPS_hpmkN, _hn0 - MPH_hn0]] call MPS_case;
MPH_hn0 = nil;
// (b) both load casualty 2 onto the same SKED at once
private _sk2 = ["ACME_SKED_Open", (getPosATL _pat2) vectorAdd [0, 2.4, -(getPosATL _pat2 select 2)], 0] call MPS_mk;
sleep 2;
["G4load", [_pat2, _sk2]] call MPS_set;
[_pat2, format ["[player, objectFromNetId '%1', _this select 0] call acme_sked_fnc_strapNearest; true", netId _sk2]] call MPS_h;
[player, _sk2, _pat2] call acme_sked_fnc_strapNearest;
private _l4 = [{typeOf (MPX_pat2 getVariable ["acme_sked_litter", objNull]) == "ACME_SKED_Wrapped"}, 25] call MPS_wait;
sleep 6; call MPS_hIdle;
private _o2 = [_pat2, objNull] call MPS_litterOf;
private _nearL = (nearestObjects [_pat2, ["ACME_SKED_Open", "ACME_SKED_Wrapped", "ACME_Talon_Open", "ACME_Talon_Occupied"], 4]) apply {typeOf _x};
["G4 both load", _l4 && {(attachedTo _pat2) isEqualTo _o2} && {count _nearL == 1}, format ["loaded %1 on %2, litters within 4 m %3, anim %4", _l4, typeOf attachedTo _pat2, _nearL, toLowerANSI animationState _pat2]] call MPS_case;
[_o2, "G4: wrapped and on the SKED after both acted", [_pat2]] call MPS_lookG;
// (c) both bag casualty 3 at once
[_pat3] call MPS_head; sleep 0.5;
["G4bvm", [_pat3]] call MPS_set;
[_pat3, "[_this select 0] call MPS_head; sleep 0.3; [player, _this select 0, false, false] call ACM_breathing_fnc_useBVM; sleep 6;
    MPH_g4c = toLowerANSI animationState player; publicVariable 'MPH_g4c'; sleep 2; missionNamespace setVariable ['ACM_core_ContinuousAction_Active', false]; true"] call MPS_h;
sleep 0.3;
[player, _pat3, false, false] call ACM_breathing_fnc_useBVM;
sleep 6;
private _myBvm = call MPS_anim;
["g4c", 15] call MPS_hWait;
missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false];
sleep 6; call MPS_hIdle;
private _bag = [_myBvm, MPH_g4c] select {"acme_bvm" in _x};
["G4 both BVM", count _bag <= 1 && {!("acme_bvm" in (call MPS_anim))}, format ["bagging: A %1, B %2; A after release %3", _myBvm, MPH_g4c, call MPS_anim]] call MPS_case;
sleep 4;
(format ["G4 B after release: see HST lines"]) call MPS_log;

// ======== G5: a late joiner: casualty 3 wrapped on the ground, 2 on a SKED (G4), 1 on a Talon docked on a carrier ========
[_pat3] call MPS_side; sleep 0.5;
[_pat3, "body", "ACME_PrepHPMK"] call MPS_treat; sleep 0.5;
[_pat3, "body", "ACME_WrapHPMK"] call MPS_treat; sleep 2;
_o1 = [_pat, _o1] call MPS_litterOf;
private _c1 = ["ACME_WheeledLitterCarrier", (getPosATL _o1) vectorAdd [2.4, 0, -((getPosATL _o1) select 2)], getDir _o1] call MPS_mk;
sleep 3;
[(getPosATL _o1) vectorAdd [0.9, -1.4, 0], 45] call MPS_place; sleep 0.5;
MPS_dockC = _c1;
private _dk = [{[player, "cartMount", MPS_dockC] call acme_sked_fnc_carrierCan}, 30] call MPS_wait;
[player, "cartMount", _c1] call acme_sked_fnc_request;
[{typeOf ([MPX_pat getVariable ["acme_sked_litter", objNull]] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"}, 15] call MPS_wait;
sleep 4;
_o1 = [_pat, _o1] call MPS_litterOf;
(format ["G5 setup: 3 %1 on '%2', 2 %3 on %4, 1 %5 on %6 on %7 (dock %8)", _pat3 getVariable ["ACME_hpmk_state", ""], typeOf attachedTo _pat3, _pat2 getVariable ["ACME_hpmk_state", ""], typeOf attachedTo _pat2,
    _pat getVariable ["ACME_hpmk_state", ""], typeOf attachedTo _pat, typeOf attachedTo _o1, _dk]) call MPS_log;
private _was = MPX_helperIn;
["G5", [_pat, _o1, _c1]] call MPS_set;
"JIPGO" call MPS_log;
_t = time;
waitUntil {sleep 0.5; !(MPX_helperIn isEqualTo _was) || {time - _t > 2400}};
(format ["helper back: %1", !(MPX_helperIn isEqualTo _was)]) call MPS_log;
sleep 15;
[_o1, "G5: Talon on the carrier, wrapped, after a player joined", [_pat]] call MPS_lookG; sleep 3;
[_o2, "G5: SKED, wrapped, after a player joined", [_pat2]] call MPS_lookG; sleep 3;
[_pat3, "G5: on the ground, wrapped, after a player joined", [_pat3]] call MPS_lookG; sleep 3;
["G5 late joiner", "INFO", "see the rejoined helper's VIS/PEL/HPV lines"] call MPS_case;
[objNull, "removeAllWeapons player; player addBackpack 'B_Carryall_khk'; MPH_kit = true; publicVariable 'MPH_kit'; true"] call MPS_h;
sleep 3; call MPS_hIdle;

// ======== G6: the full chain with Tempus Pro leads, an IV and the HPMK: ground, SKED, Talon, carrier, vehicle ========
[_pat4] call MPS_side; sleep 0.5;
[player, _pat4, "pro", "setup", true] call ACME_fnc_equipmentMonitorAction;
[{private _d = MPX_pat4 getVariable ["ACME_eq_pro", objNull]; !isNull _d && {!(_d getVariable ["ACME_eq_busy", false])}}, 25] call MPS_wait;
sleep 2;
[_pat4] call MPS_side; sleep 0.5;
{[_pat4, _x select 0, _x select 1] call MPS_treat; sleep 0.5} forEach [["body", "ACME_TempusProECGAttach"], ["rightarm", "ACME_TempusProSpO2Attach"], ["head", "ACME_TempusProCapnoAttach"]];
// (IV: catheter and a running saline bag, made where he is local, the server, as the IV rig does)
["params ['_m', '_u']; ['ACM_circulation_setIVLocal', [_m, _u, 'leftarm', 1, true, 0]] call CBA_fnc_localEvent; true", [player, _pat4]] call MPS_srv;
sleep 2;
["params ['_m', '_u']; if ((((_u getVariable ['ACM_circulation_IV_Placement', []]) param [2, []]) param [0, -1]) != 1) then {[_m, _u, 'leftarm', 1, true, 0] call ACM_circulation_fnc_setIVLocal}; [_u, 'leftarm', 'SalineIV_500', 1, true, 0] call ace_medical_treatment_fnc_ivBagLocal; true", [player, _pat4]] call MPS_srv;
sleep 2;
[_pat4, "body", "ACME_PrepHPMK"] call MPS_treat; sleep 0.5;
[_pat4, "body", "ACME_WrapHPMK"] call MPS_treat; sleep 3;
// T1: B sets triage Immediate from his machine (as the medical menu does); every machine draws the tape within ~5 s
["T1triage", [_pat4]] call MPS_set;
private _v0 = vest _pat4;
[_pat4, "private _p = _this select 0; if (!isNil 'ace_medical_treatment_fnc_setTriageStatus') then {[_p, 3] call ace_medical_treatment_fnc_setTriageStatus} else {_p setVariable ['ace_medical_triageLevel', 3, true]}; MPH_t1 = _p getVariable ['ace_medical_triageLevel', -1]; publicVariable 'MPH_t1'; true"] call MPS_h;
["t1", 10] call MPS_hWait; call MPS_hIdle;
private _t1 = time;
private _seen = [{"_t3" in toLowerANSI vest MPX_pat4}, 12] call MPS_wait;
private _dt = time - _t1;
sleep 6;
["T1 triage tape (actor)", _seen && {_dt < 7}, format ["triage set by B to %1; vest %2 -> %3 after %4 s (other machines: HPV lines)", MPH_t1, _v0, vest _pat4, _dt toFixed 1]] call MPS_case;
[_pat4, "T1: Immediate tape", [_pat4]] call MPS_lookG;
MPS_g6 = {
    params ["_tag"];
    private _pro = MPX_pat4 getVariable ["ACME_eq_pro", objNull];
    private _gen = (MPX_pat4 call MPS_treatable) select {!("Tempus" in _x)};
    private _s = format ["state %1 vest %2 on %3 (%4), Pro on %5 sensors %6, IV %7, menu actions %8, anim %9", MPX_pat4 getVariable ["ACME_hpmk_state", ""], vest MPX_pat4,
        typeOf attachedTo MPX_pat4, typeOf attachedTo attachedTo MPX_pat4, typeOf attachedTo _pro, _pro getVariable ["acme_tempus_sensors", []],
        ((MPX_pat4 getVariable ["ACM_circulation_IV_Placement", []]) param [2, []]) param [0, -1], count _gen, toLowerANSI animationState MPX_pat4] + format [", vest %1", vest MPX_pat4];
    (format ["G6|%1|%2", _tag, _s]) call MPS_log;
    [(MPX_pat4 getVariable ["ACME_hpmk_state", ""]) == "wrapped" && {"_t3" in toLowerANSI vest MPX_pat4} && {!isNull _pro} && {({_x} count (_pro getVariable ["acme_tempus_sensors", []])) >= 3} && {count _gen > 5}, _s]
};
private _g6 = [];
_g6 pushBack (["ground"] call MPS_g6);
[_pat4, "G6: ground, leads, IV, HPMK", [_pat4]] call MPS_lookG;
// SKED
private _sk4 = ["ACME_SKED_Open", (getPosATL _pat4) vectorAdd [0, 2.4, -(getPosATL _pat4 select 2)], 0] call MPS_mk;
sleep 2;
["G6sked", [_pat4, _sk4, MPX_pat4 getVariable ["ACME_eq_pro", objNull]]] call MPS_set;
[_pat4] call MPS_side; sleep 0.5;
[player, _sk4, _pat4] call acme_sked_fnc_strapNearest;
[{typeOf (MPX_pat4 getVariable ["acme_sked_litter", objNull]) == "ACME_SKED_Wrapped"}, 25] call MPS_wait;
sleep 6;
_g6 pushBack (["sked"] call MPS_g6);
private _s4 = [_pat4, objNull] call MPS_litterOf;
[_s4, "G6: on the SKED", [_pat4]] call MPS_lookG;
// Talon (transfer)
private _t4 = ["ACME_Talon_Open", (getPosATL _s4) vectorAdd [2.2, 0, -((getPosATL _s4) select 2)], getDir _s4] call MPS_mk;
sleep 2;
["G6xfer", [_pat4, _s4, _t4, MPX_pat4 getVariable ["ACME_eq_pro", objNull]]] call MPS_set;
[player, "transfer_litter", _s4, _t4, _pat4] call acme_sked_fnc_request;
[{typeOf (MPX_pat4 getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}, 25] call MPS_wait;
sleep 6;
_g6 pushBack (["talon"] call MPS_g6);
private _o4 = [_pat4, objNull] call MPS_litterOf;
[_o4, "G6: on the Talon", [_pat4]] call MPS_lookG;
// carrier: dock, wheel 30 m
private _c4 = ["ACME_WheeledLitterCarrier", (getPosATL _o4) vectorAdd [2.4, 0, -((getPosATL _o4) select 2)], getDir _o4] call MPS_mk;
sleep 3;
[(getPosATL _o4) vectorAdd [0.9, -1.4, 0], 45] call MPS_place; sleep 0.5;
MPS_dockC = _c4;
[{[player, "cartMount", MPS_dockC] call acme_sked_fnc_carrierCan}, 30] call MPS_wait;
["G6dock", [_c4, _o4, _pat4, MPX_pat4 getVariable ["ACME_eq_pro", objNull]]] call MPS_set;
[player, "cartMount", _c4] call acme_sked_fnc_request;
[{typeOf ([MPX_pat4 getVariable ["acme_sked_litter", objNull]] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"}, 15] call MPS_wait;
sleep 4;
private _ca = _c4 modelToWorldVisualWorld [0, -1.07, 0]; private _cb = getDir _c4 + 180;
[_ca vectorAdd [0.6 * sin _cb, 0.6 * cos _cb, 0], _cb] call MPS_place; sleep 1;
[player, "cartPull", _c4] call acme_sked_fnc_request;
sleep 3;
["G6wheel", [["turn", 180, 90], ["walk", 15], ["turn", 90, 40], ["walk", 15], ["hold", 1]], [_c4, [_pat4, objNull] call MPS_litterOf, _pat4, MPX_pat4 getVariable ["ACME_eq_pro", objNull]]] call MPS_walk;
[player, "cartPark", _c4] call acme_sked_fnc_request;
sleep 4;
_g6 pushBack (["carrier"] call MPS_g6);
[_c4, "G6: on the carrier after 30 m", [_pat4]] call MPS_lookG;
// vehicle: load and unload (ACE Load Patient from the carrier is not offered: lift the Talon off, then load the casualty)
private _veh = ["B_Truck_01_medical_F", (getPosATL _c4) vectorAdd [6, 0, -((getPosATL _c4) select 2)], getDir _c4] call MPS_mk;
sleep 3;
["G6veh", [_pat4, _veh, MPX_pat4 getVariable ["ACME_eq_pro", objNull]]] call MPS_set;
[player, _pat4, _veh] call ace_medical_treatment_fnc_loadUnit;
private _in = [{!isNull objectParent MPX_pat4}, 15] call MPS_wait;
sleep 6;
private _vehTxt = format ["in vehicle %1 (%2), stowed %3", _in, typeOf objectParent _pat4, _pat4 getVariable ["acme_sked_stowed", false]];
(format ["G6|vehicle|%1", _vehTxt]) call MPS_log;
["G6unload", [_pat4, _veh, MPX_pat4 getVariable ["ACME_eq_pro", objNull]]] call MPS_set;
[player, _pat4] call ace_medical_treatment_fnc_unloadUnit;
private _out = [{isNull objectParent MPX_pat4}, 15] call MPS_wait;
sleep 8;
_g6 pushBack (["unloaded"] call MPS_g6);
(format ["G6|pro after unload: on %1 dist %2 pat %3 mount %4 stowed %5", typeOf attachedTo (MPX_pat4 getVariable ["ACME_eq_pro", objNull]), (MPX_pat4 getVariable ["ACME_eq_pro", objNull]) distance MPX_pat4, MPX_pat4, (MPX_pat4 getVariable ["ACME_eq_pro", objNull]) getVariable ["ACME_eq_litterMount", objNull], MPX_pat4 getVariable ["acme_sked_stowed", false]]) call MPS_log;
[_pat4, "G6: unloaded from the vehicle", [_pat4]] call MPS_lookG;
{["G6 " + (["ground", "SKED", "Talon", "carrier 30 m", "vehicle out"] select _forEachIndex), _x select 0, _x select 1] call MPS_case} forEach _g6;
["G6 vehicle", _in && _out, _vehTxt + format [", out %1, on %2", _out, typeOf attachedTo _pat4]] call MPS_case;
["deleteVehicle (_this select 0)", [_veh]] call MPS_srv;

// ======== G7: the second player drops out mid-carry (Talon by both ends), then while he wheels a carrier ========
private _t7 = time; private _was = MPX_helperIn;
// he wheels casualty 4's carrier, and drops out
["cart", _c4] call MPS_cmd;
sleep 12;
_was = MPX_helperIn;
["G7cart", [_c4, [_pat4, objNull] call MPS_litterOf, _pat4]] call MPS_set;
"JIPGO" call MPS_log;
_t7 = time;
waitUntil {sleep 0.5; !(MPX_helperIn isEqualTo _was) || {time - _t7 > 2400}};
sleep 5;
["", objNull] call MPS_cmd;
sleep 3;
private _o4b = [_pat4, objNull] call MPS_litterOf;
[_c4] call {params ["_c"]; private _at = _c modelToWorldVisualWorld [0, -1.07, 0]; private _back = getDir _c + 180; [_at vectorAdd [0.6 * sin _back, 0.6 * cos _back, 0], _back] call MPS_place};
sleep 1;
private _canC = [player, "cartPull", _c4] call acme_sked_fnc_carrierCan;
["G7 wheeler drops out", ((getPosATL _c4) select 2) < 0.2 && {_canC} && {isNull (_c4 getVariable ["acme_drag_by", objNull])},
    format ["Talon on %1, carrier ATL %2, can wheel it %3, drag left on the carrier %4", typeOf attachedTo _o4b, ((getPosATL _c4) select 2) toFixed 2, _canC, _c4 getVariable ["acme_drag_by", objNull]]] call MPS_case;
[_c4, "G7: carrier after the wheeler left", [_pat4]] call MPS_lookG;

// ======== M4: a prepped (not wrapped) casualty on a Talon: the HPMK hood shows no blue (stills from all 3 machines) ========
[_pat3] call MPS_side; sleep 0.5;
if ((_pat3 getVariable ["ACME_hpmk_state", ""]) == "wrapped") then {[_pat3, "body", "ACME_UnwrapHPMK"] call MPS_treat; sleep 2;};
private _tm = ["ACME_Talon_Open", (getPosATL _pat3) vectorAdd [0, 1.4, -(getPosATL _pat3 select 2)], 0] call MPS_mk;
sleep 2;
[_pat3] call MPS_side; sleep 0.5;
[player, _tm, _pat3] call acme_sked_fnc_strapNearest;
[{typeOf (MPX_pat3 getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}, 25] call MPS_wait;
sleep 5;
private _om = [_pat3, objNull] call MPS_litterOf;
(format ["M4 state %1 vest %2 on %3, litter textures %4", _pat3 getVariable ["ACME_hpmk_state", ""], vest _pat3, typeOf _om, getObjectTextures _om]) call MPS_log;
[_om, [0.2, 1.9, 1.5], [0, 0.9, 0.3], "M4: prepped on a Talon, hood end", [_pat3]] call MPS_lookAt; sleep 3;
[_om, [1.6, 0.2, 1.4], [0, 0.3, 0.2], "M4: prepped on a Talon, side", [_pat3]] call MPS_lookAt; sleep 3;
["M4 hood not blue", "INFO", "judged from the M4 stills"] call MPS_case;

// ======== G7a: the second player drops out mid-carry (Talon by both ends) ========
// (G7a runs last, on casualty 3's Talon from M4, on the ground)
private _o1 = _om; private _pat = _pat3;
private _hp = [_o1, "head"] call acme_sked_fnc_menuPos;
private _sg = [-1, 1] select ((_hp select 1) > 0);
[_o1 modelToWorldVisual [_hp select 0, (_hp select 1) + 0.6 * _sg, 0], getDir _o1 + ([180, 0] select (_sg > 0)) + 180] call MPS_place; sleep 0.5;
["G7lift", [_o1, _pat, MPX_helperIn select 0]] call MPS_set;
[player, "talonPickup", _o1] call acme_sked_fnc_request; sleep 3;
["rear", _o1] call MPS_cmd;
private _rr = [{!isNull ((MPX_pat3 getVariable ["acme_sked_litter", objNull]) getVariable ["acme_carry_rear", objNull])}, 15] call MPS_wait;
["G7", [["turn", 180, 90], ["walk", 4]], [_o1, _pat]] call MPS_walk;
_was = MPX_helperIn;
["G7drop", [_o1, _pat]] call MPS_set;
"JIPGO" call MPS_log;
// (he is gone; the litter, now held by the head end alone, must come down or stay usable)
_t7 = time;
waitUntil {sleep 0.5; isNull ((MPX_pat3 getVariable ["acme_sked_litter", objNull]) getVariable ["acme_carry_rear", objNull]) || {time - _t7 > 60}};
private _gone = time - _t7;
sleep 2;
[player, true] call acme_sked_fnc_dragStop;
sleep 4;
_o1 = [_pat, _o1] call MPS_litterOf;
private _can = [player, _o1] call acme_sked_fnc_dragCan;
["G7 bearer drops out", _rr && {((getPosATL _o1) select 2) < 0.35} && {(attachedTo _pat) isEqualTo _o1} && {_can},
    format ["rear joined %1, foot end freed %2 s after he left, litter ATL %3 on '%4', casualty on %5, can drag again %6", _rr, _gone toFixed 1, ((getPosATL _o1) select 2) toFixed 2, typeOf attachedTo _o1, typeOf attachedTo _pat, _can]] call MPS_case;
waitUntil {sleep 0.5; !(MPX_helperIn isEqualTo _was) || {time - _t7 > 120}};
sleep 5;

["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
