#include "..\script_component.hpp"
/*
 * Full definitive reset for ocular state.
 */
params ["_patient"];
TRACE_1("fullHealLocal",_patient);
if (isNull _patient || {!local _patient}) exitWith {};

// Take off a fitted shield and put back the NVG it displaced.
[_patient] call FUNC(removeEyeShieldLocal);

_patient setVariable [QGVAR(rotorExposure),nil];
_patient setVariable [QGVAR(dustExposure),nil];
_patient setVariable [QGVAR(nextDustRoll),nil];
_patient setVariable [QGVAR(structuralLastTick),-1,false];
// Every unit that spawns or respawns comes through here, and everybody who joins later gets what was sent for it. So only what
// differs goes out: whoever reads one of these assumes the same value.
{
    _x params ["_name","_value"];
    private _held = _patient getVariable _name;
    if (!isNil "_held" && {!(_held isEqualTo _value)}) then {_patient setVariable [_name,_value,true];};
} forEach [
    [QGVAR(dustInjuryLight),0],
    [QGVAR(dustInjuryHeavy),0],
    [QGVAR(eyeInjuries),[1,1]],
    [QGVAR(eyeInjurySevere),false],
    [QGVAR(ocularPermanent),false],
    [QGVAR(eyeShieldItem),""],
    [QGVAR(eyeShieldIndex),-1],
    [QGVAR(eyeShieldAppliedAt),-1]
];

if (hasInterface && {_patient isEqualTo ACE_player}) then {
    [] call FUNC(resetVisualEffects);
};

if (!isNil QGVAR(activePatients)) then {
    GVAR(activePatients) = GVAR(activePatients) - [_patient];
};
