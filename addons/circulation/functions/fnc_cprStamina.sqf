#include "..\script_component.hpp"
// Return the resulting exhaustion fraction for ACE's effects callback.
// The only writers are the provider controller (Arma) and ACE's stamina
// tick (Advanced Fatigue). Never spend the observing client's reserves.
params ["_medic", "_start"];
if (!local _medic || {!(_medic isEqualTo ACE_player)} || {!alive _medic}) exitWith {0};
private _episode = missionNamespace getVariable [QGVAR(CPR_LocalSession), []];
if (count _episode != 3 || {(_episode select 0) isNotEqualTo _medic}) exitWith {0};
private _patient = _episode select 1;
private _epoch = _episode select 2;
if (isNull _patient || {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) != _epoch}
    || {(_patient getVariable [QACEGVAR(medical,CPR_provider), objNull]) isNotEqualTo _medic}
    || {_medic getVariable ["ACE_isUnconscious", false]}) exitWith {0};

private _rate = missionNamespace getVariable [QGVAR(cprStaminaRate), 0.25];
private _ace = missionNamespace getVariable [QACEGVAR(advanced_fatigue,enabled), false];
if (!(missionNamespace getVariable [QGVAR(cprDrainStamina), true]) || {_rate <= 0}
    || {!_ace && {!(isStaminaEnabled _medic)}}) exitWith {
    _medic setVariable [QGVAR(cprStaminaSample), [], false];
    0
};

private _now = CBA_missionTime;
private _sample = _medic getVariable [QGVAR(cprStaminaSample), []];
private _remaining = if (_ace) then {
    missionNamespace getVariable [QACEGVAR(advanced_fatigue,anReservePercentage), -1]
} else {
    1 - getFatigue _medic
};
if (_remaining < 0 || {_remaining > 1}) exitWith {0};
if (_start || {count _sample != 4} || {(_sample select 0) != _epoch} || {(_sample select 1) isNotEqualTo _ace}) exitWith {
    _medic setVariable [QGVAR(cprStaminaSample), [_epoch, _ace, _now, _remaining], false];
    0
};
private _dt = _now - (_sample select 2);
if (_dt <= 0) exitWith {0};

// Use the unit override ACE uses when it computes aerobic power. Weight
// includes ACE virtual mass. Normalize the two fitness factors around 1.
private _factor = 0;
if (_ace) then {
    private _performance = _medic getVariable [QACEGVAR(advanced_fatigue,performanceFactor), ACEGVAR(advanced_fatigue,performanceFactor)];
    private _mass = _medic getVariable [QACEGVAR(movement,totalLoad), loadAbs _medic];
    private _limit = getNumber (configFile >> "CfgInventoryGlobalVariable" >> "maxSoldierLoad");
    private _loadRatio = _mass / (_limit max 1);
    private _fitness = sqrt ((1 + _performance) * (1 + ACEGVAR(advanced_fatigue,recoveryFactor))) / 2;
    _factor = sqrt (1 + _loadRatio * ACEGVAR(advanced_fatigue,loadFactor)) / _fitness;
} else {
    _factor = (_medic getUnitTrait "staminaDrainCoef") max 0;
};
// Kneeling recovery would otherwise refill the bar faster than CPR spends
// it. Only constrain recovery inside this uninterrupted compression period.
// Other exertion can lower the real balance further. Never credit stamina.
private _cost = ((_rate * _factor) min 0.45) * _dt / 60;
private _next = ((_remaining min (_sample select 3)) - _cost) max 0;
if (_cost <= 0) then {_next = _remaining;};
_medic setVariable [QGVAR(cprStaminaSample), [_epoch, _ace, _now, _next], false];
if (_next >= _remaining) exitWith {0};
if (_ace) then {
    // Scale the live reserve by the fraction retained. This works with
    // different ATP capacities and never divides by an empty reserve.
    ACEGVAR(advanced_fatigue,anReserve) = ACEGVAR(advanced_fatigue,anReserve) * (_next / _remaining);
    ACEGVAR(advanced_fatigue,anReservePercentage) = _next;
} else {
    _medic setFatigue (1 - _next);
};
1 - _next
