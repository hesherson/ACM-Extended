// Block A: Delta Bag put-down / pick-up gestures (installed @DeltaBag). Medic wears a Delta Bag holding the kit's
// backpack items. (A1) standing + rifle, (A2) kneeling + rifle, (A3) kneeling, empty hands. ACE medical menu on an
// unconscious casualty 1.2 m in front -> put-down; menu closed -> pick-up. setAccTime 0.1, stills at gesture times
// from two cameras (one pass per camera), numbers per still.
if !(isClass (configFile >> "CfgVehicles" >> "SPDB_DeltaBag_MC")) exitWith {
    // (without the bag he would only lose his own backpack, and every later block its kit)
    "SKIP A: the Delta Bag mod is not loaded" call TQ_log;
};
private _base = [5000, 5000, 0];
(format ["A clear spot: %1 objects within 12 m", [_base] call TQ_clear]) call TQ_log;

// the Delta Bag, with the kit's backpack items in it
private _old = backpack player;
private _items = backpackItems player;
removeBackpack player;
player addBackpack "SPDB_DeltaBag_MC";
(backpackContainer player) setMaxLoad 100000;
{player addItemToBackpack _x} forEach _items;
sleep 1;
private _bagCls = backpack player;
private _bagN = count backpackItems player;
(format ["A bag %1 (was %2): items moved %3, in bag %4; settings allow %5 menu %6", _bagCls, _old, count _items, _bagN,
    missionNamespace getVariable ["spdb_deltabag_allowSetDown", "?"], missionNamespace getVariable ["spdb_deltabag_setDownMenu", "?"]]) call TQ_log;
if (primaryWeapon player == "") then {player addWeapon "arifle_MX_F"; player addMagazine "30Rnd_65x39_caseless_mag";};

[_base, 0] call TQ_place;
sleep 1;
private _cas = (createGroup civilian) createUnit ["C_man_polo_1_F", player modelToWorld [0, 1.2, 0], [], 0, "CAN_COLLIDE"];
_cas disableAI "ALL"; _cas allowDamage false;
_cas setPosATL (player modelToWorld [0, 1.2, 0]);
[_cas, true, 1e6, true] call ace_medical_fnc_setUnconscious;
sleep 4;

A_meas = {
    params ["_tag", "_cas"];
    private _carry = player getVariable ["spdb_deltabag_carry", objNull];
    private _gnd = player getVariable ["spdb_deltabag_prop", objNull];
    private _s = format ["FRAME|%1|gesture %2|bp %3|stance %4|anim %5", _tag, gestureState player, backpack player, stance player, animationState player];
    if (!isNull _carry) then {
        private _bb = boundingBoxReal _carry;
        private _top = _carry modelToWorldVisualWorld [((_bb#0#0) + (_bb#1#0)) / 2, ((_bb#0#1) + (_bb#1#1)) / 2, _bb#1#2];
        private _lh = player modelToWorldVisualWorld (player selectionPosition ["lefthand", "Memory"]);
        private _pts = ["spine3", "head", "leftupleg", "leftleg"] apply {[_x, [_carry, [player, _x] call TQ_bp] call TQ_obbDist]};
        private _clip = _pts select {(_x select 1) < 0.05};
        _s = _s + format ["|INHAND ASL %1|lefthand-to-top %2|bottom above ground %3|bag-to-medic %4|CLIP<5cm %5", (getPosASLVisual _carry) call TQ_f3,
            (_lh distance _top) toFixed 3, ([_carry] call TQ_bottom) toFixed 3, _pts apply {[_x select 0, (_x select 1) toFixed 3]}, _clip apply {_x select 0}];
    };
    if (!isNull _gnd) then {
        private _cd = ["pelvis", "spine3", "head", "leftleg", "rightleg", "leftupleg", "rightupleg", "leftarm", "rightarm", "leftforearm", "rightforearm", "lefthand", "righthand"] apply {[_x, [_gnd, [_cas, _x] call TQ_bp] call TQ_obbDist]};
        private _md = ["leftleg", "rightleg", "leftupleg", "rightupleg"] apply {[_x, [_gnd, [player, _x] call TQ_bp] call TQ_obbDist]};
        private _mn = {private _m = 99; private _n = ""; {if ((_x select 1) < _m) then {_m = _x select 1; _n = _x select 0}} forEach _this; [_n, _m toFixed 3]};
        _s = _s + format ["|GROUND ASL %1|bottom %2|nearest casualty point %3|nearest medic leg point %4|OVERLAP %5", (getPosASLVisual _gnd) call TQ_f3,
            ([_gnd] call TQ_bottom) toFixed 3, _cd call _mn, _md call _mn, ((_cd + _md) select {(_x select 1) < 0.005}) apply {_x select 0}];
    };
    _s call TQ_log;
};
// one put-down + pick-up with one camera; stills at gesture times
A_pass = {
    params ["_case", "_camTag", "_camRel", "_cas", "_meas", "_move", "_weapon"];
    // each pass starts from the case's own stance and hands
    if (_weapon) then {player selectWeapon primaryWeapon player} else {if (currentWeapon player != "") then {player action ["SwitchWeapon", player, player, 299]}};
    sleep 1;
    player switchMove _move;
    sleep 1.5;
    (format ["A %1 %2 pass start stance %3 weapon '%4' anim %5", _case, _camTag, stance player, currentWeapon player, animationState player]) call TQ_log;
    private _st = ["s", "k"] select (stance player == "CROUCH");
    private _sp = (getPosASLVisual player) select 2;
    private _eye = player modelToWorld ((_camRel select 0) vectorAdd [0, 0, 0]);
    private _look = player modelToWorld (_camRel select 1);
    [_eye, _look, _camRel select 2] call TQ_aim;
    uiSleep 1.5;
    private _times = [0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.4];
    private _bpBefore = [backpack player, count backpackItems player];
    setAccTime 0.1;
    TQ_samples = [];
    TQ_sampCode = {
        private _c = player getVariable ["spdb_deltabag_carry", objNull];
        if (isNull _c) exitWith {nil};
        [time, [_c] call TQ_bottom]
    };
    TQ_sampOn = true;
    isNil {[_cas] call ace_medical_gui_fnc_openMenu};
    private _ok = [{(player getVariable ["spdb_deltabag_gestKind", ""]) == "put" && {(player getVariable ["spdb_deltabag_gestEnd", -1]) > time}}, 1.5] call TQ_wait;
    private _t0 = (player getVariable ["spdb_deltabag_gestEnd", time + 0.9]) - 0.9;
    (format ["A %1 %2 put started %3 menu %4 mode %5 gestureState %6 stance now %7 anim %8", _case, _camTag, _ok, !isNull (findDisplay 38580), _st, gestureState player, stance player, animationState player]) call TQ_log;
    {
        private _tt = _x;
        waitUntil {time >= _t0 + _tt};
        private _name = format ["a_%1_put_%2_t%3", _case, _camTag, round (_tt * 100)];
        call TQ_camOn;
        if (_meas) then {[_name + format ["|t %1", (time - _t0) toFixed 3], _cas] call A_meas};
        (_name + ".png") call T_shot;
    } forEach _times;
    TQ_sampOn = false;
    if (_meas) then {
        private _mode = format ["put_%1_%2", _st, ["non", "rfl"] select (currentWeapon player != "")];
        private _rel = getNumber (configFile >> "SPDB_DeltaBag_GesturePaths" >> _mode >> "release");
        private _in = TQ_samples select {(_x select 0) < _t0 + _rel};
        private _last = _in param [count _in - 1, [-1, -1]];
        (format ["A %1 RELEASE mode %2 release at %3 s: last in-hand frame t %4 bottom above ground %5 (samples %6, min bottom while carried %7)", _case, _mode, _rel,
            ((_last select 0) - _t0) toFixed 3, (_last select 1) toFixed 3, count TQ_samples, if (_in isEqualTo []) then {-1} else {(selectMin (_in apply {_x select 1})) toFixed 3}]) call TQ_log;
        // rest close-ups of the bag on the ground, both sides
        private _g = player getVariable ["spdb_deltabag_prop", objNull];
        if (!isNull _g && {_camTag == "fl34"}) then {
            setAccTime 1;
            private _gp = getPosATLVisual _g;
            private _dir = getDir player;
            [_gp vectorAdd [1.5 * sin (_dir - 90), 1.5 * cos (_dir - 90), 0.6], _gp vectorAdd [0, 0, 0.1], 0.75, format ["a_%1_rest_left", _case]] call TQ_at;
            [_gp vectorAdd [1.5 * sin (_dir + 60), 1.5 * cos (_dir + 60), 0.6], _gp vectorAdd [0, 0, 0.1], 0.75, format ["a_%1_rest_casualtyside", _case]] call TQ_at;
            [_eye, _look, _camRel select 2] call TQ_aim; uiSleep 1;
            setAccTime 0.1;
        };
    };
    // close the menu -> pick-up
    isNil {closeDialog 0};
    _ok = [{(player getVariable ["spdb_deltabag_gestKind", ""]) == "pick" && {(player getVariable ["spdb_deltabag_gestEnd", -1]) > time}}, 4] call TQ_wait;
    _t0 = (player getVariable ["spdb_deltabag_gestEnd", time + 0.9]) - 0.9;
    (format ["A %1 %2 pick started %3 menu %4 gestureState %5", _case, _camTag, _ok, !isNull (findDisplay 38580), gestureState player]) call TQ_log;
    {
        private _tt = _x;
        waitUntil {time >= _t0 + _tt};
        private _name = format ["a_%1_pick_%2_t%3", _case, _camTag, round (_tt * 100)];
        call TQ_camOn;
        if (_meas) then {[_name + format ["|t %1", (time - _t0) toFixed 3], _cas] call A_meas};
        (_name + ".png") call T_shot;
    } forEach _times;
    setAccTime 1;
    [{backpack player != "SPDB_DeltaBag_Hidden" && {isNull (player getVariable ["spdb_deltabag_prop", objNull])}}, 5] call TQ_wait;
    private _bpAfter = [backpack player, count backpackItems player];
    [format ["A_%1_%2_restored", _case, _camTag], _bpAfter isEqualTo _bpBefore, format ["before %1 after %2 groundProp %3", _bpBefore, _bpAfter, player getVariable ["spdb_deltabag_prop", objNull]]] call TQ_check;
    if (backpack player == "SPDB_DeltaBag_Hidden") then {[player, false] call SPDB_DeltaBag_fnc_setState; sleep 2;};
    sleep 1;
};

{
    _x params ["_case", "_move", "_weapon"];
    [_base, 0] call TQ_place;
    if (_weapon) then {player selectWeapon primaryWeapon player} else {player action ["SwitchWeapon", player, player, 299]};
    sleep 1.5;
    player switchMove _move;
    sleep 1.5;
    private _sp3 = (([player, "spine3"] call TQ_bp) select 2) - getTerrainHeightASL (getPosASL player);
    private _pv = (([player, "pelvis"] call TQ_bp) select 2) - getTerrainHeightASL (getPosASL player);
    (format ["A %1 stance %2 weapon '%3' anim %4 chest h %5 hip h %6 casualty dist %7", _case, stance player, currentWeapon player, animationState player,
        _sp3 toFixed 2, _pv toFixed 2, (player distance2D _cas) toFixed 2]) call TQ_log;
    // front-left 3/4 at 2.6 m, chest height; left side at 2.2 m, hip height
    [_case, "fl34", [[-1.84, 1.84, _sp3], [-0.2, 0.45, _pv * 0.8], 0.75], _cas, true, _move, _weapon] call A_pass;
    [_case, "left", [[-2.2, 0.25, _pv], [0, 0.3, _pv * 0.75], 0.75], _cas, true, _move, _weapon] call A_pass;
} forEach [["a1", "AmovPercMstpSrasWrflDnon", true], ["a2", "AmovPknlMstpSrasWrflDnon", true], ["a3", "AmovPknlMstpSnonWnonDnon", false]];

player switchMove "AmovPercMstpSrasWrflDnon";
deleteVehicle _cas;
(format ["A end: bp %1 items %2 (start %3 %4)", backpack player, count backpackItems player, _bagCls, _bagN]) call TQ_log;
