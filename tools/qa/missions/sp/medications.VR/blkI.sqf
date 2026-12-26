// Block I: what the player sees and feels himself after a dose, and that it ends again with the drug. The others test
// casualties: ACE and ACM draw these only on the screen of the one who got the dose (ACE_player).
private _records = {player getVariable ["ace_medical_medications", []]};
// the drug is over: every dose in him is as old as it gets
private _over = {
    private _r = +(player getVariable ["ace_medical_medications", []]);
    {_x set [1, (_x select 1) - (_x select 3) - 60];} forEach _r;
    player setVariable ["ace_medical_medications", _r, true];
};
private _clean = {
    player setVariable ["ace_medical_medications", [], true];
    [player] call ace_medical_treatment_fnc_fullHealLocal;
    uiSleep 1;
};
private _pfh = {player getVariable ["ACM_circulation_AnestheticEffect_PFH", -1]};
private _absorbed = {player getVariable ["ACM_circulation_AnestheticEffect_Ketamine_Absorbed", false]};
private _seen = {ppEffectEnabled ACM_core_ppAnestheticEffect_chrom};
private _state = {format ["worker %1, absorbed %2, drawn %3, doses %4, unconscious %5", call _pfh, call _absorbed, call _seen, count (call _records), player getVariable ["ACE_isUnconscious", false]]};
[{!isNull ACE_player && {ACE_player isEqualTo player}}, 20] call MED_wait;
call _clean;
["the player's view is clear at the start", (call _pfh) == -1 && {!(call _seen)}, call _state] call MED_check;

// 1. ketamine for pain, twice: the blur comes, ends with the drug, and the second dose starts from the beginning
{
    [player, "LeftArm", "Ketamine_IV", _x, true] call ace_medical_treatment_fnc_medicationLocal;
    private _began = [{(call _pfh) != -1 && _seen}, 8] call MED_wait;
    [format ["ketamine, dose %1: the view swims", _forEachIndex + 1], _began && {!(call _absorbed)}, call _state] call MED_check;
    private _in = [_absorbed, 40] call MED_wait;
    [format ["ketamine, dose %1: absorbed", _forEachIndex + 1], _in, call _state] call MED_check;
    call _over;
    private _t = diag_tickTime;
    private _gone = [{(call _pfh) == -1}, 20] call MED_wait;
    private _clear = [{!(call _seen)}, 20] call MED_wait;
    [format ["ketamine, dose %1: the view clears when the drug is gone", _forEachIndex + 1], _gone && _clear && {!(call _absorbed)},
        format ["%1 after %2 s", call _state, round (diag_tickTime - _t)]] call MED_check;
    call _clean;
} forEach [0.3, 0.3];

// 2. lidocaine under the skin: no absorption to wait for, the worker ends a minute after the dose at the earliest
[player, "LeftArm", "Lidocaine", 1, false] call ace_medical_treatment_fnc_medicationLocal;
private _began = [{(call _pfh) != -1}, 8] call MED_wait;
if (_began) then {
    uiSleep 3; call _over;
    private _early = (call _pfh) != -1;
    private _t = diag_tickTime;
    private _gone = [{(call _pfh) == -1}, 75] call MED_wait;
    private _clear = [{!(call _seen)}, 20] call MED_wait;
    ["lidocaine: the view clears when the drug is gone", _gone && _clear, format ["%1 after %2 s (still on just after: %3)", call _state, round (diag_tickTime - _t), _early]] call MED_check;
} else {["lidocaine: the view clears when the drug is gone", _began, "no effect began: " + (call _state)] call MED_check;};
call _clean;

// 3. sarin shakes the aim, midazolam steadies it (ACE works the sway out twice a second)
private _sway = {uiSleep 1.3; getCustomAimCoef player};
private _rest = call _sway;
player setVariable ["ACM_CBRN_Chemical_Sarin_Buildup", 20];
private _shaky = call _sway;
[player, "LeftArm", "Midazolam", 10, false, false] call ace_medical_treatment_fnc_medicationLocal;
private _r = +(call _records);
{_x set [1, (_x select 1) - (_x select 2)];} forEach _r;   // (at its height)
player setVariable ["ace_medical_medications", _r, true];
player setVariable ["ACM_CBRN_Chemical_Sarin_Buildup", 20];
private _calm = call _sway;
private _count = [player, "Midazolam", false] call ace_medical_status_fnc_getMedicationCount;
player setVariable ["ACM_CBRN_Chemical_Sarin_Buildup", 0];
["sarin shakes the aim, midazolam steadies it", _shaky > _rest + 0.5 && {_count > 0.95} && {_calm < _shaky - 0.5},
    format ["sway x%1 at rest, x%2 with sarin, x%3 with midazolam (effect %4)", _rest toFixed 2, _shaky toFixed 2, _calm toFixed 2, _count toFixed 2]] call MED_check;
call _clean;
MED_finished = true;
