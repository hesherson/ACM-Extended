#include "..\script_component.hpp"
/*
 * Clear infection state. Legacy per-patient PFHs are retired for hot-reload compatibility.
 */
params ["_patient"];
if (isNull _patient || {!local _patient}) exitWith {};

private _infectionPFH = _patient getVariable [QGVAR(Infection_PFH), -1];
if (_infectionPFH != -1) then {[_infectionPFH] call CBA_fnc_removePerFrameHandler;};
private _sepsisPFH = _patient getVariable [QGVAR(Sepsis_PFH), -1];
if (_sepsisPFH != -1) then {[_sepsisPFH] call CBA_fnc_removePerFrameHandler;};

// Every unit that spawns or respawns comes through here, and everybody who joins later gets what was sent for it. So only what
// it already holds is put back: whoever reads one of these assumes the same value.
{
    _x params ["_name","_value","_public"];
    if (!isNil {_patient getVariable _name}) then {
        if (_public && {_value isEqualType 0}) then {
            // (the drives go out in steps: this knows what the others hold)
            [_patient,_name,_value,0,0] call ACME_fnc_setVarNetApprox;
        } else {
            if !((_patient getVariable _name) isEqualTo _value) then {_patient setVariable [_name,_value,_public];};
        };
    };
} forEach [
    [QGVAR(Infection_PFH),-1,false],
    [QGVAR(Sepsis_PFH),-1,false],
    [QGVAR(Infection_Stage),0,true],
    [QGVAR(Infection_Site),"",true],
    [QGVAR(CheckWound_Last),createHashMap,true],
    [QGVAR(Infection_EligibleTime),-1,true],
    [QGVAR(Infection_RiskAccumulator),0,true],
    [QGVAR(Infection_NextCheck),0,true],
    [QGVAR(Infection_NextStageTime),-1,true],
    [QGVAR(Infection_TreatmentAccumulator),0,true],
    [QGVAR(Fever_Offset),0,true],
    [QGVAR(Sepsis_Onset),-1,true],
    [QGVAR(Sepsis_NextPain),0,true],
    [QGVAR(Sepsis_Severity),0,true],
    [QGVAR(Sepsis_Permanent),false,true],
    [QGVAR(HR_Adjust),0,true],
    [QGVAR(RR_Adjust),0,true],
    [QGVAR(Resistance_Delta),0,true],
    [QGVAR(Metabolic_Demand),1,true],
    [QGVAR(EffectiveVolumeDeficitL),0,true],
    [QGVAR(Coag_Mult),1,true]
];

if (!isNil QGVAR(activePatients)) then {
    GVAR(activePatients) = GVAR(activePatients) - [_patient];
};
