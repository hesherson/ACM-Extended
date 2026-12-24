/* The common part of blocks C and D: every vial the Narc Box knows, one casualty for each. _this: "vascular" or "im". */
params ["_route"];
private _iv = _route == "vascular";
private _tag = ["D", "C"] select _iv;
private _meds = +(missionNamespace getVariable ["ACM_circulation_MedicationVialList", []]);
_meds = _meds apply {if (_x isEqualType []) then {_x param [0, ""]} else {_x}};
// the list holds vial items or drug names; both are turned into the drug name of the concentration table
private _drugs = []; private _unknown = [];
{
    private _m = _x;
    if (isClass (configFile >> "CfgWeapons" >> _m)) then {_m = [_m] call ACME_fnc_vialMedication};
    if (!isNil "_m" && {_m isEqualType ""} && {([_m] call MED_conc) > 0}) then {_drugs pushBackUnique _m} else {_unknown pushBack _x};
} forEach _meds;
[_tag + " vials in the Narc Box", format ["%1 entries, %2 drugs %3, without a concentration %4", count _meds, count _drugs, _drugs, _unknown]] call MED_info;
private _conc = ("true" configClasses (configFile >> "ACM_Medication" >> "Concentration")) apply {configName _x};
[_tag + " drugs with a concentration that are not in the Narc Box", format ["%1", _conc select {!(_x in _drugs)}]] call MED_info;

private _ctrl = createHashMap; private _jobs = [];
{
    private _drug = _x; private _state = [_drug] call MED_drugState;
    if (_drug in ["Phentolamine", "Hyaluronidase"]) then {_state = "none"};
    if (isNil {_ctrl get _state}) then {_ctrl set [_state, ["control_" + _state, _state] call MED_newCas]};
    // the class the box uses: with _IV for a line; into muscle without it, or with it when there is no other class
    private _class = [_drug, _drug + "_IV"] select _iv;
    if (!_iv && {_drug in ["Adenosine", "Amiodarone", "Rocuronium"]}) then {_class = _drug + "_IV"};
    if (!isClass (configFile >> "ACM_Medication" >> "Medications" >> _class)) then {_class = [_drug + "_IV", _drug] select _iv};
    private _ml = [_drug, _class] call MED_drugMl;
    private _u = [_drug, _state, createHashMapFromArray [["lines", [[], [["leftarm", 1, true, 1]]] select _iv]]] call MED_newCas;
    _jobs pushBack [_drug, _class, _ml, _u, _state];
} forEach _drugs;
call MED_states;
[12, 2] call MED_elapse;
call MED_loops;

// ---- draw every drug into its own syringe, in one session ----
// Dimercaprol is an ampule; vialClass knows the item of each drug
{[[_x select 0] call ACME_fnc_vialClass, 1] call MED_add} forEach _jobs;
private _emp = [count _jobs] call MED_empties;
if (_iv) then {["ACME_SalineFlush_10", 20] call MED_add};
uiSleep 0.1;
private _tp = diag_tickTime;
private _ids = [(_jobs select 0) select 3, _jobs apply {[[_x select 0, _x select 2]]}] call MED_boxPrepare;
[_tag + " all syringes prepared", !("" in _ids), format ["%1 of %2 in %3 s", {_x != ""} count _ids, count _ids, round (diag_tickTime - _tp)]] call MED_check;
private _vialsLeft = _jobs select {([player, [_x select 0] call ACME_fnc_vialClass] call MED_stock) > 0} apply {_x select 0};
[_tag + " every vial was opened once", _vialsLeft isEqualTo [] || {"" in _ids}, format ["still sealed in the bag: %1", _vialsLeft]] call MED_check;
[_tag + " empty syringes", format ["%1 syringes were made from %2 empty syringes, %3 empty ones left (ACM_circulation_reusableSyringe %4)", {_x != ""} count _ids, _emp, [player, "ACME_Syringe_10"] call MED_stock, missionNamespace getVariable ["ACM_circulation_reusableSyringe", "nil"]]] call MED_info;

// ---- give them ----
private _flushMeds = missionNamespace getVariable ["ACME_flushReqMeds", []];
private _times = createHashMap;
2 call MED_setSpeed;
{
    private _id = _ids select _forEachIndex;
    _x params ["_drug", "_class", "_ml", "_u", "_state"];
    private _name = format ["%1 Narc Box %2", _tag, _drug];
    if (_id == "") then {[_name, "SKIP", "its syringe could not be prepared"] call MED_check; continue};
    if (diag_tickTime > MED_blockEnd - 70) then {[_name, "SKIP", "no time left in this block"] call MED_check; continue};
    2 call MED_setSpeed;
    // cardiac epinephrine is stored as epinephrine
    private _to = if (_class in ["EpinephrineCardiac", "EpinephrineCardiac_IV"]) then {"Epinephrine_IV"} else {_class};
    private _mg = _ml * ([_drug] call MED_conc);
    private _legal = [_class, _iv, true, true] call ACME_fnc_medicationRouteAllowed;
    private _a0 = [_u, _to] call MED_admitted;
    private _park = _iv && {_drug in _flushMeds || {_drug == "EpinephrineCardiac" && {"EpinephrineCardiac" in _flushMeds}}} && {missionNamespace getVariable ["ACME_flushReqEnabled", true]};
    private _r = [_u, _id, _route, "leftarm", 1] call MED_boxInject;
    private _t0 = CBA_missionTime;
    if (!_legal) then {
        uiSleep 0.3;
        [_name + " is refused and the syringe is kept", !(_r select 0) && {([_u, _to] call MED_admitted) == _a0}, format ["%1, %2 mg arrived", _r select 1, ([_u, _to] call MED_admitted) - _a0]] call MED_check;
        call MED_boxClose;
        continue;
    };
    [_name + " leaves the store once", _r select 0, _r select 1] call MED_check;
    // Into muscle these two are antidotes for a drug that leaked into the tissue. They act on that injury only (block H)
    // and must not count as a drug in the body.
    if (!_iv && {_drug in ["Phentolamine", "Hyaluronidase"]}) then {
        uiSleep 0.5;
        [_name + " goes into the tissue, not into the blood", ([_u, _to] call MED_admitted) == _a0 && {([_u, _to] call MED_records) isEqualTo []}, format ["%1 in the body, %2 records", ([_u, _to] call MED_admitted) - _a0, count ([_u, _to] call MED_records)]] call MED_check;
        call MED_boxClose;
        continue;
    };
    if (_r select 0) then {
        if (_park) then {
            [{([_u] call MED_pending) isNotEqualTo []}, 2] call MED_wait;
            [_name + " waits in the line until the flush", ([_u, _to] call MED_admitted) == _a0 && {count ([_u] call MED_pending) == 1}, format ["waiting %1", ([_u] call MED_pending) apply {[_x select 1, _x select 2]}]] call MED_check;
            private _f = ["leftarm", 1] call MED_boxFlush;
            _t0 = CBA_missionTime;
            [_name + " one flush sends it in", _f == 1 && {([_u] call MED_pending) isEqualTo []}, format ["flushes used %1, still waiting %2", _f, count ([_u] call MED_pending)]] call MED_check;
        };
        [{([_u, _to] call MED_admitted) > _a0}, 2] call MED_wait;
        private _got = ([_u, _to] call MED_admitted) - _a0;
        [_name + " gives the dose once", [_got, _mg, 0.03] call MED_near, format ["%1: %2 mg arrived, %3 expected", _to, [_got, 3] call MED_r, [_mg, 3] call MED_r]] call MED_check;
        if (_got > 0) then {[_name, _u, _to, _ctrl get _state, _t0] call MED_case; _times set [_drug, _t0]};
    };
    call MED_boxClose;
} forEach _jobs;
[_jobs, _ctrl, _times, _tag]
