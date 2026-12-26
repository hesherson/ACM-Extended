#include "..\script_component.hpp"
/*
 * Author: Blue
 * Reset CBRN variables to default values. (LOCAL)
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_CBRN_fnc_resetVariables;
 *
 * Public: No
 */

params ["_patient"];

// Every respawn comes through here, with chemical hazards switched off too, and everybody who joins later gets what was sent. So
// only what he holds and what differs goes out: whoever reads one of these assumes the same value.
private _fnc_reset = {
    params ["_name", "_value"];
    private _held = _patient getVariable _name;
    if (!isNil "_held" && {!(_held isEqualTo _value)}) then {_patient setVariable [_name, _value, true];};
};
// (these go out in steps, so the others may hold something else than he does)
private _fnc_resetStepped = {
    params ["_name", "_value"];
    if (!isNil {_patient getVariable _name}) then {[_patient, _name, _value] call ACME_fnc_setVarNet;};
};

{_x call _fnc_reset;} forEach [
    [QGVAR(Exposed_State), false],
    [QGVAR(Exposed_External_State), false],
    [QGVAR(Contaminated_State), false],
    [QGVAR(BreathingAbility_State), 1],
    [QGVAR(BreathingAbility_Increase_State), 1],
    [QGVAR(EyesWashed), false],
    [QGVAR(AirwaySpasm), false],
    [QGVAR(Chemical_Chlorine_Blindness), false],
    [QGVAR(Chemical_Lewisite_Blindness), false],
    [QGVAR(IsImmune), false],
    [QGVAR(Detector_State), false],
    [QGVAR(Detector_Alarm_State), true]
];
{_x call _fnc_resetStepped;} forEach [
    [QGVAR(Filter_State), DEFAULT_FILTER_CONDITION],
    [QGVAR(AirwayInflammation), 0],
    [QGVAR(SkinIrritation), [0,0,0,0,0,0]],
    [QGVAR(LungTissueDamage), 0],
    [QGVAR(CapillaryDamage), 0]
];

_patient setVariable [QGVAR(Chemical_Sarin_NextShake), -1];
// ACME's shared seizure state machine consumes this severe nerve-agent cause flag. CBRN reset must release it.
if (_patient getVariable ["ACME_sarinSeizureCause", false]) then {
    _patient setVariable ["ACME_sarinSeizureCause", false, true];
};
_patient setVariable [QGVAR(Detector_Exposure_Severity), 0];

// An AI gets the skill back that gas took: after a respawn nothing runs any more that would (initHazardUnit).
private _skill = _patient getVariable QGVAR(AISkill_BeforeGas);
if (!isNil "_skill") then {
    _patient setSkill _skill;
    _patient setVariable [QGVAR(AISkill_BeforeGas), nil, true];
};

[_patient, false] call FUNC(setBlind);
// Only his own picture: a blinded player saw again when one of his AI was healed. (At a respawn ACE_player can still be the dead body.)
if (hasInterface && {_patient isEqualTo ACE_player || {!alive ACE_player}}) then {
    [] call FUNC(clearBlindEffect);
};

{
    private _category = _x;

    {
        private _hazardType = format ["%1_%2", _category, _x];
        [(format ["ACM_CBRN_%1_Buildup", toLower _hazardType]), 0] call _fnc_resetStepped;
        [(format ["ACM_CBRN_%1_Buildup_Threshold", toLower _hazardType]), -1] call _fnc_reset;
        _patient setVariable [(format ["ACM_CBRN_%1_Exposed_State", toLower _hazardType]), false];
        _patient setVariable [(format ["ACM_CBRN_%1_Exposed_External_State", toLower _hazardType]), false];
        _patient setVariable [(format ["ACM_CBRN_%1_Contaminated_State", toLower _hazardType]), false];
        [(format ["ACM_CBRN_%1_WasExposed", toLower _hazardType]), false] call _fnc_reset;
    } forEach _y;
} forEach GVAR(HazardType_List);
