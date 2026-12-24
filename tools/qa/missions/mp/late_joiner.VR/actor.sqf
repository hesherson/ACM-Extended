// ======== B443b probe: is a casualty on a SKED or a Talon drawn for every player? (B443 probe: a player who was
// still loading when the casualty was strapped never saw him, on the SKED, the Talon, the docked Talon, in the HPMK)
// Players: the actor (does everything), the observer (in before anything is done), the helper (in before, then out
// at JIPGO and back in: join in progress). Casualty 1 is strapped and moved with all three in; casualty 2 is strapped
// while the helper is out. Each look: every player present takes a still from the same place and logs VIS lines. ====
call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join actor" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3996, 3996, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_actor = player; publicVariable "MPX_actor";
waitUntil {sleep 0.5; !isNil "MPX_pat" && {!isNil "MPX_pat2"} && {!isNil "MPX_pat3"}};
// (everyone in first: the observer and the helper are wholly loaded before anything is done)
private _t = time;
waitUntil {sleep 0.5; (!isNil "MPX_watchIn" && {!isNil "MPX_helperIn"}) || {time - _t > 150}};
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
// everyone looks at _obj from _from to _to (both in _obj's axes), and reports on both casualties
MPS_lookAt = {
    params ["_obj", "_from", "_to", "_cap"];
    MPS_lookN = MPS_lookN + 1;
    MPS_look = [MPS_lookN, _obj modelToWorldVisualWorld _from, _obj modelToWorldVisualWorld _to, _cap, [MPX_pat, MPX_pat2, MPX_pat3]];
    publicVariable "MPS_look";
    (format ["LOOK|%1|%2", MPS_lookN, _cap]) call MPS_log;
    sleep 3;
};
// ======== B443c: three casualties, each strapped to a Talon, docked on a carrier of its own and wrapped; the helper
// leaves and joins again; each is then drawn anew in another way (server: MPX_fixDo) and the helper's view measured ========
private _side = [1.6, -1.2, 1.3];
private _mid = [0, 0, 0.2];
{player addItem _x} forEach ["ACME_HPMK", "ACME_HPMK", "ACME_HPMK", "ACME_HPMK", "ACME_HPMK", "ACME_HPMK"];
MPX_docked = [];
{
    private _pat = _x;
    private _at = getPosATL _pat;
    private _tp = _at vectorAdd [0, 2.2, 0]; _tp set [2, 0];
    private _cp = _at vectorAdd [2.4, 2.2, 0]; _cp set [2, 0];
    private _t1 = createVehicle ["ACME_Talon_Open", _tp, [], 0, "CAN_COLLIDE"]; _t1 setDir 0; _t1 setPosATL _tp;
    private _c1 = createVehicle ["ACME_WheeledLitterCarrier", _cp, [], 0, "CAN_COLLIDE"]; _c1 setDir 0; _c1 setPosATL _cp;
    sleep 3;
    [_at vectorAdd [1.6, 1.1, 0], 270] call MPS_place; sleep 0.5;
    [player, "strap", _pat, _t1] call acme_sked_fnc_request;
    sleep 12;
    private _occ = _pat getVariable ["acme_sked_litter", objNull];
    if (isNull _occ) then {_occ = _t1};
    // ("Mount Talon on carrier" wants the two within 2.5 m of each other and him within 3.5 m of both)
    [(getPosATL _occ) vectorAdd [1.2, -1.6, 0], 0] call MPS_place; sleep 0.5;
    MPX_cart = _c1;
    private _ok = [{[player, "cartMount", MPX_cart] call acme_sked_fnc_carrierCan}, 40] call MPS_wait;
    [player, "cartMount", _c1] call acme_sked_fnc_request; sleep 6;
    _occ = _pat getVariable ["acme_sked_litter", _occ];
    [(getPosATL _occ) vectorAdd [1.3, 0, 0], 270] call MPS_place; sleep 1;
    [player, _pat] call ACME_fnc_hpmkPrep;
    [{(_pat getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 10] call MPS_wait;
    [player, _pat] call ACME_fnc_hpmkWrap;
    private _w = [{(_pat getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 10] call MPS_wait;
    (format ["docked %1: strapped on %2, mounted %3 on %4, wrapped %5", name _pat, typeOf _occ, _ok, typeOf attachedTo _occ, _w]) call MPS_log;
    MPX_docked pushBack _occ;
} forEach [MPX_pat, MPX_pat2, MPX_pat3];
[[4010, 3990, 0], 0] call MPS_place; sleep 2;
{[_x, _side, _mid, format ["P%1 docked wrapped (all in)", _forEachIndex + 1]] call MPS_lookAt;} forEach MPX_docked;
private _was = MPX_helperJip;
["J", MPX_docked] call MPS_set;
"JIPGO" call MPS_log;
private _t = time;
waitUntil {sleep 0.5; !(MPX_helperJip isEqualTo _was) || {time - _t > 150}};
(format ["helper back: %1", !(MPX_helperJip isEqualTo _was)]) call MPS_log;
sleep 15;
{[_x, _side, _mid, format ["P%1 before the repair (helper joined in progress)", _forEachIndex + 1]] call MPS_lookAt;} forEach MPX_docked;
"FIXES" call MPS_log;
MPX_fix = ["v1", MPX_pat]; publicVariable "MPX_fix"; sleep 0.5;
MPX_fix = ["v2", MPX_pat2]; publicVariable "MPX_fix"; sleep 0.5;
MPX_fix = ["v3", MPX_pat3]; publicVariable "MPX_fix";
sleep 5;
{[_x, _side, _mid, format ["P%1 after repair v%1", _forEachIndex + 1]] call MPS_lookAt;} forEach MPX_docked;
sleep 20;
{[_x, _side, _mid, format ["P%1 after repair v%1, 30 s", _forEachIndex + 1]] call MPS_lookAt;} forEach MPX_docked;
["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
