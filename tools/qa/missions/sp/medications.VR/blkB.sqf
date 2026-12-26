/* Block B: filled syringes through the syringe actions of the medical menu, into a line and into muscle.
   The drugs and sizes come from the action list of the game itself. One casualty for each drug and route. */
private _acts = (("true" configClasses (configFile >> "ace_medical_treatment_actions")) apply {configName _x}) select {
    private _p = _x splitString "_"; count _p == 3 && {(_p select 2) in ["IV", "IM"]} && {(_p select 1) in ["10", "5", "3", "1"]}
        && {isClass (configFile >> "CfgMagazines" >> format ["ACME_Syringe_%1_%2", _p select 1, _p select 0])}
};
private _drugs = []; {_drugs pushBackUnique ((_x splitString "_") select 0)} forEach _acts;
// ---- the action list itself: the right syringe, drug, size and route in every action ----
private _bad = [];
{
    private _p = _x splitString "_"; _p params ["_drug", "_size", "_route"];
    private _c = configFile >> "ace_medical_treatment_actions" >> _x;
    private _items = (getArray (_c >> "items")) apply {toLowerANSI _x};
    private _call = (getText (_c >> "callbackSuccess")) splitString " " joinString "";
    private _want = format ["'%1',%2,%3,true]callACM_circulation_fnc_Syringe_Inject", _drug, _size, _route == "IV"];
    if !((toLowerANSI format ["ACME_Syringe_%1_%2", _size, _drug]) in _items) then {_bad pushBack [_x, "item", _items]};
    if (((toLowerANSI _call) find (toLowerANSI _want)) < 0) then {_bad pushBack [_x, "call", _call select [0, 120]]};
    if ((getNumber (_c >> "consumeItem")) != 0) then {_bad pushBack [_x, "consumeItem", getNumber (_c >> "consumeItem")]};
} forEach _acts;
["B every syringe action names its own syringe, drug, size and route", _bad isEqualTo [], format ["%1 actions, %2 drugs %3, wrong: %4", count _acts, count _drugs, _drugs, _bad]] call MED_check;
private _filled = ("getNumber (_x >> 'ACM_isSyringe') == 1" configClasses (configFile >> "CfgMagazines")) apply {(configName _x) splitString "_"} select {count _x == 4};
private _noAct = []; {if !((_x select 3) in _drugs) then {_noAct pushBackUnique (_x select 3)}} forEach _filled;
["B filled syringes with no action in the menu", format ["%1", _noAct]] call MED_info;

// ---- casualties ----
private _ctrl = createHashMap; private _jobs = [];
{
    private _drug = _x; private _state = [_drug] call MED_drugState;
    if (isNil {_ctrl get _state}) then {_ctrl set [_state, ["control_" + _state, _state] call MED_newCas]};
    {
        private _route = _x;
        private _class = [_drug, _drug + "_IV"] select (_route == "IV");
        private _ml = [_drug, _class] call MED_drugMl; private _size = [_ml] call MED_drugSize;
        // where the full dose fits in the smallest syringe, the next sizes are used by turns, so every size is tested
        if (_size == 1) then {_size = [1, 3, 5, 10] select ((count _jobs) mod 4)};
        private _u = [_drug + "_" + _route, _state, createHashMapFromArray [["lines", [[], [["leftarm", 1, true, 1]]] select (_route == "IV")]]] call MED_newCas;
        _jobs pushBack [_drug, _route, _class, _ml, _size, _u, _state];
    } forEach ["IV", "IM"];
} forEach _drugs;
private _ez = ["morphine_through_EZ_IO", "pain"] call MED_newCas; private _fast = ["morphine_through_FAST1", "pain"] call MED_newCas;
private _noLine = ["no_line", "none"] call MED_newCas;
call MED_states;
[14, 2] call MED_elapse;
call MED_loops;

private _flushMeds = missionNamespace getVariable ["ACME_flushReqMeds", []];
private _times = createHashMap;
private _one = {
    params ["_name", "_drug", "_route", "_class", "_ml", "_size", "_u", "_ctl", "_part", "_site"];
    private _cls = format ["ACME_Syringe_%1_%2", _size, _drug];
    private _ammo = round (_ml * 100); private _mg = (_ammo / 100) * ([_drug] call MED_conc);
    [_cls, 1, _ammo] call MED_add;
    uiSleep 0.05;
    private _s0 = [_drug, _size] call MED_syringes; private _e0 = [player, format ["ACME_Syringe_%1", _size]] call MED_stock; private _a0 = [_u, _class] call MED_admitted;
    private _allowed = [_class, _route == "IV", true] call ACME_fnc_medicationRouteAllowed;
    private _r = [_u, _part, format ["%1_%2_%3", _drug, _size, _route]] call MED_treat;
    private _t0 = CBA_missionTime;
    private _park = _allowed && {_route == "IV"} && {_drug in _flushMeds} && {missionNamespace getVariable ["ACME_flushReqEnabled", true]};
    if (_allowed && {!_park}) then {[{([_u, _class] call MED_admitted) > _a0}, 2] call MED_wait} else {uiSleep 0.3};
    private _s1 = [_drug, _size] call MED_syringes; private _got = ([_u, _class] call MED_admitted) - _a0;
    if (!_allowed) exitWith {
        // the wrong route: the mod must refuse and leave the syringe with the medic
        [_name + " is refused and the syringe is kept", _s1 == _s0 && {_got == 0}, format ["offered in the menu %1, syringes %2 to %3, %4 mg arrived", _r select 0, _s0, _s1, _got]] call MED_check;
        clearMagazineCargoGlobal (backpackContainer player); [player, []] call ACME_fnc_narcStoreCommit;
        -1
    };
    [_name + " takes the syringe once", _s0 - _s1 == 1, format ["%1 with %2 mL, %3 before, %4 after, empty syringes %5 to %6, offered %7", _cls, _ammo / 100, _s0, _s1, _e0, [player, format ["ACME_Syringe_%1", _size]] call MED_stock, _r select 0]] call MED_check;
    if (_park) then {
        [_name + " waits in the line until the flush", _got == 0 && {count ([_u] call MED_pending) == 1}, format ["%1 mg arrived, waiting in the line %2", _got, ([_u] call MED_pending) apply {[_x select 1, _x select 2]}]] call MED_check;
        private _f = [_u, _part, _site] call MED_flush;
        _t0 = CBA_missionTime;
        _got = ([_u, _class] call MED_admitted) - _a0;
        [_name + " one flush sends it in", _f == 1 && {([_u] call MED_pending) isEqualTo []}, format ["flushes used %1, still in the line %2", _f, count ([_u] call MED_pending)]] call MED_check;
    };
    [_name + " gives the dose once", [_got, _mg] call MED_near, format ["%1: %2 mg arrived, %3 expected", _class, [_got, 3] call MED_r, [_mg, 3] call MED_r]] call MED_check;
    if (_got > 0) then {[_name, _u, _class, _ctl, _t0] call MED_case};
    _t0
};
// a syringe into a line that does not exist
["ACME_Syringe_10_Morphine", 1, 200] call MED_add;
[_noLine] call MED_goto;
private _can = [player, _noLine, "leftarm", "Morphine_10_IV"] call ace_medical_treatment_fnc_canTreatCached;
isNil {[player, _noLine, "leftarm", "Morphine", 10, true, true] call ACM_circulation_fnc_Syringe_Inject};
uiSleep 0.3;
["B no line: the push is not offered, and its code keeps the syringe", !_can && {(["Morphine", 10] call MED_syringes) == 1} && {([_noLine, "Morphine_IV"] call MED_admitted) == 0},
    format ["offered %1, syringes left %2", _can, ["Morphine", 10] call MED_syringes]] call MED_check;
clearMagazineCargoGlobal (backpackContainer player); [player, []] call ACME_fnc_narcStoreCommit;

3 call MED_setSpeed;
{
    _x params ["_drug", "_route", "_class", "_ml", "_size", "_u", "_state"];
    private _name = format ["B %1 %2", _drug, ["into muscle", "into a line"] select (_route == "IV")];
    _times set [_drug + _route, [_name, _drug, _route, _class, _ml, _size, _u, _ctrl get _state, "leftarm", 1] call _one];
} forEach _jobs;
// ---- bone lines, placed by their own actions ----
{
    _x params ["_name", "_u", "_part", "_act", "_cls"];
    [_cls, 1] call MED_add; uiSleep 0.05;
    private _s0 = [player, _cls] call MED_stock;
    private _r = [_u, _part, _act] call MED_treat;
    [{[_u, _part, 0] call ACM_circulation_fnc_hasIO}, 2] call MED_wait;
    [_name + " is placed and used once", ([_u, _part, 0] call ACM_circulation_fnc_hasIO) && {(_s0 - ([player, _cls] call MED_stock)) == 1}, format ["offered %1, %2 pieces before, %3 after", _r select 0, _s0, [player, _cls] call MED_stock]] call MED_check;
    [_name + " morphine", "Morphine", "IV", "Morphine_IV", ["Morphine", "Morphine_IV"] call MED_drugMl, 5, _u, _ctrl get "pain", _part, -1] call _one;
} forEach [["B EZ-IO", _ez, "leftleg", "InsertIO_EZ", "ACME_IO_EZ"], ["B FAST1", _fast, "body", "InsertIO_FAST1", "ACME_IO_FAST"]];

player setPosATL [3996, 3996, 0];
[620, 4] call MED_elapse;
call MED_evaluate;
{
    _x params ["_drug", "_route", "", "", "", "_u", "_state"];
    private _t = _times getOrDefault [_drug + _route, -1];
    if (_t >= 0) then {[format ["B %1 %2", _drug, _route], _drug, _u, _ctrl get _state, _t] call MED_special};
} forEach _jobs;
["B controls got no drug", ((values _ctrl) select {(_x getVariable ["ace_medical_medications", []]) isNotEqualTo []}) isEqualTo [], "untreated casualties have an empty medication list"] call MED_check;
MED_finished = true;
