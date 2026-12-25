#include "..\script_component.hpp"
/*
 * ACME 1.3.0 infection stage transition.
 * The stage owns pathology only. Vitals are published as source-separated drives by the
 * locality-safe global infection worker and consumed by ACME's authoritative writers.
 */
params ["_patient", "_newStage"];
if (isNull _patient || {!local _patient} || {!(_newStage in [0, 1, 2, 3])}) exitWith {};

private _currentStage = _patient getVariable [QGVAR(Infection_Stage), 0];
if (_newStage == _currentStage) exitWith {};

_patient setVariable [QGVAR(Infection_Stage), _newStage, true];
private _stageTime = (GVAR(infectionStageTime) * 60) + (random 300);

switch (_newStage) do {
    case 0: {
        _patient setVariable [QGVAR(Infection_EligibleTime), -1, true];
        _patient setVariable [QGVAR(Infection_RiskAccumulator), 0, true];
        _patient setVariable [QGVAR(Infection_NextStageTime), -1, true];
        _patient setVariable [QGVAR(Fever_Offset), 0, true];
        _patient setVariable [QGVAR(Sepsis_Onset), -1, true];
        _patient setVariable [QGVAR(Infection_Site), "", true];
        // cured: a chest that was cut without antiseptic is clean now too
        {
            if (_patient getVariable [format ["ACME_thora_infection_%1", _x], false]) then {
                [_patient, _x, "infection", false] call ACME_fnc_thoraSideStateCommit;
            };
        } forEach ["left", "right"];
    };
    case 1: {
        if (_currentStage == 0 || {(_patient getVariable [QGVAR(Infection_Site), ""]) == ""}) then {
            // The infection starts in one wound. Pick the limb weighted by its clotted/bandaged/wrapped
            // wounds (same weights as the risk roll) so the medic sees it on that limb only.
            private _weights = ALL_BODY_PARTS apply {
                private _part = _x;
                private _w = 0;
                {_w = _w + 0.10 * (_x select 1)} forEach (GET_CLOTTED_WOUNDS(_patient)  getOrDefault [_part, []]);
                {_w = _w + 0.08 * (_x select 1)} forEach (GET_BANDAGED_WOUNDS(_patient) getOrDefault [_part, []]);
                {_w = _w + 0.05 * (_x select 1)} forEach (GET_WRAPPED_WOUNDS(_patient)  getOrDefault [_part, []]);
                if (_part == "body") then {
                    {
                        if (_patient getVariable [format ["ACME_thora_infection_%1", _x], false]) then {_w = _w + 0.10;};
                    } forEach ["left", "right"];
                };
                _w max 0
            };
            private _site = "";
            if ((selectMax _weights) > 0) then {_site = ALL_BODY_PARTS selectRandomWeighted _weights;};
            _patient setVariable [QGVAR(Infection_Site), _site, true];
        };
        _patient setVariable [QGVAR(Infection_NextStageTime), CBA_missionTime + _stageTime, true];
        _patient setVariable [QGVAR(Fever_Offset), 0.6, true];
        _patient setVariable [QGVAR(Sepsis_Onset), -1, true];
    };
    case 2: {
        _patient setVariable [QGVAR(Infection_NextStageTime), CBA_missionTime + _stageTime, true];
        _patient setVariable [QGVAR(Fever_Offset), 1.6, true];
        _patient setVariable [QGVAR(Sepsis_Onset), -1, true];
    };
    case 3: {
        _patient setVariable [QGVAR(Infection_NextStageTime), -1, true];
        _patient setVariable [QGVAR(Fever_Offset), 2.6, true];
        if ((_patient getVariable [QGVAR(Sepsis_Onset), -1]) == -1) then {
            _patient setVariable [QGVAR(Sepsis_Onset), CBA_missionTime, true];
        };
    };
};
