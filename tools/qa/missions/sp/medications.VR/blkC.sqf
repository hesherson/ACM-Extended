/* Block C: every vial of the Narc Box pushed into a line, with the flush where the drug needs one.
   Then the long push with a typed time, and the push-dose epinephrine. */
private _res = ["vascular"] call compile preprocessFileLineNumbers "boxrun.sqf";
_res params ["_jobs", "_ctrl", "_times"];
// ---- a long push: 12 s typed in the field. The dose must come in slowly and be whole at the end ----
private _slow = (_jobs select {(_x select 0) == "Ondansetron"}) param [0, []];
if (_slow isEqualTo [] || {diag_tickTime > MED_blockEnd - 90}) then {["C slow push over 12 s", "SKIP", "no ondansetron vial or no time left"] call MED_check} else {
    private _u = _slow select 3;
    [["Ondansetron"] call ACME_fnc_vialClass, 1] call MED_add; [1] call MED_empties;
    private _id = ([_u, [[["Ondansetron", 2]]]] call MED_boxPrepare) select 0;
    private _a0 = [_u, "Ondansetron_IV"] call MED_admitted; private _t = CBA_missionTime;
    // the push runs in real seconds: at normal speed both clocks are the same
    1 call MED_setSpeed;
    MED_pushLog = [];
    [] spawn {
        private _t = diag_tickTime; private _f = diag_frameNo; private _seen = 0;
        while {diag_tickTime - _t < 30 && {_seen < 2}} do {
            private _job = missionNamespace getVariable ["ACME_HCMedPushJob", createHashMap];
            if (count _job > 0) then {_seen = 1} else {if (_seen == 1) then {_seen = 2}};
            MED_pushLog pushBack [(diag_tickTime - _t) toFixed 1, diag_frameNo - _f, (_job getOrDefault ["pushedMl", -1]) toFixed 2, _job getOrDefault ["pendingAcks", -1], _job getOrDefault ["stopReason", ""]];
            _f = diag_frameNo;
            uiSleep 1;
        };
    };
    private _r = [_u, _id, "vascular", "leftarm", 1, "12"] call MED_boxInject;
    ["C slow push over 12 s, second by second [time, frames, mL, answers open, end]", format ["%1", MED_pushLog]] call MED_info;
    private _s = CBA_missionTime - _t;
    [{([_u, "Ondansetron_IV"] call MED_admitted) >= _a0 + 3.9}, 3] call MED_wait;
    call MED_boxClose;
    private _got = ([_u, "Ondansetron_IV"] call MED_admitted) - _a0;
    ["C slow push over 12 s gives the whole dose once", (_r select 0) && {[_got, 4, 0.03] call MED_near}, format ["%1 mg of 4 arrived, %2 s for the whole step, %3", [_got, 3] call MED_r, round _s, _r select 1]] call MED_check;
    ["C slow push over 12 s takes its time", _s >= 11, format ["%1 s", round _s]] call MED_check;
    2 call MED_setSpeed;
};
// ---- push-dose epinephrine: 1 mL of the cardiac vial in a flush, then the 10 mcg action ----
private _pd = (_jobs select {(_x select 0) == "EpinephrineCardiac"}) param [0, []];
if (_pd isEqualTo []) then {["C push-dose epinephrine", "SKIP", "no cardiac epinephrine vial in the list"] call MED_check} else {
    private _u = _pd select 3;
    [["EpinephrineCardiac"] call ACME_fnc_vialClass, 1] call MED_add;
    private _f0 = [player, "ACME_SalineFlush_10"] call MED_stock;
    private _ok = false; isNil {_ok = [player] call ACME_fnc_epinephrinePrepare};
    uiSleep 0.4;
    ["C push-dose epinephrine is mixed from one flush", _ok && {(_f0 - ([player, "ACME_SalineFlush_10"] call MED_stock)) == 1}, format ["made %1, flushes %2 to %3", _ok, _f0, [player, "ACME_SalineFlush_10"] call MED_stock]] call MED_check;
    private _a0 = [_u, "Epinephrine_IV"] call MED_admitted;
    private _got = [];
    for "_i" from 1 to 2 do {
        private _r = [_u, "leftarm", "ACME_PushDoseEpi"] call MED_treat;
        [{([_u, "Epinephrine_IV"] call MED_admitted) >= _a0 + 0.0099 * _i}, 2] call MED_wait;
        _got pushBack (([_u, "Epinephrine_IV"] call MED_admitted) - _a0);
    };
    private _row = ((player getVariable ["ACME_narcStore", []]) select {(_x param [6, ""]) == "epiMixB12"}) param [0, []];
    ["C push-dose epinephrine gives 10 mcg each time, without a second flush", [_got select 0, 0.01, 0.05] call MED_near && {[_got select 1, 0.02, 0.05] call MED_near}, format ["%1 mg after one and two pushes, left in the syringe %2 mL", _got apply {_x toFixed 4}, (_row param [2, 0]) + (_row param [4, 0])]] call MED_check;
};
player setPosATL [3996, 3996, 0];
[(((MED_blockEnd - diag_tickTime - 25) max 10) * 3.6) min 620, 4] call MED_elapse;
call MED_evaluate;
{private _t = _times getOrDefault [_x select 0, -1]; if (_t >= 0) then {["C " + (_x select 0), _x select 0, _x select 3, _ctrl get (_x select 4), _t] call MED_special}} forEach _jobs;
["C controls got no drug", ((values _ctrl) select {(_x getVariable ["ace_medical_medications", []]) isNotEqualTo []}) isEqualTo [], "untreated casualties have an empty medication list"] call MED_check;
MED_finished = true;
