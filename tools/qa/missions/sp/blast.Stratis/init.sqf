// Blast test (single player, on a hill): where the engine says a grenade went off, and that one blast gives one dose.
// Every line in the RPT starts with "BLA|". The last line is "BLA|DONE|passes|fails".
BLA_log = {diag_log text ("BLA|" + _this)};
BLA_pass = 0; BLA_fail = 0;
BLA_case = {
    params ["_name", "_ok", "_text"];
    if (_ok) then {BLA_pass = BLA_pass + 1} else {BLA_fail = BLA_fail + 1};
    (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _name, _text]) call BLA_log;
};
[] spawn {
    waitUntil {sleep 0.1; !isNull player && {time > 3}};
    player allowDamage false;
    ACME_sys_blastOverpressure = true;
    private _pos = getPosASL player;
    ("ground at " + str (_pos select 2) + " m above the sea") call BLA_log;
    BLA_heard = [];
    ["ACME_blastDetonated", {BLA_heard pushBack [_this, CBA_missionTime]}] call CBA_fnc_addEventHandler;
    {
        _x params ["_dist", "_near"];
        private _u = createAgent ["B_Soldier_F", ASLToATL (_pos vectorAdd [_dist, 12, 0]), [], 0, "CAN_COLLIDE"];
        _u disableAI "ALL"; _u setPosATL [(_pos select 0) + _dist, (_pos select 1) + 12, 0];
        sleep 2;
        BLA_heard = []; BLA_real = []; BLA_unit = _u; BLA_told = [];
        _u addEventHandler ["Explosion", {BLA_told pushBack [diag_frameNo, _this select 1]}];
        private _g = createVehicle ["GrenadeHand", (getPosATL _u) vectorAdd [0, _near, 1], [], 0, "CAN_COLLIDE"];
        _g addEventHandler ["Explode", {params ["_p", "_e"]; BLA_real = [_e, getPosASL _p, diag_frameNo]}];
        // (set off where it lies: on this slope it would roll 25 m downhill first)
        sleep 0.2; triggerAmmo _g;
        private _t = time;
        waitUntil {sleep 0.05; count BLA_heard > 0 || {time - _t > 12}};
        sleep 1.5;
        private _said = ((BLA_heard param [0, [[[0, 0, -999]]]]) select 0) select 0;
        private _off = if (BLA_real isEqualTo []) then {999} else {(BLA_real select 0) distance (BLA_real select 1)};
        ["the engine gives the place above sea level", _off < 2, format ["event %1, grenade %2", BLA_real param [0, "none"], BLA_real param [1, "none"]]] call BLA_case;
        ["the solver gets that place", _said distance (getPosASL _u) < abs _near + 7, format ["%1 m from the man", _said distance (getPosASL _u)]] call BLA_case;
        private _solved = _u getVariable ["ACME_blast_solvedAt", -1];
        ["the blast is solved for the man beside it", _solved > 0, format ["solved at %1, unit told %2 times, exploded in frame %3", _solved, count BLA_told, BLA_real param [2, -1]]] call BLA_case;
        ["one grenade is one blast", count BLA_heard == 1, format ["%1 heard", BLA_heard apply {(_x select 0) param [1, ""]}]] call BLA_case;
        private _sum = _u getVariable ["ACME_blast_cumulative", 0];
        private _hist = _u getVariable ["ACME_blast_history", []];
        ["one blast is one dose, and far away none", if (_near < 5) then {_sum > 0 && {_sum < 1} && {count _hist == 1}} else {_sum == 0 && {_hist isEqualTo []}}, format ["dose %1, felt %2, alive %3", _sum, _hist, alive _u]] call BLA_case;
        deleteVehicle _u;
    } forEach [[0, 3], [15, 10]];
    // what a blast does to a man, by the number the solver gives
    private _hit = {
        params ["_unit", "_kpa", "_dose", ["_move", "AmovPercMstpSlowWrflDnon"]];
        _unit setVariable ["ace_medical_log_activity", []]; _unit setVariable ["ACME_blast_stanceToken", []];
        _unit switchMove _move; sleep 1;
        [_unit, createHashMapFromArray [["prKpa", _kpa], ["dose", _dose]]] call ACME_fnc_blastApply;
        sleep 2;
        [stance _unit, count ((_unit getVariable ["ace_medical_log_activity", []]) select {("Blast exposure" in str _x)})]
    };
    private _far = [player, 20, 0.04] call _hit;
    ["far from it a player stays on their feet, nothing in the log", _far isEqualTo ["STAND", 0], str _far] call BLA_case;
    private _mid = [player, 60, 0.1] call _hit;
    ["60 kPa is written into the log", _mid isEqualTo ["STAND", 1], str _mid] call BLA_case;
    private _close = [player, 90, 0.3] call _hit;
    ["close to it a player goes down", _close isEqualTo ["PRONE", 1], str _close] call BLA_case;
    sleep 2; player playActionNow "PlayerStand"; sleep 2;
    ["and can get up again", stance player == "STAND", stance player] call BLA_case;
    // B452: the weight of what went off is the real one where ACE knows it
    private _weights = ["GrenadeHand", "G_40mm_HE", "Sh_155mm_AMOS", "Bo_Mk82"] apply {[_x] call ACME_fnc_blastCharge};
    ["a hand grenade is 185 g, a 155 mm shell about 10 kg", abs ((_weights select 0) - 0.185) < 0.001 && {(_weights select 2) > 9} && {(_weights select 2) < 11}, str _weights] call BLA_case;
    ["no weapon is lighter than the game's own number gave", (_weights select 1) >= 0.005 * getNumber (configFile >> "CfgAmmo" >> "G_40mm_HE" >> "indirectHit"), str _weights] call BLA_case;
    (format ["DONE|%1|%2", BLA_pass, BLA_fail]) call BLA_log;
};
