// The server: makes and removes everything, does what "someone else" does, and hands out the cells.
// Everything is made here, never on a client. The clients call the MISS_ functions by name (common.sqf, MIS_ask).
MISS_group = createGroup [west, true];
MISS_civ = createGroup [west, true];
MISS_by = createHashMap;          // one bystander for each player: "the other person"
MISS_pool = [];                   // casualties already down and settled: [unit, since]
MISS_queue = [];
MISS_queueFor = "";
MISS_until = 0;
MISS_spotN = createHashMap;
MISS_litters = ["ACME_WheeledLitterCarrier", "ACME_SKED_Open", "ACME_SKED_Wrapped", "ACME_Talon_Open", "ACME_Talon_Occupied"];
MISS_wait = {params ["_cond", "_max", ["_arg", []]]; private _t = time; private _ok = false; waitUntil {sleep 0.1; _ok = _arg call _cond; _ok || {time - _t > _max}}; _ok};

// ---- casualties ----
// Down for at least 12 s before use: ACE and the mod refuse one who still falls.
MISS_newCas = {
    private _n = missionNamespace getVariable ["MISS_casN", 0]; MISS_casN = _n + 1;
    private _u = MISS_group createUnit ["B_Soldier_F", [3860 + 4 * (_n mod 10), 4060 + 4 * (floor (_n / 10) mod 12), 0], [], 0, "CAN_COLLIDE"];
    _u setPosATL [3860 + 4 * (_n mod 10), 4060 + 4 * (floor (_n / 10) mod 12), 0];
    _u allowDamage false; _u disableAI "ALL";
    removeAllWeapons _u; removeVest _u; removeBackpack _u; removeHeadgear _u;
    [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious;
    [_u, 0.35, "leftleg", "stab"] call ace_medical_fnc_addDamageToUnit;
    MISS_pool pushBack [_u, time];
};
MISS_ready = {params ["_x0"]; _x0 params ["_u", "_since"]; time - _since > 12 && {alive _u} && {isAwake _u} && {_u getVariable ["ACE_isUnconscious", false]}};
MISS_cas = {
    // a settled casualty laid at a place
    params ["_atl", ["_dir", 0]];
    [{(MISS_pool findIf {[_x] call MISS_ready}) >= 0}, 30] call MISS_wait;
    // (three players' requests run side by side: taking one out of the pool must not be interrupted, isNil does that)
    private _u = objNull;
    isNil {
        private _i = MISS_pool findIf {[_x] call MISS_ready};
        if (_i >= 0) then {_u = (MISS_pool deleteAt _i) select 0};
    };
    if (isNull _u) exitWith {objNull};
    _u setDir _dir; _u setPosATL _atl;
    _u
};
[] spawn {
    // eight ready at the start, then as many as are used
    while {true} do {
        isNil {MISS_pool = MISS_pool select {!isNull (_x select 0) && {alive (_x select 0)}}};
        if (count MISS_pool < 8 && {missionNamespace getVariable ["MISS_poolOn", true]}) then {call MISS_newCas; sleep 0.6} else {sleep 1};
    };
};

// ---- the other person ----
MISS_bystander = {
    params ["_role"];
    private _b = MISS_by getOrDefault [_role, objNull];
    if (isNull _b || {!alive _b}) then {
        _b = MISS_civ createUnit ["B_Soldier_F", [3930, 4080, 0], [], 0, "CAN_COLLIDE"];
        _b allowDamage false; _b disableAI "ALL"; _b setVariable ["ace_medical_medicClass", 2, true];
        removeAllWeapons _b; _b addBackpackGlobal "B_Carryall_khk";
        {(backpackContainer _b) addItemCargoGlobal [_x, 1]} forEach ["ACME_DragStraps", "ACME_PocketBVM", "ACME_ChestSeal"];
        MISS_by set [_role, _b];
    };
    _b
};

// ---- making and removing ----
MISS_make = {
    params ["_cls", "_atl", "_dir"];
    private _o = createVehicle [_cls, _atl, [], 0, "CAN_COLLIDE"];
    _o setDir _dir; _o setPosATL _atl;
    if (_o isKindOf "AllVehicles") then {_o allowDamage false; _o setFuel 0; clearItemCargoGlobal _o; clearWeaponCargoGlobal _o; clearMagazineCargoGlobal _o; clearBackpackCargoGlobal _o};
    _o
};
MISS_del = {params ["_o"]; if (!isNull _o) then {{moveOut _x} forEach (crew _o); {if (!(_x isKindOf "CAManBase")) then {deleteVehicle _x} else {detach _x}} forEach (attachedObjects _o); deleteVehicle _o}; true};
MISS_shift = {
    // a casualty is taken some metres away, as by a drag or a vehicle
    params ["_p", "_m"];
    private _q = _p getPos [_m, 90]; _p setPosATL [_q select 0, _q select 1, 0];
    true
};
MISS_bare = {
    // nothing that props him up when his head is raised
    params ["_p"];
    removeVest _p; removeBackpackGlobal _p;
    true
};
MISS_seat = {
    // an unconscious casualty into a seat, as ACE's own loading leaves him there
    params ["_p", "_v"];
    _p moveInCargo _v;
    private _t = time; waitUntil {sleep 0.1; !isNull objectParent _p || {time - _t > 4}};
    !isNull objectParent _p
};
MISS_load = {
    // casualty onto an open litter: the server's own loading, which the strap action ends in (setup, not the test)
    params ["_by", "_cas", "_open"];
    _by setPosATL ((getPosATL _open) vectorAdd [1.4, 0, 0]);
    [_by, _cas, _open] call acme_sked_fnc_srvLoad;
    [{params ["_p"]; private _l = _p getVariable ["acme_sked_litter", objNull]; !isNull _l && {!(_p getVariable ["acme_sked_loading", false])} && {(attachedTo _p) isEqualTo _l || {!isNull (_p getVariable ["acme_sked_freeOn", objNull])}}}, 8, [_cas]] call MISS_wait;
    _cas getVariable ["acme_sked_litter", objNull]
};
MISS_spot = {
    // four places for each player, 40 m apart, used in turn; the water cells start at the pond's edge
    params ["_role", "_int"];
    private _x0 = [3940, 4000, 4060] select ((["actor", "helper", "watch"] find _role) max 0);
    if (_int == "wat") exitWith {[_x0, 3936, 0]};
    private _n = MISS_spotN getOrDefault [_role, 0]; MISS_spotN set [_role, _n + 1];
    [_x0, 3985 + 40 * (_n mod 3), 0]
};
// [role, way of holding, interruption] -> [spot, thing, casualty, carrier, bystander] or a text with what went wrong
MISS_cell = {
    params ["_role", "_h", "_i"];
    private _s = [_role, _i] call MISS_spot;
    [_s] call MISS_sweep;
    private _by = [_role] call MISS_bystander;
    _by setPosATL (_s vectorAdd [7, 7, 0]);
    private _thing = objNull; private _cas = objNull; private _cart = objNull;
    private _needCas = _h in ["towL", "talL", "frnL", "carL", "man", "acd", "acc", "bag", "cpr", "bvm", "csl", "ivm", "suc", "lar", "tho", "dpr", "dpx", "tlt", "nrb", "ven", "two", "sid", "tlk", "mix"];
    if (_needCas) then {
        _cas = [_s, 0] call MISS_cas;
        if (isNull _cas) exitWith {};
        sleep 0.4;
    };
    if (_needCas && {isNull _cas}) exitWith {"no casualty was ready within 30 s"};
    private _open = switch (true) do {
        case (_h in ["towE", "towL", "ack", "two", "sid"]): {"ACME_SKED_Open"};
        case (_h in ["talE", "talL", "frnL", "carL", "tlk"]): {"ACME_Talon_Open"};
        default {""};
    };
    if (_open != "") then {
        _thing = [_open, _s vectorAdd ([[0, 0, 0], [1.2, 0, 0]] select _needCas), 0] call MISS_make;
        sleep 0.4;
        if (_needCas) then {_thing = [_by, _cas, _thing] call MISS_load};
    };
    if (_open != "" && {isNull _thing}) exitWith {"the casualty was not on the litter within 8 s"};
    if (_h in ["carE", "carL"]) then {
        private _at = if (isNull _thing) then {_s} else {(getPosATL _thing) vectorAdd [2, 0, 0]};
        _at set [2, 0];
        _cart = ["ACME_WheeledLitterCarrier", _at, 0] call MISS_make;
        sleep 0.6;
        if (!isNull _thing) then {
            _by setPosATL ((getPosATL _thing) vectorAdd [1, -1.3, 0]);
            [{params ["_b", "_k"]; [_b, "cartMount", _k] call acme_sked_fnc_carrierCan}, 8, [_by, _cart]] call MISS_wait;
            [_by, "cartMount", _cart] call acme_sked_fnc_request;
            [{params ["_t", "_k"]; ([_t] call acme_sked_fnc_holder) isEqualTo _k && {!(_t getVariable ["acme_talon_busy", false])}}, 10, [_thing, _cart]] call MISS_wait;
            sleep 0.5;
        };
    };
    if (_h == "carL" && {([_thing] call acme_sked_fnc_holder) isNotEqualTo _cart}) exitWith {"the Talon was not in the carrier's clamps within 10 s"};
    if (_h == "bag") then {
        // a line and a running saline bag, by the functions the treatments end in (setup)
        [_by, _cas, "leftarm", 1, true, 0] call ACM_circulation_fnc_setIVLocal;
        [_cas, "leftarm", "SalineIV_500", 1, true, 0] call ace_medical_treatment_fnc_ivBagLocal;
        sleep 0.4;
    };
    _by setPosATL (_s vectorAdd [7, 7, 0]);
    [_s, _thing, _cas, _cart, _by]
};
// what lies or stands on a spot now: litters and carriers, the asked class first
MISS_look = {
    params ["_s", ["_first", ""]];
    private _l = (nearestObjects [ASLToAGL ATLToASL _s, MISS_litters, [20, 32] select ((_s select 1) == 3936), true]) select {!isObjectHidden _x};
    if (_first == "") exitWith {_l};
    (_l select {typeOf _x == _first}) + (_l select {typeOf _x != _first})
};
// how many there are in all: those, those in a vehicle's cargo, and those stowed with a casualty who sits in a vehicle
MISS_count = {
    params ["_s"];
    private _n = count ([_s] call MISS_look);
    {
        _n = _n + ({_x isEqualType objNull && {typeOf _x in MISS_litters}} count (_x getVariable ["ace_cargo_loaded", []]));
        _n = _n + ({_x getVariable ["acme_sked_stowed", false]} count (crew _x));
    } forEach (nearestObjects [ASLToAGL ATLToASL _s, ["LandVehicle", "Air", "Ship"], 20, true]);
    _n
};
MISS_byAt = {
    // the bystander beside a thing, or back in his corner
    params ["_role", "_o", "_s"];
    private _by = [_role] call MISS_bystander;
    _by setPosATL (if (isNull _o) then {_s vectorAdd [7, 7, 0]} else {private _p = _o getPos [1.1, (getDir _o) + 90]; [_p select 0, _p select 1, 0]});
    true
};
MISS_sweep = {
    // take everything off a spot. Dead players' bodies too; living players and the bystanders stay.
    params ["_s"];
    private _keep = values MISS_by;
    private _pool = MISS_pool apply {_x select 0};
    private _all = (nearestObjects [ASLToAGL ATLToASL _s, [], 19]) select {
        !(_x in _keep) && {!(_x in _pool)} && {!(isPlayer _x && {alive _x})} && {typeOf _x != ""} && {!(_x isKindOf "Logic")}
        && {_x isKindOf "AllVehicles" || {_x isKindOf "ThingX"} || {_x isKindOf "NonStrategic"} || {_x isKindOf "Static"} || {_x isKindOf "WeaponHolder"} || {_x isKindOf "WeaponHolderSimulated"} || {"acme" in toLowerANSI typeOf _x}}
    };
    {
        private _v = _x;
        {if (!isPlayer _x && {!(_x in _keep)}) then {_v deleteVehicleCrew _x}} forEach (crew _v);
        {if (!(isPlayer _x) && {!(_x in _keep)}) then {deleteVehicle _x}} forEach (attachedObjects _v);
        deleteVehicle _v;
    } forEach (_all select {!(_x isKindOf "CAManBase")});
    {deleteVehicle _x} forEach (_all select {_x isKindOf "CAManBase"});
    true
};

// ---- what happens to the casualty or the litter ----
// [what, casualty, litter, carrier, bystander, spot] -> [done, text, vehicle]
MISS_int = {
    params ["_what", "_cas", "_thing", "_cart", "_by", "_s"];
    switch (_what) do {
        case "pdi": {
            [_cas, "MIS test"] call ace_medical_status_fnc_setDead;
            private _d = [{!alive (_this select 0)}, 5, [_cas]] call MISS_wait; sleep 2;
            [_d, "casualty died"]
        };
        case "pwa": {
            {if (([_x, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState) == "Unconscious") then {[_x, ace_medical_STATE_MACHINE, "Unconscious", "Injured", {[_this, false] call ace_medical_status_fnc_setUnconsciousState}, "test"] call CBA_statemachine_fnc_manualTransition} else {[_x, false] call ace_medical_status_fnc_setUnconsciousState}} forEach [_cas];
            private _d = [{!((_this select 0) getVariable ["ACE_isUnconscious", false])}, 5, [_cas]] call MISS_wait; sleep 3;
            [_d, format ["casualty woke, animation %1", animationState _cas]]
        };
        case "pde": {deleteVehicle _cas; sleep 3; [isNull _cas, "casualty deleted"]};
        case "lde": {private _o = [_thing, _cart] select (!isNull _cart); private _t = typeOf _o; deleteVehicle _o; sleep 3; [isNull _o, _t + " deleted"]};
        case "ltd": {private _t = typeOf _thing; deleteVehicle _thing; sleep 3; [isNull _thing, _t + " deleted off the carrier"]};
        case "lin": {
            // what the action "remove IV" ends in
            [_by, _cas, "leftarm", 0, true, 0] call ACM_circulation_fnc_setIVLocal; sleep 3;
            [true, "the IV line was taken out"]
        };
        case "plo": {
            // "Load Patient" of the medical menu, by the bystander (an AI: a third player's hands are not there)
            private _p = _cas getPos [5, 90];
            private _v = ["B_Truck_01_covered_F", [_p select 0, _p select 1, 0], 0] call MISS_make;
            sleep 1;
            private _q = _cas getPos [1, 90]; _by setPosATL [_q select 0, _q select 1, 0];
            private _may = [_by, _cas, ["isNotDragging", "isNotCarrying"]] call ace_common_fnc_canInteractWith;
            if (!_may) exitWith {sleep 1; [true, "Load Patient is not offered to anyone else while he is held", _v]};
            [_by, _cas, _v] call ace_medical_treatment_fnc_loadUnit;
            private _d = [{!isNull objectParent (_this select 0)}, 5, [_cas]] call MISS_wait; sleep 3;
            [true, format ["Load Patient by someone else: in the truck %1", _d], _v]
        };
        case "lve": {
            private _o = [_thing, _cart] select (!isNull _cart);
            private _p = _o getPos [4.5, 90];
            private _v = ["B_Truck_01_covered_F", [_p select 0, _p select 1, 0], 0] call MISS_make;
            sleep 1;
            private _q = _o getPos [1, 90]; _by setPosATL [_q select 0, _q select 1, 0];
            // the two conditions of ACE's "Load": may he touch it, does it fit
            private _may = [_by, _o, []] call ace_common_fnc_canInteractWith;
            private _fit = [_o, _v] call ace_cargo_fnc_canLoadItemIn;
            if (!_may || {!_fit}) exitWith {sleep 1; [true, format ["loading it as cargo is refused (touch %1, cargo %2)", _may, _fit], _v]};
            private _d = [_o, _v] call ace_cargo_fnc_loadItem; sleep 3;
            [true, format ["loaded as cargo by someone else: %1, now on %2", _d, typeOf attachedTo _o], _v]
        };
        default {[false, "unknown " + _what]};
    }
};
// a ladder standing by a point, its foot on the ground. The class is looked up, not named.
MISS_ladder = {
    params ["_at", "_dir"];
    if (isNil "MISS_ladders") then {
        MISS_ladders = ("getArray (_x >> 'ladders') isNotEqualTo [] && {getNumber (_x >> 'scope') >= 1}" configClasses (configFile >> "CfgVehicles")) apply {configName _x};
        ["INFO", "ladders", format ["%1 classes with a ladder", count MISS_ladders]] call MIS_say;
    };
    private _best = ["Land_PierLadder_F"] + (MISS_ladders select {"adder" in _x});
    private _k = _best findIf {_x in MISS_ladders};
    if (_k < 0) exitWith {"no ladder class found"};
    private _cls = _best select _k;
    private _b = createVehicle [_cls, _at, [], 0, "CAN_COLLIDE"];
    private _pts = (getArray (configFile >> "CfgVehicles" >> _cls >> "ladders")) select 0;
    private _foot = _b selectionPosition [_pts select 0, "Memory"]; private _top = _b selectionPosition [_pts select 1, "Memory"];
    if ((_top select 2) < (_foot select 2)) then {_foot = _top};
    _b setDir _dir;
    // (worldToModel zero is the model's middle; put the foot point on the ground at the asked place)
    private _w = _b modelToWorldWorld _foot; private _p = getPosASL _b;
    private _want = [_at select 0, _at select 1, getTerrainHeightASL _at];
    _b setPosASL (_p vectorAdd (_want vectorDiff _w));
    _b allowDamage false;
    [_b, count MISS_ladders]
};

// ---- the queue of cells ----
MISS_next = {
    // (asked by three players at once: in one piece, so that no cell is handed out twice or lost)
    private _args = _this; private _cell = [];
    isNil {_cell = _args call MISS_nextNow};
    _cell
};
MISS_nextNow = {
    params ["_letter", "_role"];
    if (MISS_queueFor != _letter) then {
        MISS_queueFor = _letter;
        private _b = (MIS_plan select {(_x select 0) == _letter}) param [0, []];
        MISS_queue = if (_b isEqualTo []) then {[]} else {+(_b select 4)};
        MISS_until = time + (_b param [2, 300]);
        ["INFO", _letter + ".plan", format ["%1 cells, %2 s for them", count MISS_queue, _b param [2, 0]]] call MIS_say;
    };
    if (time > MISS_until && {MISS_queue isNotEqualTo []}) then {
        {["SKIP", format ["%1.%2.%3", _letter, _x select 0, _x select 1], "the block's time was over"] call MIS_say} forEach MISS_queue;
        MISS_queue = [];
    };
    if (MISS_queue isEqualTo []) exitWith {[]};
    MISS_queue deleteAt 0
};

// ---- whole stories that need nobody's hands ----
// [spot, thing] checks of vehicles with a litter or a casualty in them that are destroyed. Gives back [[check, ok, text], ...]
MISS_spec = {
    params ["_role", "_what"];
    private _s = [_role, ""] call MISS_spot;
    [_s] call MISS_sweep;
    private _by = [_role] call MISS_bystander;
    private _out = [];
    private _truck = {[_this select 0, _s vectorAdd [6, 0, 0], 0] call MISS_make};
    switch (_what) do {
        case "seatS"; case "seatT": {
            // a strapped casualty goes into a vehicle seat (the litter menu's "Transfer"), then the vehicle is destroyed
            private _cas = [_s] call MISS_cas; sleep 0.4;
            private _o = [["ACME_SKED_Open", "ACME_Talon_Open"] select (_what == "seatT"), _s vectorAdd [1.2, 0, 0], 0] call MISS_make; sleep 0.4;
            private _l = if (isNull _cas) then {objNull} else {[_by, _cas, _o] call MISS_load};
            if (isNull _l) exitWith {_out pushBack ["SKIP", "set up", "the casualty did not get on the litter"]};
            private _n0 = count ([_s, ""] call MISS_look);
            private _v = ["B_Truck_01_covered_F"] call _truck; sleep 1;
            private _q = _l getPos [1, 90]; _by setPosATL [_q select 0, _q select 1, 0];
            private _kind = [_by, _l, _v, "seat"] call acme_sked_fnc_transferKind;
            [_by, "transfer_seat", _l, _v, _cas] call acme_sked_fnc_request;
            private _in = [{!isNull objectParent (_this select 0)}, 8, [_cas]] call MISS_wait;
            sleep 2;
            private _stow = _cas getVariable ["acme_sked_stowed", false];
            if (!_in) exitWith {_out pushBack ["SKIP", "seat", format ["the transfer into the seat did not happen (kind offered '%1')", _kind]]};
            _v allowDamage true; _v setDamage 1;
            sleep 6;
            private _z = (getPosATL _cas) select 2; private _lit = [_s, ""] call MISS_look;
            _out pushBack ["", "man", !isNull _cas && {!isObjectHidden _cas || {!isNull objectParent _cas}} && {_z > -0.6} && {_z < 3}, format ["casualty alive %1, z %2, in '%3', stowed before %4 after %5, attached to '%6'", alive _cas, _z toFixed 2, typeOf objectParent _cas, _stow, _cas getVariable ["acme_sked_stowed", false], typeOf attachedTo _cas]];
            // taken out of the wreck, his litter has to be there again, once
            moveOut _cas; unassignVehicle _cas; sleep 5;
            _lit = [_s, ""] call MISS_look;
            _out pushBack ["", "litter", count _lit == _n0, format ["litters before %1, after the vehicle was destroyed and he was taken out %2; stowed %3", _n0, _lit apply {typeOf _x}, _cas getVariable ["acme_sked_stowed", false]]];
        };
        case "cargoE"; case "cargoC"; case "cargoB": {
            // an empty litter, a carrier: loaded as ACE cargo, unloaded again; then loaded and the truck destroyed
            private _cls = switch (_what) do {case "cargoE": {"ACME_SKED_Open"}; case "cargoC": {"ACME_WheeledLitterCarrier"}; default {"ACME_Talon_Folded"}};
            private _o = [_cls, _s vectorAdd [2.5, 0, 0], 0] call MISS_make; sleep 1;
            private _v = ["B_Truck_01_covered_F"] call _truck; sleep 1;
            private _in = [_o, _v] call ace_cargo_fnc_loadItem;
            if (!_in) exitWith {_out pushBack ["SKIP", "cargo", _cls + " does not load as cargo"]};
            sleep 1;
            [_o, _v, _by] call ace_cargo_fnc_unloadItem; sleep 3;
            _out pushBack ["", "in and out", !isNull _o && {!isObjectHidden _o} && {isNull attachedTo _o} && {((getPosATL _o) select 2) < 0.8} && {((getPosATL _o) select 2) > -0.4},
                format ["%1 after unloading: hidden %2, on '%3', z %4", _cls, isObjectHidden _o, typeOf attachedTo _o, ((getPosATL _o) select 2) toFixed 2]];
            if (isNull _o) exitWith {};
            _o setPosATL (_s vectorAdd [2.5, 0, 0]); sleep 0.5;
            _in = [_o, _v] call ace_cargo_fnc_loadItem; sleep 1;
            if (!_in) exitWith {_out pushBack ["SKIP", "destroyed", _cls + " did not load a second time"]};
            _v allowDamage true; _v setDamage 1; sleep 6;
            // ACE deletes the cargo of a destroyed vehicle or throws it out; it must not stay hidden under the ground
            private _under = !isNull _o && {isObjectHidden _o || {((getPosATL _o) select 2) < -2}};
            _out pushBack ["", "destroyed", !_under, format ["%1 in the destroyed truck: %2", _cls, if (isNull _o) then {"deleted with it"} else {format ["z %1, hidden %2, on '%3'", ((getPosATL _o) select 2) toFixed 1, isObjectHidden _o, typeOf attachedTo _o]}]];
            if (!isNull _o) then {deleteVehicle _o};
        };
    };
    [_s] call MISS_sweep;
    _out
};

// ---- a second thing beside a player who already holds one (block P) ----
MISS_second = {
    params ["_role", "_kind", "_at", "_dir", "_s"];
    private _by = [_role] call MISS_bystander;
    private _o = objNull;
    private _far = _s vectorAdd [-9, 9, 0];
    switch (_kind) do {
        case "skedL": {
            private _p = [_far] call MISS_cas;
            if (isNull _p) exitWith {};
            sleep 0.4;
            _o = [_by, _p, ["ACME_SKED_Open", _far vectorAdd [1.2, 0, 0], 0] call MISS_make] call MISS_load;
        };
        case "talon": {_o = ["ACME_Talon_Open", _far, 0] call MISS_make};
        case "cart": {_o = ["ACME_WheeledLitterCarrier", _far, 0] call MISS_make};
        case "man": {_o = [_far] call MISS_cas};
    };
    if (isNull _o) exitWith {objNull};
    sleep 0.4;
    private _q = _at getPos [[1.5, 1.3] select (_kind == "man"), _dir];
    _o setDir _dir; _o setPosATL [_q select 0, _q select 1, 0];
    sleep 0.6;
    _o
};
MISS_secondOff = {
    params ["_o"];
    private _p = _o getVariable ["acme_sked_patient", objNull];
    if (!isNull _p) then {deleteVehicle _p};
    deleteVehicle _o;
    sleep 0.5;
    true
};

// ---- props of the races (blocks L, M) that are no cell of their own: [spot, thing, casualty, second thing] ----
MISS_race = {
    params ["_kind"];
    private _s = ["actor", ""] call MISS_spot;
    [_s] call MISS_sweep;
    private _a = objNull; private _b = objNull; private _p = objNull;
    switch (_kind) do {
        case "pick": {_a = ["ACME_SKED_Rolled", _s, 0] call MISS_make};
        case "bagT": {_a = ["ACME_Talon_Folded", _s, 0] call MISS_make};
        case "sling": {_a = ["ACME_SKED_Pack", _s, 0] call MISS_make};
        case "ground": {_a = ["GroundWeaponHolder", _s, 0] call MISS_make; _a addItemCargoGlobal ["ACME_SKED_Item", 1]};
        case "strap2": {
            _p = [_s] call MISS_cas;
            _a = ["ACME_SKED_Open", _s vectorAdd [1.3, 0, 0], 0] call MISS_make;
            _b = ["ACME_Talon_Open", _s vectorAdd [-1.3, 0, 0], 0] call MISS_make;
        };
    };
    sleep 0.6;
    [_s, _a, _p, _b]
};
// a truck beside a casualty, for "Load Patient"
MISS_truck = {params ["_s"]; ["B_Truck_01_covered_F", _s vectorAdd [6, 0, 0], 0] call MISS_make};
// a player who is down is put on a litter: [player] -> litter (block O: the casualty himself leaves the game)
MISS_loadPlayer = {
    params ["_u", "_s"];
    private _by = ["actor"] call MISS_bystander;
    private _l = ["ACME_SKED_Open", _s, 0] call MISS_make;
    sleep 0.5;
    [_by, _u, _l] call MISS_load
};

// ---- the ponds: the ground is dug down to 4 m under the sea in front of each player's row ----
MISS_dig = {
    // getTerrainInfo: [land cell, land cells, terrain cell in metres, terrain cells, sea level]
    private _g = ((getTerrainInfo param [2, 8]) max 1) min 20;
    private _pts = [];
    {
        for "_x0" from (_x - 22) to (_x + 22) step _g do {
            for "_y0" from 3876 to 3922 step _g do {_pts pushBack [_x0, _y0, -4]};
        };
    } forEach [3940, 4000, 4060];
    setTerrainHeight [_pts, true];
    sleep 1;
    ["INFO", "pond", format ["%1 points dug, ground at the middle %2, water %3", count _pts, getTerrainHeightASL [4000, 3900], surfaceIsWater [4000, 3900]]] call MIS_say;
};
[] spawn {
    sleep 2;
    call MISS_dig;
    {[_x] call MISS_bystander} forEach ["actor", "helper", "watch"];
};
