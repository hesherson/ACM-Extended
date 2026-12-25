// Block S: what his hands and his stance do before, during and after care. The actor leads, the helper compresses beside him.
// Kept from the faults found on 2026-12-24: a medic who could not stand up any more after a treatment; pressure and a raised
// bag that went on while both hands were in another procedure; a dressing that went on though the casualty was far away.
MIS_free = {(unitPos player) == "Auto"};
MIS_yield = {player getVariable ["ACME_DP_ClinicalYield", false]};
MIS_inHold = {"directpressure" in toLowerANSI animationState player};
MIS_menuOff = {
    // (after bagging, compressions and the windows the medical menu opens again by design: closed as he would)
    if ([{!isNull (uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull])}, 2.5] call MIS_wait) then {closeDialog 0};
    true
};
MIS_stanceCheck = {
    params ["_id", "_after"];
    call MIS_menuOff;
    private _t = time; private _ok = [MIS_free, 5] call MIS_wait;
    [_id + ".stance", _ok, format ["%1 s after %2 his stance is '%3' (Auto = his own keys work), %4", (time - _t) toFixed 1, _after, unitPos player, animationState player]] call MIS_check;
};
// the helper, on the other side of the casualty
MIS_cprThere = {
    params ["_p"];
    [_p, 0.9, -1] call MIS_atSide; sleep 0.4;
    [_p, "body", "CPR"] call MIS_treat;
    [{player getVariable ["ACM_circulation_isPerformingCPR", false]}, 6] call MIS_wait
};
MIS_treatThere = {
    params ["_p", "_part", "_cls"];
    [_p, 0.9, -1] call MIS_atSide; sleep 0.4;
    _this call MIS_treat
};
MIS_cprStill = {player getVariable ["ACM_circulation_isPerformingCPR", false]};
MIS_cprStopThere = {
    player setVariable ["ACM_circulation_CPR_Loop", false]; player setVariable ["ACM_circulation_CPR_Cancel", true];
    private _r = [{!(player getVariable ["ACM_circulation_isPerformingCPR", false])}, 6] call MIS_wait;
    call MIS_menuOff;
    _r
};
// begin one of the holds of holds.sqf: "" or why not
MIS_take = {
    params ["_c", "_h"];
    private _w = [_c] call ((MISH get _h) select 0); if (isNil "_w") then {_w = ""};
    if ([{params ["_c", "_b"]; [_c] call _b}, 9, [_c, (MISH get _h) select 1]] call MIS_wait) exitWith {""};
    [_w, "it did not begin"] select (_w == "")
};
MIS_leave1 = {params ["_c", "_h"]; [_c] call ((MISH get _h) select 3); [{params ["_c", "_a"]; !([_c] call _a)}, 6, [_c, (MISH get _h) select 2]] call MIS_wait};
MIS_dressings = {params ["_p"]; private _n = 0; {{_n = _n + (_x param [1, 0])} forEach _y} forEach (_p getVariable ["ace_medical_bandagedWounds", createHashMap]); _n};

MISB = createHashMap;
MISB set ["dressing", ["dpx", {
    params ["_c", "_id"]; private _p = _c get "cas";
    [_p, 1] call MIS_atSide; [_p, "leftleg"] call MIS_freshWound; sleep 0.4;
    private _w = [_p, "leftleg", "FieldDressing"] call MIS_treat;
    if (_w != "") exitWith {_w};
    [_id, "a dressing"] call MIS_stanceCheck; ""
}]];
MISB set ["pressure", ["dpx", {
    params ["_c", "_id"];
    private _w = [_c, "dpx"] call MIS_take; if (_w != "") exitWith {_w};
    sleep 3; [_c, "dpx"] call MIS_leave1;
    [_id, "direct pressure"] call MIS_stanceCheck; ""
}]];
MISB set ["bagging", ["bvm", {
    params ["_c", "_id"];
    private _w = [_c, "bvm"] call MIS_take; if (_w != "") exitWith {_w};
    sleep 3; [_c, "bvm"] call MIS_leave1;
    [_id, "bagging"] call MIS_stanceCheck; ""
}]];
MISB set ["compressions", ["cpr", {
    params ["_c", "_id"];
    private _w = [_c, "cpr"] call MIS_take; if (_w != "") exitWith {_w};
    sleep 4; [_c, "cpr"] call MIS_leave1;
    [_id, "compressions"] call MIS_stanceCheck; ""
}]];
MISB set ["vehicle", ["dpx", {
    params ["_c", "_id"];
    private _w = [_c, "dpx"] call MIS_take; if (_w != "") exitWith {_w};
    sleep 2;
    ([_c] call (MISI get "pul")) params ["_in", "_what"];
    if (!_in) exitWith {_what};
    [_id + ".released", !(player getVariable ["ACME_DP_Active", false]), "the pressure is over once he sits in the vehicle"] call MIS_check;
    call MIS_getOut; sleep 1;
    [_id, "getting out of the vehicle he was put in while pressing"] call MIS_stanceCheck;
    ["MISS_del", [_c getOrDefault ["veh", objNull]], 5] call MIS_srv; ""
}]];
MISB set ["othercpr", ["cpr", {
    params ["_c", "_id"]; private _p = _c get "cas";
    private _w = [_c, "dpx"] call MIS_take; if (_w != "") exitWith {_w};
    [MIS_inHold, 6] call MIS_wait;
    private _on = ["helper", "MIS_cprThere", [_p], 25] call MIS_on;
    if (_on isNotEqualTo true) exitWith {[_c, "dpx"] call MIS_leave1; format ["the helper could not begin compressions: %1", _on]};
    // (the helper's own flag is set when he kneels down to it; the casualty is marked as compressed once his hands are on)
    private _t = time; private _y = [MIS_yield, 15] call MIS_wait; _t = time - _t;
    private _out = [{!(call MIS_inHold)}, 6] call MIS_wait;
    private _still = ["helper", "MIS_cprStill", [], 15] call MIS_on;
    [_id + ".waits", _y && {_out} && {_still isEqualTo true}, format ["while the helper compresses the pressure waits %1 after %2 s, he left the pressing pose %3 (%4), the helper still compresses %5",
        _y, _t toFixed 1, _out, animationState player, _still]] call MIS_check;
    [_id, "the helper took over with compressions"] call MIS_stanceCheck;
    ["helper", "MIS_cprStopThere", [], 25] call MIS_on;
    private _back = [{!(call MIS_yield) && {player getVariable ["ACME_DP_Active", false]}}, 12] call MIS_wait;
    [_id + ".resumes", _back, format ["after the compressions the pressure goes on %1, still pressing %2", _back, player getVariable ["ACME_DP_Active", false]]] call MIS_check;
    [_c, "dpx"] call MIS_leave1; ""
}]];
MISB set ["window", ["dpx", {
    params ["_c", "_id"];
    private _w = [_c, "dpx"] call MIS_take; if (_w != "") exitWith {_w};
    sleep 1;
    _w = [_c, "csl"] call MIS_take;
    if (_w != "") exitWith {[_c, "dpx"] call MIS_leave1; "chest seal window: " + _w};
    private _y = [MIS_yield, 4] call MIS_wait;
    [_id + ".waits", _y || {!(player getVariable ["ACME_DP_Active", false])}, format ["with the chest seal window open the pressure waits %1, active %2", _y, player getVariable ["ACME_DP_Active", false]]] call MIS_check;
    [_c, "csl"] call MIS_leave1; call MIS_menuOff;
    if (player getVariable ["ACME_DP_Active", false]) then {
        private _back = [{!(call MIS_yield)}, 12] call MIS_wait;
        [_id + ".resumes", _back, "the pressure goes on after the window is closed"] call MIS_check;
        [_c, "dpx"] call MIS_leave1;
    };
    [_id, "the window and the pressure"] call MIS_stanceCheck; ""
}]];
MISB set ["raisedbag", ["bag", {
    params ["_c", "_id"];
    private _w = [_c, "bag"] call MIS_take; if (_w != "") exitWith {_w};
    sleep 2;
    _w = [_c, "csl"] call MIS_take;
    if (_w != "") exitWith {[_c, "bag"] call MIS_leave1; "chest seal window: " + _w};
    private _down = [{!(player getVariable ["ACME_hang_Active", false])}, 5] call MIS_wait;
    [_id + ".down", _down, format ["the raised IV bag comes down for the chest seal window: %1", _down]] call MIS_check;
    [_c, "csl"] call MIS_leave1;
    if (!_down) then {[_c, "bag"] call MIS_leave1};
    [_id, "the window"] call MIS_stanceCheck; ""
}]];
// both sit in one vehicle: his pressure goes on after a dressing there (until 24 December it stayed paused)
MISB set ["seated", ["dpx", {
    params ["_c", "_id"]; private _p = _c get "cas";
    ([_c] call (MISI get "pul")) params ["_in", "_what"];
    if (!_in) exitWith {_what};
    if ((["MISS_seat", [_p, _c get "veh"], 8] call MIS_srv) isNotEqualTo true) exitWith {"the casualty did not get a seat"};
    [{!isNull objectParent _this}, 4, _p] call MIS_wait; sleep 1;
    private _w = [_p, "leftarm", "ACME_DirectPressure"] call MIS_treat;
    if !([{player getVariable ["ACME_DP_Active", false]}, 8] call MIS_wait) exitWith {format ["no pressure from the seat (%1)", _w]};
    sleep 1.5;
    [_id + ".holds", player getVariable ["ACME_DP_Active", false], "pressure is held from the seat beside him"] call MIS_check;
    [_p, "leftleg"] call MIS_freshWound;
    _w = [_p, "leftleg", "FieldDressing"] call MIS_treat;
    if (_w != "") exitWith {[_c, "dpx"] call MIS_leave1; call MIS_menuOff; call MIS_getOut; "from the seat: " + _w};
    private _back = [{!(call MIS_yield) && {!(player getVariable ["ACME_DP_TreatmentBusy", false])}}, 6] call MIS_wait;
    [_id + ".resumes", _back && {player getVariable ["ACME_DP_Active", false]}, format ["after a dressing (%1) the pressure goes on: %2", _w, _back]] call MIS_check;
    [_c, "dpx"] call MIS_leave1; call MIS_menuOff;
    call MIS_getOut; sleep 1;
    ["MISS_del", [_c getOrDefault ["veh", objNull]], 5] call MIS_srv; ""
}]];
// one bag held up by the arm leaves him his stance, also after care that has a kneel of its own
MISB set ["armbag", ["bag", {
    params ["_c", "_id"]; private _p = _c get "cas";
    private _w = [_c, "bag"] call MIS_take; if (_w != "") exitWith {_w};
    sleep 2;
    private _arm = (player getVariable ["ACME_hang_Pose", ""]) == "gesture";
    [_p, "head", 0.2] call MIS_freshWound;
    _w = [_p, "head", "FieldDressing"] call MIS_treat;
    if (_w != "") exitWith {[_c, "bag"] call MIS_leave1; "dressing on the head: " + _w};
    call MIS_menuOff;
    private _up = player getVariable ["ACME_hang_Active", false];
    if (_up && _arm) then {[_id + ".up", "a dressing on the head with the bag still up"] call MIS_stanceCheck};
    [_c, "bag"] call MIS_leave1;
    [_id, format ["the bag came down (held by the arm %1, still up after the dressing %2)", _arm, _up]] call MIS_stanceCheck; ""
}]];
// a casualty without backpack or plate carrier is held upright by hand: it lasts until he lets go, or until another medic
// needs the casualty flat (until 24 December it ended in its first half second and never counted)
MIS_upright = {
    params ["_p"];
    (player getVariable ["ACME_headElev_holding", []]) isNotEqualTo [] && {_p getVariable ["ACME_headElevated", false]}
        && {[_p] call ACME_fnc_headElevEffective} && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}
};
MIS_uprightText = {
    params ["_p"];
    format ["holding %1, raised %2, counts %3, continuous action %4, medic %5 at speed %6, casualty %7",
        (player getVariable ["ACME_headElev_holding", []]) isNotEqualTo [], _p getVariable ["ACME_headElevated", false], [_p] call ACME_fnc_headElevEffective,
        missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false], animationState player, (getAnimSpeedCoef player) toFixed 1, animationState _p]
};
MISB set ["upright", ["dpx", {
    params ["_c", "_id"]; private _p = _c get "cas";
    if ((["MISS_bare", [_p], 8] call MIS_srv) isNotEqualTo true) exitWith {"his vest and backpack did not come off"};
    [{vest _this == "" && {backpack _this == ""}}, 4, _p] call MIS_wait;
    [_p, 1] call MIS_atSide; sleep 0.4;
    private _w = [_p, "head", "ACME_ElevateHead"] call MIS_treat; if (_w != "") exitWith {_w};
    if !([MIS_upright, 10, [_p]] call MIS_wait) exitWith {[_id + ".holds", false, "it did not begin: " + ([_p] call MIS_uprightText)] call MIS_check; ""};
    sleep 8;
    [_id + ".holds", [_p] call MIS_upright, "eight seconds later: " + ([_p] call MIS_uprightText)] call MIS_check;
    [objNull, [["active", false]], false] call ACM_core_fnc_setContinuousActionState;      // (what his right click does)
    private _down = [{params ["_p"]; !(_p getVariable ["ACME_headElevated", false]) && {(player getVariable ["ACME_headElev_holding", []]) isEqualTo []}}, 8, [_p]] call MIS_wait;
    [_id + ".letgo", _down, "after he let go: " + ([_p] call MIS_uprightText)] call MIS_check;
    [_id, "holding him upright"] call MIS_stanceCheck;
    // (laying him down plays a little faster, on purpose, and ends by itself)
    [{getAnimSpeedCoef player == 1}, 8] call MIS_wait;
    [_id + ".moves", getAnimSpeedCoef player == 1, format ["his animation speed is %1 again", getAnimSpeedCoef player]] call MIS_check;
    // once more, and the helper begins compressions
    [{params ["_p"]; [_p, player] call ACME_fnc_headElevateCanStart}, 8, [_p]] call MIS_wait;
    _w = [_p, "head", "ACME_ElevateHead"] call MIS_treat; if (_w != "") exitWith {"the second time: " + _w};
    if !([MIS_upright, 10, [_p]] call MIS_wait) exitWith {[_id + ".again", false, "the second hold did not begin: " + ([_p] call MIS_uprightText)] call MIS_check; ""};
    sleep 2;
    [_p, "leftleg"] call MIS_freshWound;
    private _on = ["helper", "MIS_treatThere", [_p, "leftleg", "FieldDressing"], 25] call MIS_on;
    private _over = [{params ["_p"]; !(_p getVariable ["ACME_headElevated", false]) || {_p getVariable ["ACME_headElev_Suspended", false]}}, 6, [_p]] call MIS_wait;
    private _still = [_p] call MIS_upright;
    ["INFO", _id + ".helper", format ["the helper dressed his leg (%1): laid flat %2, still held %3; %4", _on, _over, _still, [_p] call MIS_uprightText]] call MIS_say;
    [objNull, [["active", false]], false] call ACM_core_fnc_setContinuousActionState;
    private _all = [{params ["_p"]; !(_p getVariable ["ACME_headElevated", false]) && {(player getVariable ["ACME_headElev_holding", []]) isEqualTo []}
        && {!(missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false])}}, 10, [_p]] call MIS_wait;
    [_id + ".over", _all, "at the end: " + ([_p] call MIS_uprightText)] call MIS_check;
    [_id + ".after", "the second hold"] call MIS_stanceCheck; ""
}]];
// the casualty is moved while a dressing goes on: far away (it stops and comes back) and a little (it goes on)
private _moved = {
    params ["_c", "_id", "_m"]; private _p = _c get "cas";
    [_p, 1] call MIS_atSide; sleep 0.4;
    [_p, "leftleg"] call MIS_freshWound;
    private _n0 = [_p] call MIS_dressings;
    private _has = {private _i = [player] call MIS_inv; private _k = 0; {if ("dressing" in _x) then {_k = _k + _y}} forEach _i; _k};
    private _i0 = call _has;
    if !([player, _p, "leftleg", "FieldDressing"] call ace_medical_treatment_fnc_canTreat) exitWith {"ACE does not offer the dressing"};
    [player, _p, "leftleg", "FieldDressing"] call ace_medical_treatment_fnc_treatment;
    if !([{!isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}, 2] call MIS_wait) exitWith {"no progress bar"};
    ["MISS_shift", [_p, _m], 5] call MIS_srv;
    private _t = time;
    [{isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}, 15] call MIS_wait; sleep 1.5;
    private _n1 = [_p] call MIS_dressings; private _i1 = call _has;
    private _txt = format ["casualty moved %1 m (now %2 m away); bar gone after %3 s, dressed wounds %4 to %5, dressings carried %6 to %7", _m, (player distance _p) toFixed 1, (time - _t - 1.5) toFixed 1, _n0, _n1, _i0, _i1];
    if (_m > 6) then {[_id + ".stops", _n1 == _n0 && {_i1 == _i0}, _txt] call MIS_check} else {[_id + ".goeson", _n1 > _n0 && {_i1 == _i0 - 1}, _txt] call MIS_check};
    [_id, "the dressing"] call MIS_stanceCheck; ""
};
MIS_movedBody = _moved;
MISB set ["farmoved", ["dpx", {params ["_c", "_id"]; [_c, _id, 60] call MIS_movedBody}]];
MISB set ["nearmoved", ["dpx", {params ["_c", "_id"]; [_c, _id, 1.5] call MIS_movedBody}]];

MIS_hands = {
    params ["_letter", "_cells", "_until"];
    {
        private _name = _x; private _id = format ["%1.%2", _letter, _name];
        if (time > _until) then {["SKIP", _id, "the block's time was over"] call MIS_say; continue};
        (MISB get _name) params ["_h", "_body"];
        private _c = createHashMapFromArray [["id", _id], ["hold", _h], ["int", "rel"], ["role", MIS_role], ["unit", player], ["cas", objNull], ["thing", objNull], ["cart", objNull], ["use", ""], ["loss", []], ["first", ""]];
        private _t = time;
        private _run = [_c, _h, _id, _body] spawn {
            params ["_c", "_h", "_id", "_body"];
            private _w = [_c, _h, "rel"] call MIS_cellSetup;
            if (_w == "") then {
                [{call MIS_free}, 4] call MIS_wait;
                if (!(call MIS_free)) then {["INFO", _id + ".before", format ["his stance was '%1' before the cell", unitPos player]] call MIS_say; player setUnitPos "AUTO"};
                _w = [_c, _id] call _body;
            };
            if (isNil "_w") then {_w = "the cell gave no answer"};
            if (_w != "") then {["SKIP", _id, _w] call MIS_say};
            _c set ["ended", true];
        };
        waitUntil {sleep 0.2; scriptDone _run || {time - _t > 90}};
        if !(_c getOrDefault ["ended", false]) then {if (!scriptDone _run) then {terminate _run}; ["SKIP", _id + ".end", "the cell's script stopped before its end"] call MIS_say};
        private _spot = _c getOrDefault ["spot", []];
        [_spot] call MIS_normal; [] call MIS_force;
        ["helper", "MIS_forceHere", [_spot], 40] call MIS_on;
        if (_spot isNotEqualTo []) then {["MISS_sweep", [_spot], 8] call MIS_srv};
        diag_log text format ["MISR|TIME|%1|%2 s", _id, (time - _t) toFixed 1];
    } forEach _cells;
};
