// ======== What a player sees who joins while casualties already lie strapped, wrapped or raised ========
// Players: the actor (does everything), the observer (in before anything is done), the helper (in before, then out at
// JIPGO and back in: join in progress). Twelve unconscious casualties, one way each (below). The game starts a fall of its
// own on the joining machine for every incapacitated man, and one who is fixed on something never gets out of it there
// (until 2026-12-24 he lay under the carrier and stayed behind when the litter was moved). Each CASE compares where the
// server, the observer and the helper draw a casualty: 8 cm at most between them. ====
call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join actor" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3996, 3996, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_actor = player; publicVariable "MPX_actor";
waitUntil {sleep 0.5; !isNil "MPX_ps"};
// (everyone in first: the observer and the helper are wholly loaded before anything is done)
private _t = time;
waitUntil {sleep 0.5; (!isNil "MPX_watchIn" && {!isNil "MPX_helperIn"}) || {time - _t > 700}};
(format ["players in: watch %1 helper %2", !isNil "MPX_watchIn", !isNil "MPX_helperIn"]) call MPS_log;
sleep 5;
"start" call MPS_log;
MPS_place = {
    params ["_pos","_dir"];
    _pos = +_pos; _pos set [2, getTerrainHeightASL _pos];
    player setPosASL _pos; player setDir _dir; player setVelocity [0,0,0];
};
MPS_set = {
    params ["_name", "_objs"];
    MPS_objs = [player] + _objs; publicVariable "MPS_objs";
    MPS_phase = [_name, serverTime]; publicVariable "MPS_phase";
    ("phase|" + _name) call MPS_log;
};
MPS_wait = {params ["_cond", "_max"]; private _t = time; waitUntil {sleep 0.1; (call _cond) || {time - _t > _max}}; call _cond};
MPS_srv = {params ["_args", "_code"]; [_args, _code] remoteExecCall ["call", 2];};

MPS_lookN = 0;
MPS_all = {params ["_code", "_args"]; [_args, _code] remoteExecCall ["call", 2]};
MPS_sayN = 0;
MPS_say = {MPS_sayN = MPS_sayN + 1; MPX_say = [MPS_sayN, _this]; publicVariable "MPX_say";};
MPS_talon = {
    params ["_u"];
    private _tp = (getPosATL _u) vectorAdd [0, 2.2, 0]; _tp set [2, 0];
    private _t = createVehicle ["ACME_Talon_Open", _tp, [], 0, "CAN_COLLIDE"]; _t setDir 0; _t setPosATL _tp; _t
};
MPS_strap = {
    params ["_u", "_t"];
    [(getPosATL _u) vectorAdd [1.6, 1.1, 0], 270] call MPS_place; sleep 0.4;
    [player, "strap", _u, _t] call acme_sked_fnc_request;
    MPS_u = _u;
    [{!isNull (MPS_u getVariable ["acme_sked_litter", objNull])}, 8] call MPS_wait;
    sleep 0.6;
};
MPS_beside = {params ["_o"]; [(getPosATL _o) vectorAdd [1.3, 0, 0], 270] call MPS_place; sleep 0.7;};
MPS_cmp = {
    // one PASS or FAIL for each casualty: [tag, [[number, what, pose or ""], ...]]
    params ["_tag", "_which"];
    _tag call MPS_say;
    MPS_need = MPS_sayN;
    private _all = [{["server", "watch", "helper"] findIf {((missionNamespace getVariable ["MPX_rep_" + _x, [0, []]]) select 0) < MPS_need} == -1}, 6] call MPS_wait;
    private _srv = MPX_rep_server select 1; private _wat = MPX_rep_watch select 1; private _hel = MPX_rep_helper select 1;
    {
        _x params ["_n", "_what", ["_pose", ""]];
        private _s = _srv select (_n - 1); private _w = _wat select (_n - 1); private _h = _hel select (_n - 1);
        private _far = [_w, _h] apply {((_x select 0) distance (_s select 0)) max ((_x select 1) distance (_s select 1))};
        private _ok = _all && {selectMax _far < 0.08} && {_pose == "" || {[_s, _w, _h] findIf {(_x select 2) != _pose} == -1}};
        (format ["CASE|%1: %2|%3|off by: observer %4 m, joined player %5 m; pose %6 / %7; on %8 in %9", _tag, _what, ["FAIL", "PASS"] select _ok,
            (_far select 0) toFixed 2, (_far select 1) toFixed 2, _s select 2, _h select 2, _h select 4, _h select 5]) call MPS_log;
    } forEach _which;
};
MPX_ps params ["_u1", "_u2", "_u3", "_u4", "_u5", "_u6", "_u7", "_u8", "_u9", "_u10", "_u11", "_u12"];
{player addItem _x} forEach ["ACME_HPMK", "ACME_HPMK", "ACME_HPMK"];
private _wrap = {
    params ["_u", "_beside"];
    [_beside] call MPS_beside;
    [player, _u] call ACME_fnc_hpmkPrep; MPS_u = _u;
    [{(MPS_u getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 10] call MPS_wait;
    [player, _u] call ACME_fnc_hpmkWrap;
    [{(MPS_u getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 10] call MPS_wait;
};
// (every player of a running server joins "in progress", the first ones too: fn_joinCasualties.sqf looks for half a
// minute. The casualties are strapped after that, as they are in a real game.)
sleep 32;
private _ts = [_u1, _u2, _u3, _u4, _u5, _u6, _u8, _u11] apply {[_x] call MPS_talon};
sleep 3;
{[_x select 0, _x select 1] call MPS_strap;} forEach [[_u1, _ts select 0], [_u2, _ts select 1], [_u3, _ts select 2], [_u5, _ts select 4], [_u6, _ts select 5], [_u8, _ts select 6], [_u11, _ts select 7]];
[_u2, _u2 getVariable "acme_sked_litter"] call _wrap;
[_u7, _u7] call _wrap;
[_u9] call MPS_beside;
[player, _u9, "head", "ACME_ElevateHead"] call ace_medical_treatment_fnc_treatment; MPS_u = _u9;
private _raised = [{MPS_u getVariable ["ACME_headElevated", false]}, 12] call MPS_wait;
// one who was treated (rolled onto his back for it), and one who was strapped and unstrapped again
[_u10] call MPS_beside;
[player, _u10, "head", "CheckBreathing"] call ace_medical_treatment_fnc_treatment; sleep 8;
[_u12] call MPS_beside;
[player, _u12, "body", "RecoveryPosition"] call ace_medical_treatment_fnc_treatment; sleep 8;
[_u11 getVariable "acme_sked_litter"] call MPS_beside;
[player, "unstrap", _u11 getVariable "acme_sked_litter"] call acme_sked_fnc_request; sleep 1;
private _l8 = _u8 getVariable "acme_sked_litter";
private _cp = (getPosATL _l8) vectorAdd [2.4, 0, 0]; _cp set [2, 0];
MPX_cart = createVehicle ["ACME_WheeledLitterCarrier", _cp, [], 0, "CAN_COLLIDE"]; MPX_cart setDir 0; MPX_cart setPosATL _cp;
sleep 1;
[(getPosATL _l8) vectorAdd [1.2, -1.6, 0], 0] call MPS_place; sleep 0.5;
private _can = [{[player, "cartMount", MPX_cart] call acme_sked_fnc_carrierCan}, 20] call MPS_wait;
[player, "cartMount", MPX_cart] call acme_sked_fnc_request; sleep 5;
[{params ["_u"]; _u setDamage 1;}, [_u3]] call MPS_all;
sleep 4;
(format ["raised %1, docked %2, states %3", _raised, _can, MPX_ps apply {lifeState _x}]) call MPS_log;
private _lying = [[1, "strapped", "acme_litter_talon"], [2, "strapped and wrapped", "acme_litter_side"], [3, "died on the litter", "acme_litter_talon"], [4, "free on the ground"],
    [5, "strapped, wakes later", "acme_litter_talon"], [6, "strapped, loaded later", "acme_litter_talon"], [7, "wrapped, on the ground", "acme_litter_side"], [8, "on a wheeled carrier", "acme_litter_talon"], [9, "head raised"],
    [10, "breathing checked", "acm_lyingstate"], [11, "unstrapped before"], [12, "recovery position", "acm_recoveryposition"]];
["before", _lying] call MPS_cmp;
[[4010, 3990, 0], 0] call MPS_place;
private _was = MPX_helperJip;
"JIPGO" call MPS_log;
private _t = time;
waitUntil {sleep 0.5; !(MPX_helperJip isEqualTo _was) || {time - _t > 2400}};
(format ["helper back: %1", !(MPX_helperJip isEqualTo _was)]) call MPS_log;
// (the ones who lie free still fall there for a few seconds: they are compared at ten)
sleep 3; ["3 s after the join", _lying select {(_x select 0) in [1, 2, 3, 5, 6, 8]}] call MPS_cmp;
sleep 7; ["10 s after the join", _lying] call MPS_cmp;
// what comes after
{[_x getVariable "acme_sked_litter"] call MPS_beside; [player, "unstrap", _x getVariable "acme_sked_litter"] call acme_sked_fnc_request; sleep 0.5;} forEach [_u1, _u2];
[_u4, _ts select 3] call MPS_strap;
[{params ["_u"]; [_u, false, 0, true] call ace_medical_fnc_setUnconscious;}, [_u5]] call MPS_all;
private _l6 = _u6 getVariable "acme_sked_litter";
private _vp = (getPosATL _l6) vectorAdd [0, 5.5, 0]; _vp set [2, 0];
private _v = createVehicle ["B_Truck_01_transport_F", _vp, [], 0, "CAN_COLLIDE"]; _v setDir 0; _v setPosATL _vp; sleep 1;
[_l6] call MPS_beside;
[player, "transfer_seat", _l6, _v, _u6] call acme_sked_fnc_request;
[MPX_cart, {_this setDir (getDir _this + 70)}] remoteExecCall ["call", MPX_cart];
sleep 8;
["later", [[1, "unstrapped"], [2, "unstrapped, still wrapped", "acme_litter_side"], [4, "strapped with the new player in", "acme_litter_talon"], [5, "awake on the litter"], [6, "in the vehicle"],
    [7, "wrapped, on the ground", "acme_litter_side"], [8, "on the carrier, turned", "acme_litter_talon"], [9, "head raised"],
    [10, "breathing checked", "acm_lyingstate"], [11, "unstrapped before"], [12, "recovery position", "acm_recoveryposition"]]] call MPS_cmp;
// (his fall had been ended for the new player: in the seat he is unconscious again for ACE too, slumped, the seat locked)
(format ["CASE|later: slumped in a locked seat|%1|pose %2, %3, seat locked %4", ["FAIL", "PASS"] select (((toLowerANSI animationState _u6) find "passenger") != 0 && {_v lockedCargo (_v getCargoIndex _u6)}),
    animationState _u6, lifeState _u6, _v lockedCargo (_v getCargoIndex _u6)]) call MPS_log;
{
    MPS_lookN = MPS_lookN + 1;
    private _at = _x modelToWorldVisualWorld [0, 0, 0.2];
    MPS_look = [MPS_lookN, _at vectorAdd [1.6, -1.6, 1.4], _at, format ["casualty %1", (MPX_ps find _x) + 1], [_x]];
    publicVariable "MPS_look"; sleep 2.5;
} forEach [_u1, _u2, _u3, _u4, _u5, _u7, _u8, _u9, _u10, _u11, _u12];
["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
