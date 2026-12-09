#include "script_component.hpp"

[QACEGVAR(medical_treatment,fullHealLocalMod), LINKFUNC(fullHealLocal)] call CBA_fnc_addEventHandler;
[QACEGVAR(medical_gui,updateInjuryListPart),   LINKFUNC(gui_updateInjuryListPart)] call CBA_fnc_addEventHandler;

if (isNil QGVAR(activePatients)) then {GVAR(activePatients) = [];};
if (isNil QGVAR(lastDiscovery)) then {GVAR(lastDiscovery) = -1;};

// A treated wound is the normal entry point into the infection-risk clock. Register it immediately
// rather than waiting for the periodic discovery fallback.
[QACEGVAR(medical_treatment,bandageLocal), {
    params ["_patient"];
    if (GVAR(infectionEnabled) && {local _patient} && {alive _patient}) then {
        GVAR(activePatients) pushBackUnique _patient;
    };
}] call CBA_fnc_addEventHandler;

// One worker per machine, never one long-lived PFH per casualty. Only active patients tick at the
// normal cadence. A slow discovery pass recovers locality migration/JIP and non-bandage wound paths.
if (isNil QGVAR(runtimePFH)) then {
    GVAR(runtimePFH) = [{
        // B407: this worker used to tick every active patient in one frame every 2 s (16 ms with 100 casualties)
        // and to look at every unit in the mission in one frame every 20 s. It now runs four times a second on an
        // eighth of the patients and an eightieth of the units, so each is still seen every 2 s and every 20 s.
        // The infection timeline is kept in mission time, so the slice a patient falls in does not matter.
        private _phase = ((missionNamespace getVariable [QGVAR(slicePhase), 0]) + 1) % 80;
        missionNamespace setVariable [QGVAR(slicePhase), _phase];
        private _active = GVAR(activePatients) select {!isNull _x && {alive _x}};

        if (!GVAR(infectionEnabled)) exitWith {
            // Clear any previously published infection drives once, then retire the registry.
            {
                if (local _x) then {[_x] call FUNC(handleInfectionPFH);};
            } forEach _active;
            GVAR(activePatients) = [];
        };

        private _kept = [];
        {
            if (local _x) then {
                private _due = _forEachIndex % 8 == _phase % 8;
                if (_due) then {[_x] call FUNC(handleInfectionPFH);};
                if (!_due || {(_x getVariable [QGVAR(Infection_Stage),0]) > 0}
                    || {(_x getVariable [QGVAR(Infection_EligibleTime),-1]) != -1}
                    || {_x getVariable [QGVAR(Sepsis_Permanent),false]}) then {
                    _kept pushBack _x;
                };
            };
        } forEach _active;
        _active = _kept;

        if (true) then {
            GVAR(lastDiscovery) = CBA_missionTime;
            {
                private _patient = _x;
                if (_forEachIndex % 80 == _phase && {local _patient} && {alive _patient} && {_patient isKindOf "CAManBase"}) then {
                    private _known = (_patient getVariable [QGVAR(Infection_Stage),0]) > 0
                        || {(_patient getVariable [QGVAR(Infection_EligibleTime),-1]) != -1}
                        || {_patient getVariable [QGVAR(Sepsis_Permanent),false]};
                    if (!_known) then {
                        // Stitched wounds are closed and cannot get infected, so they do not enroll a casualty.
                        ([_patient] call FUNC(getWoundCount)) params ["_c","_b","_w"];
                        _known = (_c + _b + _w) > 0;
                    };
                    if (_known) then {_active pushBackUnique _patient;};
                };
            } forEach allUnits;
        };

        GVAR(activePatients) = _active;
    }, 0.25, []] call CBA_fnc_addPerFrameHandler;
};
