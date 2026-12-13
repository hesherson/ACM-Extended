// ACME eFAST (dev only): what the ultrasound should show at a place on this casualty's chest.
//   [patient, th, v] call ACME_fnc_efastState -> HashMap
// th, v = the place on the chest map (see ACME_fnc_efastUnder).
//
// Read-only on the patient: getVariable with a default and a type check on every read, nothing is written, no
// function of the mod is called. So it runs on any machine, on a unit the medical system never touched (he reads
// as a healthy man breathing 16 times a minute with a pulse of 80), on a dead or a null unit, and it never throws
// on a missing or malformed variable. Every variable, where the mod writes it and what it means is in
// _review/efast-dev/STATE_HOOKS.md; keep that file and this one in step.
//
// The model, kept simple on purpose (the casualty lies on his back):
//   - the mod keeps ONE pool of pleural air and ONE pool of pleural fluid, not one per side. The only side it
//     stores is the affected lung of ACM_breathing_Stethoscope_LungState [right, left]. Both pools are shown on
//     that side. While the mod has not picked a side, nothing is shown ("ptxSide" / "fluidSide" are "").
//   - air rises to the front: a place shows air when it is on that side, over the lung, and within 25 degrees +
//     80 degrees x fraction of the midline. A small pneumothorax is seen beside the sternum only, a full one all
//     the way round to the posterior axillary line.
//   - fluid sinks to the back and the base: it shows low and lateral on that side, from 75 degrees outward for a
//     trace down to 40 degrees for 1.5 l, and from the costal margin up 1 cm for a trace to 10 cm for 1.5 l.
//     Below the margin at those angles the probe looks up at it through the liver or the spleen.
//   - sliding = no air under the probe and a breath moves the chest (his own, a ventilator's, a bag's), and that
//     breath reaches this lung (a tube in the right main bronchus leaves the left lung still).
//   - lung pulse = no sliding, no air under the probe, a beating heart.
//
// Keys: "structure" "view" "side" "sliding" "lungPulse" "ptxFraction" "pleuralFluidL" "rr" "hr" "airUnderProbe"
// "fluidUnderProbe" "ptxSide" "fluidSide" "tension" "arrest" "ventilated" "mainstem", and from the map as it is:
// "line" "rib" "space" "organ" "lung" "cmUnderNotch".
// Pass 5 (sided lungs): "ptxR" "ptxL" (air 0..1 per side) "hemoR" "hemoL" (liters per side) "contR" "contL" (blast
// lung 0..1 per side) "ards" "aspiration" (0..1) "edemaL" (fluid overload, liters) "spots" (placed injuries,
// [[kind, th, dcm, radiusCm, severity], ...]). Sides come from acme_torso (ACME_fnc_tzSides / ACME_fnc_tzSpots)
// when that addon is loaded; without it the old single affected side is used. "ptxFraction" and "pleuralFluidL"
// now mean the amount on the probe's side.
params [["_patient", objNull, [objNull]], ["_th", 0, [0]], ["_v", 0, [0]]];

private _u = [_th, _v] call ACME_fnc_efastUnder;
private _view = _u get "view";
private _side = _u get "side";
private _lung = _u get "lung";
private _a = abs _th;
private _d = (ACME_EFAST_vN - _v) * 100;

// one guarded read: the default when there is no patient, no value, a value of another type, or not a number
private _none = isNull _patient;
private _get = {
    params ["_name", "_def"];
    if (_none) exitWith {_def};
    private _val = _patient getVariable [_name, _def];
    if (isNil "_val") exitWith {_def};
    if !(_val isEqualType _def) exitWith {_def};
    if (_val isEqualType 0 && {_val != _val}) exitWith {_def};
    _val
};
private _alive = !_none && {alive _patient};

// ---- pleural air: one pooled amount. ACME_ptx_state select 1 runs 0..32, but only its first 4 are size (the mod
// projects min(air, 4) into ACM_breathing_Pneumothorax_State; the rest is pressure reserve on the way to tension).
private _tension = ["ACM_breathing_TensionPneumothorax_State", false] call _get;
private _air = ((["ACM_breathing_Pneumothorax_State", 0] call _get) max 0) min 4;
private _ptx = ["ACME_ptx_state", []] call _get;
if ((count _ptx) == 9) then {
    private _m = _ptx select 1;
    if (_m isEqualType 0 && {_m == _m}) then {_air = _air max ((_m max 0) min 4);};
};
private _ptxFraction = if (_tension) then {1} else {_air / 4};

// ---- pleural fluid: one pooled amount in liters, the mod caps it at 1.5
private _fluid = ((["ACM_breathing_Hemothorax_Fluid", 0] call _get) max 0) min 1.5;

// ---- the side: the first lung the mod marks reduced (1) or absent (2), exactly as its own code picks it
// (breathing fnc_updateLungState.sqf:33). Crackles (3) are on both sides and say nothing about a side.
private _lungs = ["ACM_breathing_Stethoscope_LungState", [0, 0]] call _get;
private _hit = _lungs findIf {_x in [1, 2]};
private _hitSide = if (_hit == 0) then {"right"} else {["", "left"] select (_hit == 1)};
private _ptxSide = ["", _hitSide] select (_ptxFraction > 0);
private _fluidSide = ["", _hitSide] select (_fluid > 0);

// ---- per side (pass 5). acme_torso stores where each torso injury is; ACME_fnc_tzSides splits the pools by side.
// Without it (or on a bad answer) the pools sit on the one affected side, as before.
private _blast = ((["ACME_blastLung_State", 0] call _get) max 0) min 1;
private _sides = [
    [0, _ptxFraction] select (_ptxSide == "right"), [0, _ptxFraction] select (_ptxSide == "left"),
    [0, _fluid] select (_fluidSide == "right"), [0, _fluid] select (_fluidSide == "left"),
    _blast, _blast
];
if (!_none && {!isNil "ACME_fnc_tzSides"}) then {
    private _tz = [_patient] call ACME_fnc_tzSides;
    if (_tz isEqualType [] && {count _tz == 6} && {(_tz findIf {!(_x isEqualType 0) || {!(finite _x)}}) < 0}) then {
        _sides = [
            ((_tz select 0) max 0) min 1, ((_tz select 1) max 0) min 1,
            ((_tz select 2) max 0) min 1.5, ((_tz select 3) max 0) min 1.5,
            ((_tz select 4) max 0) min 1, ((_tz select 5) max 0) min 1
        ];
    };
};
_sides params ["_ptxR", "_ptxL", "_hemoR", "_hemoL", "_contR", "_contL"];
_ptxSide = ["", "right", "left", "both"] select (([0, 1] select (_ptxR > 0)) + ([0, 2] select (_ptxL > 0)));
_fluidSide = ["", "right", "left", "both"] select (([0, 1] select (_hemoR > 0)) + ([0, 2] select (_hemoL > 0)));
// the amount on the probe's own side (midline: the larger)
private _onRight = _side == "right";
private _onLeft = _side == "left";
_ptxFraction = [[_ptxR max _ptxL, _ptxR] select _onRight, _ptxL] select _onLeft;
private _fluidHereL = [[_hemoR max _hemoL, _hemoR] select _onRight, _hemoL] select _onLeft;

// ---- the other lung injuries ACM:E keeps
private _ards = ["ACME_blastLung_ARDS", false] call _get;
private _asp = 0;
private _aspSt = ["ACME_aspiration_State", []] call _get;
if (count _aspSt == 5 && {(_aspSt select 2) isEqualType 0} && {finite (_aspSt select 2)}) then {_asp = ((_aspSt select 2) max 0) min 1;} else {
    _asp = ((["ACME_aspiration_load", 0] call _get) max 0) min 1;
};
private _edema = ((["ACM_circulation_Overload_Volume", 0] call _get) max 0) min 6;
private _spots = [];
if (!_none && {!isNil "ACME_fnc_tzSpots"}) then {
    private _sp = [_patient] call ACME_fnc_tzSpots;
    if (_sp isEqualType []) then {
        {
            if (_x isEqualType [] && {count _x == 5} && {(_x select 0) isEqualType ""}
                && {((_x select [1, 4]) findIf {!(_x isEqualType 0) || {!(finite _x)}}) < 0}) then {_spots pushBack +_x;};
            if (count _spots >= 8) exitWith {};
        } forEach _sp;
    };
};

// ---- the heart. In arrest ace_medical_heartRate is 0, or 100..120 while somebody does CPR (compressions, not
// beats: core overrides fnc_updateHeartRate.sqf:60-67), so arrest reads 0 whatever the number says. Rhythms
// 1 asystole, 2 VF, 3 pulseless VT, 5 PEA do not perfuse (main script_macros.hpp:293-300).
private _arrest = ["ace_medical_inCardiacArrest", false] call _get;
private _hrRaw = ["ace_medical_heartRate", 80] call _get;
private _rhythm = ["ACM_circulation_Cardiac_RhythmState", 0] call _get;
private _hr = 0;
if (_alive && {!_arrest} && {!(_rhythm in [1, 2, 3, 5])} && {_hrRaw >= 1}) then {_hr = _hrRaw min 300;};

// ---- breaths that move the chest, the mod's own reading of it (acm_extended fn_respirationRate.sqf):
// a driving ventilator counts by its delivered rate, and not at all when no volume comes back; otherwise
// ACM_breathing_RespirationRate, which the casualty's owner already sets to the bag's rate while he is bagged and
// to 0 when the airway is shut (breathing fnc_updateRespirationRate.sqf:56-71); none in a tension pneumothorax
// or with more than 1.4 l of fluid (the Check Breathing rule); and no stale rate in arrest, under paralysis or
// with a pulse under 20 unless a bag is being squeezed right now.
private _ventOn = !((missionNamespace getVariable ["ACME_sys_vent", true]) isEqualTo false) && {["ACME_vent_driving", false] call _get};
private _bagging = false;
private _bagger = ["ACM_breathing_BVM_provider", objNull] call _get;
// the ventilator stands in this variable as the casualty himself: that is not a bag (core fnc_bvmActive.sqf:24)
if (!isNull _bagger && {!(_bagger isEqualTo _patient)} && {alive _bagger} && {!((_bagger getVariable ["ACE_isUnconscious", false]) isEqualTo true)}) then {
    private _fresh = missionNamespace getVariable ["ACME_bvm_manualFreshSec", 10];
    if !(_fresh isEqualType 0) then {_fresh = 10;};
    _bagging = (serverTime - (["ACME_bvm_lastBreathServer", -1e9] call _get)) < _fresh;
};
private _rr = 0;
if (_alive) then {
    if (_ventOn) then {
        if ((["ACME_vent_vte", 0] call _get) > 0) then {_rr = ["ACME_vent_effectiveRR", 0] call _get;};
    } else {
        if (!_tension && {(_hemoR + _hemoL) <= 1.4}) then {
            private _ownGone = _arrest || {_hrRaw < 20} || {["ACME_roc_paralyzed", false] call _get};
            if (!_ownGone || {_bagging}) then {
                // no vitals loop has run on an untouched unit: he breathes at his resting rate
                _rr = ["ACM_breathing_RespirationRate", ["ACM_core_TargetVitals_RespirationRate", 16] call _get] call _get;
                if (_bagging) then {_rr = _rr max (["ACME_bvm_rate", 0] call _get);};
            };
        };
    };
};
if (_rr < 1) then {_rr = 0;};
_rr = _rr min 80;
private _ventilated = (_ventOn && {_rr > 0}) || {_bagging};

// a tube past the carina goes down the right main bronchus (acm_extended fn_ettMainstemTick.sqf)
private _mainstem = (["ACME_ETT_Mainstem", false] call _get) && {["ACME_ETT_Inserted", false] call _get};

// ---- what the picture at this place shows
private _airHere = _ptxFraction > 0 && {_lung} && {_onRight || _onLeft} && {_a <= 25 + 80 * _ptxFraction};
private _ff = _fluidHereL / 1.5;
private _fluidHere = _fluidHereL > 0.05 && {_onRight || _onLeft} && {_a >= 75 - 35 * _ff}
    && {_d >= (_u get "cmMargin") - (1 + 9 * _ff)};
private _sliding = !_airHere && {_rr > 0} && {!(_mainstem && {_side == "left"})};
private _lungPulse = !_sliding && {!_airHere} && {_hr > 0};

private _bone = _u get "bone";
private _structure = (toUpper (_bone select [0, 1])) + (_bone select [1]);

createHashMapFromArray [
    ["structure", _structure],
    ["view", _view],
    ["side", _side],
    ["sliding", _sliding],
    ["lungPulse", _lungPulse],
    ["ptxFraction", _ptxFraction],
    ["pleuralFluidL", _fluidHereL],
    ["rr", _rr],
    ["hr", _hr],
    ["airUnderProbe", _airHere],
    ["fluidUnderProbe", _fluidHere],
    ["ptxSide", _ptxSide],
    ["fluidSide", _fluidSide],
    ["tension", _tension],
    ["arrest", _arrest],
    ["ventilated", _ventilated],
    ["mainstem", _mainstem],
    ["line", _u get "line"],
    ["rib", _u get "rib"],
    ["space", _u get "space"],
    ["organ", _u get "organ"],
    ["lung", _lung],
    ["cmUnderNotch", _u get "cmUnderNotch"],
    ["ptxR", _ptxR], ["ptxL", _ptxL], ["hemoR", _hemoR], ["hemoL", _hemoL], ["contR", _contR], ["contL", _contL],
    ["ards", _ards], ["aspiration", _asp], ["edemaL", _edema], ["spots", _spots]
]
