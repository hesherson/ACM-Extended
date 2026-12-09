#include "..\script_component.hpp"
/*
 * Author: INFERNO, mavis
 * Chance that an infection takes hold during the current 30 s tick.
 * Returns 0 while the 1-hour eligibility window is still running.
 *
 * Each treated wound carries its own small hourly chance of infection. It is a real roll every tick,
 * not a counter that always fills up, so most casualties never get infected. Stitched wounds are closed
 * and no longer count. Antibiotic coverage (including an active course) lowers the chance to zero.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * Chance this tick, 0-1 <NUMBER>
 *
 * Example:
 * [player] call ACM_infection_fnc_getInfectionRisk;
 *
 * Public: No
 */

params ["_patient"];

private _eligibleTime = _patient getVariable [QGVAR(Infection_EligibleTime), -1];
// Restored mission-relative deadlines can be negative; only -1 means unset.
if (_eligibleTime == -1 || {CBA_missionTime < _eligibleTime}) exitWith {0};

([_patient] call FUNC(getWoundCount)) params ["_clotted", "_bandaged", "_wrapped"];

// Hourly chance per wound for each treatment state. A wound left to clot on its own is the dirtiest,
// a pressure-wrapped one the cleanest. Stitched wounds are closed and do not count.
private _mult = (GVAR(infectionRiskMultiplier) max 0)
    * (_patient getVariable ["ACM_burns_InfectionRiskMult", 1]); // burns weaken the skin barrier
private _perHour = [
    [_clotted,  0.10 * _mult],
    [_bandaged, 0.08 * _mult],
    [_wrapped,  0.05 * _mult]
];

// Probability that no wound gets infected over this 30 s tick, compounded per wound.
private _clean = 1;
{
    _x params ["_count", "_hourly"];
    if (_count > 0 && {_hourly > 0}) then {
        private _tick = 1 - ((1 - (_hourly min 0.95)) ^ (30 / 3600));
        _clean = _clean * ((1 - _tick) ^ _count);
    };
} forEach _perHour;

private _abLevel = [_patient] call FUNC(getAntibioticLevel);
private _abMultiplier = linearConversion [0, 1, _abLevel, 1, 0, true];

(1 - _clean) * _abMultiplier
