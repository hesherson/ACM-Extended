// Client helpers: asking other machines, standing somewhere, the kit, and the checks after an interruption.
MIS_wait = {
    params ["_cond", "_max", ["_arg", []]];
    private _t = time; private _ok = false;
    waitUntil {sleep 0.1; _ok = _arg call _cond; _ok || {time - _t > _max}};
    _ok
};
// ---- ask another machine: [function name, arguments, seconds] call MIS_srv ----
MIS_askN = 0;
MIS_send = {
    params ["_to", "_fn", "_args"];
    MIS_askN = MIS_askN + 1;
    private _r = format ["MIS_r_%1_%2_%3", MIS_role, clientOwner, MIS_askN];
    missionNamespace setVariable [_r, nil];
    ["MIS_ask", [_fn, _args, _r, clientOwner], _to] call CBA_fnc_ownerEvent;
    _r
};
MIS_get = {
    params ["_r", ["_max", 15]];
    [{!isNil {missionNamespace getVariable (_this select 0)}}, _max, [_r]] call MIS_wait;
    if (isNil {missionNamespace getVariable _r}) exitWith {"no answer"};
    private _v = missionNamespace getVariable _r;
    missionNamespace setVariable [_r, nil];
    _v select 0
};
MIS_srv = {params ["_fn", ["_args", []], ["_max", 15]]; [[2, _fn, _args] call MIS_send, _max] call MIS_get};
MIS_ownerOf = {params ["_role"]; missionNamespace getVariable ["MIS_own_" + _role, -1]};
MIS_on = {params ["_role", "_fn", ["_args", []], ["_max", 20]]; [[[_role] call MIS_ownerOf, _fn, _args] call MIS_send, _max] call MIS_get};
// the machines that must answer a probe
MIS_roles = {["server"] + (["actor", "helper", "watch"] select {private _r = _x; private _o = [_r] call MIS_ownerOf; _o > 0 && {_o in (allPlayers apply {_x getVariable ["MIS_owner", -2]})}})};

// ---- standing ----
MIS_place = {
    params ["_atl", "_dir"];
    player setDir _dir; player setPosATL [_atl select 0, _atl select 1, 0]; player setVelocity [0, 0, 0];
};
// Stand some metres out from a point, seen from the middle of the thing, and face it.
// MIS_turn: in a race the three players stand turned around the point, not in each other.
MIS_turn = 0;
MIS_outside = {
    params ["_mid", "_point", "_d"];
    private _dir = (_mid getDir _point) + MIS_turn;
    private _p = _point getPos [_d, _dir];
    [_p, _dir + 180] call MIS_place;
};
MIS_axis = {
    params ["_p"];
    private _h = _p modelToWorldVisual (_p selectionPosition "head"); private _v = _p modelToWorldVisual (_p selectionPosition "pelvis");
    private _a = _h vectorDiff _v; _a set [2, 0];
    if (vectorMagnitude _a < 0.05) then {_a = [0, 1, 0]};
    [vectorNormalized _a, _h, _v]
};
MIS_atHead = {params ["_p", ["_d", 0.9]]; ([_p] call MIS_axis) params ["_a", "_h", "_v"]; [_v, _h, _d] call MIS_outside};
MIS_atSide = {
    params ["_p", ["_d", 1.1], ["_s", 1]];
    ([_p] call MIS_axis) params ["_a", "_h", "_v"];
    private _m = (_h vectorAdd _v) vectorMultiply 0.5;
    private _o = _m vectorAdd ([(_a select 1) * _s, -(_a select 0) * _s, 0] vectorMultiply _d) vectorAdd (_a vectorMultiply (MIS_turn / 80));
    [_o, _o getDir _m] call MIS_place;
};
MIS_handleMid = {
    params ["_l", "_i", "_j"];
    private _h = (getArray (configOf _l >> "acmeLitterHandles")) apply {_l selectionPosition [_x, "Memory"]};
    _l modelToWorldVisual (((_h select _i) vectorAdd (_h select _j)) vectorMultiply 0.5)
};
MIS_walk = {
    // walk ahead with the game's own animation; gives back how far he came
    params ["_sec"];
    private _from = getPosASL player; private _t = time; private _next = 0;
    waitUntil {if (time > _next) then {player playActionNow "WalkF"; _next = time + 0.4}; sleep 0.05; time - _t > _sec};
    player playActionNow "Stop";
    _from distance2D (getPosASL player)
};

// ---- kit ----
MIS_kit = {
    removeAllWeapons player; removeBackpack player; removeVest player;
    player addVest "V_PlateCarrier1_rgr"; player addBackpack "B_Carryall_khk";
    player addMagazines ["30Rnd_65x39_caseless_mag", 3]; player addWeapon "arifle_MX_F";
    player addMagazines ["16Rnd_9x21_Mag", 2]; player addWeapon "hgun_P07_F";
    MIS_noItem = [];
    {
        _x params ["_item", "_n"];
        for "_i" from 1 to _n do {
            if (isClass (configFile >> "CfgMagazines" >> _item)) then {backpackContainer player addMagazineCargoGlobal [_item, 1]} else {player addItemToBackpack _item};
        };
        if (!(_item in (items player + magazines player))) then {MIS_noItem pushBack _item};
    } forEach [
        ["ACME_DragStraps", 1], ["ACME_PocketBVM", 1], ["ACME_ChestSeal", 2], ["ACME_SuctionBag", 1], ["ACME_Laryngoscope", 1], ["ACME_ETTube", 1],
        ["ACME_ThoracostomyKit", 1], ["ACME_IGel", 1], ["ACME_NRBMask", 1], ["ACME_OxygenTank_255", 1], ["ACME_Ventilator", 1], ["ACME_IV_16g", 2], ["ACE_fieldDressing", 4]
    ];
    player selectWeapon "arifle_MX_F";
    sleep 1;
    MIS_loadout = getUnitLoadout player;
};
// everything a unit carries: class -> how many
MIS_inv = {
    params ["_u", ["_ground", []]];
    private _all = [uniform _u, vest _u, backpack _u, headgear _u, primaryWeapon _u, secondaryWeapon _u, handgunWeapon _u, binocular _u]
        + (items _u) + (assignedItems _u) + (magazines _u) + (primaryWeaponMagazine _u) + (handgunMagazine _u);
    {
        _all append (weaponCargo _x + itemCargo _x + magazineCargo _x + backpackCargo _x);
        // (a dead man's rifle lies there with its magazine in it: magazineCargo does not list that one)
        {{if (_x isEqualType [] && {count _x == 2} && {(_x select 0) isEqualType ""}) then {_all pushBack (_x select 0)}} forEach _x} forEach (weaponsItemsCargo _x);
    } forEach _ground;
    private _n = createHashMap;
    {
        private _k = toLowerANSI _x;
        // (the same bag, folded or opened)
        if ((_k find "_stored") == (count _k) - 7 && {count _k > 7}) then {_k = _k select [0, (count _k) - 7]};
        if (_k != "") then {_n set [_k, (_n getOrDefault [_k, 0]) + 1]};
    } forEach _all;
    _n
};
MIS_invDiff = {
    // [what is missing, what is new]
    params ["_was", "_now"];
    private _less = []; private _more = [];
    {private _d = (_now getOrDefault [_x, 0]) - (_was get _x); if (_d < 0) then {_less pushBack [_x, -_d]}; if (_d > 0) then {_more pushBack [_x, _d]}} forEach (keys _was);
    {if !(_x in _was) then {_more pushBack [_x, _now get _x]}} forEach (keys _now);
    [_less, _more]
};

// ---- back to a normal player, whatever happened ----
MIS_getOut = {
    if (isNull objectParent player) exitWith {};
    private _v = objectParent player;
    player action ["GetOut", _v];
    [{isNull objectParent player}, 4] call MIS_wait;
    if (!isNull objectParent player) then {moveOut player};
    unassignVehicle player;
    [{isNull objectParent player}, 2] call MIS_wait;
};
MIS_wake = {
    if !(player getVariable ["ACE_isUnconscious", false]) exitWith {};
    // (through the mod's own way, past the knock-out's time: with the flag alone ACE's state machine stays on
    // "Unconscious" and the next knock-out does nothing)
    isNil {[player, true, "test"] call ACM_core_fnc_requestWake};
    if !([{!(player getVariable ["ACE_isUnconscious", false])}, 4] call MIS_wait) then {
        {if (([_x, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState) == "Unconscious") then {[_x, ace_medical_STATE_MACHINE, "Unconscious", "Injured", {[_this, false] call ace_medical_status_fnc_setUnconsciousState}, "test"] call CBA_statemachine_fnc_manualTransition} else {[_x, false] call ace_medical_status_fnc_setUnconsciousState}} forEach [player];
        [{!(player getVariable ["ACE_isUnconscious", false])}, 4] call MIS_wait;
    };
    sleep 0.6;
    // (what his own right click does while he lies there awake)
    if (player getVariable ["ACM_core_Lying_State", false]) then {[player] call ACM_core_fnc_getUp};
    [{!(player getVariable ["ACM_core_Lying_State", false]) && {isAwake player}}, 6] call MIS_wait;
    sleep 1;
};
MIS_normal = {
    params [["_spot", []]];
    if (!alive player) then {[{alive player && {!isNull player}}, 20] call MIS_wait; sleep 0.5; [_spot] call MIS_reborn};
    if (!isNull findDisplay 602) then {(findDisplay 602) closeDisplay 2};
    call MIS_getOut;
    call MIS_wake;
    // (still prone from the cell before: he would only crawl)
    if (stance player == "PRONE") then {player playActionNow "PlayerStand"; [{stance player != "PRONE"}, 4] call MIS_wait};
    if (player getVariable ["ace_captives_isHandcuffed", false]) then {
        ["ace_captives_setHandcuffed", [player, false, player], [player]] call CBA_fnc_targetEvent;
        [{!(player getVariable ["ace_captives_isHandcuffed", false])}, 4] call MIS_wait;
        sleep 1;
    };
};
MIS_reborn = {
    params [["_spot", []]];
    player allowDamage false;
    player setVariable ["ace_medical_medicClass", 2, true];
    player setVariable ["MIS_owner", clientOwner, true];
    if (_spot isNotEqualTo []) then {[_spot vectorAdd [3.5, -3, 0], 0] call MIS_place};
    sleep 0.5;
};

// ---- the checks after an interruption ----
MIS_probeN = 0;
MIS_probe = {
    // ask every machine; gives back [[role, new marks, places, casualty, usable], ...] and the things looked at
    params ["_c", ["_use", ""]];
    private _look = ["MISS_look", [_c get "spot", _c get "first"], 6] call MIS_srv;
    if !(_look isEqualType []) then {_look = []};
    private _need = count (call MIS_roles);
    MIS_probeN = MIS_probeN + 1;
    private _r = format ["%1_%2", MIS_role, MIS_probeN];
    MIS_answers set [_r, []];
    ["MIS_probe", [_c get "key", _r, clientOwner, _c get "unit", _look, _c get "cas", _c get "spot", _use, _c getOrDefault ["by", objNull]]] call CBA_fnc_globalEvent;
    [{count (MIS_answers get (_this select 0)) >= (_this select 1)}, 5, [_r, _need]] call MIS_wait;
    private _a = MIS_answers get _r;
    MIS_answers deleteAt _r;
    [_a, _look, _need]
};
MIS_tell = {
    // the marks of every machine in short: "server: ..; helper: .."
    params ["_a", "_pick"];
    private _parts = [];
    {
        private _role = _x select 0; private _d = _x select 1; private _m = [];
        {_m append (_d select _x)} forEach _pick;
        if (_m isNotEqualTo []) then {_parts pushBack (_role + ": " + (_m joinString ", "))};
    } forEach _a;
    _parts joinString "; "
};
// can he move, use his weapon and act again
MIS_playerOk = {
    private _bad = [];
    if (!alive player) exitWith {[false, "dead"]};
    if (dialog) then {_bad pushBack "a dialog is still open"};
    if (!isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])) then {_bad pushBack "a progress bar is still up"};
    if (missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]) then {_bad pushBack "a continuous action still runs"};
    if ((missionNamespace getVariable ["ACM_circulation_CPR_LocalSession", []]) isNotEqualTo []) then {_bad pushBack "CPR session still open here"};
    if ((missionNamespace getVariable ["ACM_breathing_BVM_LocalSession", []]) isNotEqualTo []) then {_bad pushBack "BVM session still open here"};
    if (!isNull (uiNamespace getVariable ["ACME_HangInputMedic", objNull])) then {_bad pushBack "keys still blocked by the raised bag"};
    if (uiNamespace getVariable ["ACME_minigame_open", false]) then {_bad pushBack "a minigame is still marked open"};
    if (player getVariable ["ACM_core_Lying_State", false]) then {_bad pushBack "still marked as lying"};
    if !([player, objNull, []] call ace_common_fnc_canInteractWith) then {_bad pushBack "cannot interact with anything"};
    private _w = primaryWeapon player;
    if (_w == "") then {_bad pushBack "his rifle is gone"} else {
        player selectWeapon _w;
        if !([{currentWeapon player == _this select 0}, 3, [_w]] call MIS_wait) then {_bad pushBack ("cannot take his rifle in hand, has " + currentWeapon player)};
    };
    private _was = animationState player; private _far = [2.2] call MIS_walk;
    // (a move that still runs, as his rifle comes up after a raised bag, can take the whole of that time: he is asked once more,
    // and only one who does not walk then either is held fast)
    if (_far < 0.4) then {
        private _first = _far; private _then = animationState player; _far = [2.2] call MIS_walk;
        ["INFO", "slow to walk", format ["%1 m in 2.2 s, then %2 m; %3, %4, %5; gesture %6", _first toFixed 2, _far toFixed 2, _was, _then, animationState player, gestureState player]] call MIS_say;
    };
    if (_far < 0.4) then {_bad pushBack format ["cannot walk (%1 m in 2.2 s, asked twice)", _far toFixed 2]};
    [_bad isEqualTo [], [_bad joinString ", ", format ["walked %1 m, weapon %2", _far toFixed 1, currentWeapon player]] select (_bad isEqualTo [])]
};
// The things' places: on the ground (or on its carrier), upright, near the spot, the same on every machine.
MIS_places = {
    params ["_a", "_look", "_wet"];
    private _bad = []; private _txt = [];
    private _srv = _a param [_a findIf {(_x select 0) == "server"}, []];
    {
        private _role = _x select 0;
        {
            private _i = _forEachIndex; private _kind = typeOf (_look select _i);
            if (_x isEqualTo []) then {_bad pushBack (_role + ": " + _kind + " is gone")} else {
                _x params ["_z", "_d", "_up", "_p"];
                private _high = if (!isNull attachedTo (_look select _i)) then {1.4} else {0.3};      // (a Talon let go in the air hung 0.5 m up)
                if (!_wet && {_z < -0.35 || {_z > _high}}) then {_bad pushBack format ["%1: %2 at height %3", _role, _kind, _z toFixed 2]};
                if (_d > ([17, 32] select _wet)) then {_bad pushBack format ["%1: %2 %3 m away", _role, _kind, _d toFixed 0]};
                if (!_wet && {_up < 0.85}) then {_bad pushBack format ["%1: %2 tipped over (%3)", _role, _kind, _up toFixed 2]};
                // (a wheeled carrier that nobody holds stands on its wheels and legs, level on this flat ground: 1.5 degrees, 2.5 cm)
                if (!_wet && {_kind == "ACME_WheeledLitterCarrier"} && {isNull attachedTo (_look select _i)} && {_up < 0.99966 || {abs _z > 0.025}}) then {
                    _bad pushBack format ["%1: %2 stands tilted by %3 degrees, %4 m up", _role, _kind, (acos (_up min 1)) toFixed 1, _z toFixed 3];
                };
                private _s = if (_srv isEqualTo []) then {[]} else {(_srv select 2) param [_i, []]};
                if (_s isNotEqualTo [] && {!_wet} && {(_s select 3) distance _p > 0.6}) then {_bad pushBack format ["%1: %2 is %3 m from where the server has it", _role, _kind, ((_s select 3) distance _p) toFixed 2]};
                if (_role == "server") then {_txt pushBack format ["%1 z %2", _kind, _z toFixed 2]};
            };
        } forEach (_x select 2);
    } forEach _a;
    [_bad, _txt]
};
MIS_casPlace = {
    params ["_a", "_wet", ["_inVeh", false]];
    private _bad = []; private _txt = "";
    {
        _x params ["_role", "", "", "_m"];
        if (_m isEqualTo []) then {_bad pushBack (_role + ": casualty is gone")} else {
            _m params ["_alive", "_z", "_d", "_on", "_veh", "_p", "_hid", "_lit"];
            if (_role == "server") then {_txt = format ["casualty z %1 on '%2' litter '%3' in '%4'", _z toFixed 2, _on, _lit, _veh]};
            if (_hid && {!_inVeh}) then {_bad pushBack (_role + ": casualty hidden")};
            if (!_inVeh && {_veh != ""}) then {_bad pushBack (_role + ": casualty in " + _veh)};
            if (_veh == "" && {!_wet} && {_z < -0.5 || {_z > 1.7}}) then {_bad pushBack format ["%1: casualty at height %2", _role, _z toFixed 2]};
            // (in the water cells he may have been taken along on purpose; a litter left out there is found by MIS_places)
            if (!_wet && {_d > 17}) then {_bad pushBack format ["%1: casualty %2 m away", _role, _d toFixed 0]};
        };
    } forEach _a;
    [_bad, _txt]
};
