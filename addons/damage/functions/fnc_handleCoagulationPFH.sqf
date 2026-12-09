#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle coagulation (LOCAL)
 *
 * Arguments:
 * 0: Target <OBJECT>
 * 1: Coagulation was initiated by TXA <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_damage_fnc_handleCoagulationPFH;
 *
 * Public: No
 */

params ["_patient", ["_fromTXA", false]];

if (_patient getVariable [QGVAR(Coagulation_PFH), -1] != -1 || !(IS_BLEEDING(_patient))) exitWith {};

_patient setVariable [QGVAR(Coagulation_Active), true, true];

_patient setVariable [QGVAR(Coagulation_LastClotTime), CBA_missionTime];
_patient setVariable [QGVAR(Coagulation_NextAttempt), (CBA_missionTime + (9 + random 5))];

private _id = [{
    params ["_args", "_idPFH"];
    _args params ["_patient", ["_fromTXA", false]];

    // B400: also retire when the patient moved to another machine and hand over to the new owner
    // (ACME_hemo_resumeLoops), so two machines never clot the same wounds.
    if (!(alive _patient) || !(local _patient) || ((_patient getVariable [QGVAR(Coagulation_LastClotTime), -1]) + 120 < CBA_missionTime)) exitWith {
        _patient setVariable [QGVAR(Coagulation_PFH), -1];
        _patient setVariable [QGVAR(Coagulation_Active), false, true];
        [_idPFH] call CBA_fnc_removePerFrameHandler;
        if (alive _patient && {!local _patient}) then {["ACME_hemo_resumeLoops", [_patient], _patient] call CBA_fnc_targetEvent;};
    };

    if ((_patient getVariable [QGVAR(Coagulation_NextAttempt), 0]) > CBA_missionTime) exitWith {};

    private _plateletCount = _patient getVariable [QEGVAR(circulation,Platelet_Count), 3];
    private _clotStrength = (_patient getVariable ["ACME_coag_clotStrength", 1]) max 0.08 min 1.15;
    // B399 hemostasis: clots form at the wound and need no heartbeat, so there is no heart-rate or blood-volume
    // switch. Pressure decides which wounds a fresh clot can hold, shock breaks clots down as they form, and TXA
    // blocks that breakdown rather than making clots form faster. TXA does not stand in for platelets.
    ([_patient] call ACME_fnc_hemostasis) params ["_pressureF", "_pressureMaxSev", "_fibrinolysis", "_txaStab", "_map", "_txaCount"];

    private _interval = ((12 - (_txaCount + _plateletCount)) max 2) / (0.35 + (0.65 * _clotStrength));
    _patient setVariable [QGVAR(Coagulation_NextAttempt), CBA_missionTime + _interval];

    // B400: no clotting possible right now (platelets gone, or the lethal triad has crushed clot strength). Keep the
    // worker alive while the patient bleeds, so a transfusion, warming or calcium brings clotting back; before, it
    // timed out after 120 s and stayed off until a new wound event happened to restart it.
    if (_plateletCount < 1 || {_clotStrength < 0.10}) exitWith {
        if (IS_BLEEDING(_patient)) then {_patient setVariable [QGVAR(Coagulation_LastClotTime), CBA_missionTime];};
    };

    // The attempt happened but the forming clot was lysed. The worker is still trying, so it is not idle.
    if (random 1 < (0.6 * _fibrinolysis)) exitWith {
        _patient setVariable [QGVAR(Coagulation_LastClotTime), CBA_missionTime];
    };

    private _exit = true;

    // Clot capacity from platelets and clot strength (1 small, 2 medium, 3 large), then capped by pressure.
    private _capacityMax = [1, [2, 3] select (_plateletCount >= 2.5)] select (_plateletCount >= 1.5);
    _capacityMax = ((ceil (_capacityMax * (0.45 + (0.55 * _clotStrength)))) max 1) min _capacityMax;
    private _maximumWoundSeverity = _capacityMax min _pressureMaxSev;

    {
        private _openWounds = GET_OPEN_WOUNDS(_patient);
        private _openWoundsOnPart = _openWounds getOrDefault [_x, []];

        if (_openWoundsOnPart isEqualTo [] || [_patient, _x] call ACEFUNC(medical_treatment,hasTourniquetAppliedTo)) then {
            continue;
        };

        private _woundIndex = _openWoundsOnPart findIf {(_x select 1) > 0 && (_x select 2) > 0 && (((_x select 0) % 10) + 1) <= _maximumWoundSeverity};

        if (_woundIndex != -1) exitWith {
            [_patient, _x, 2, _maximumWoundSeverity] call FUNC(clotWoundsOnBodyPart);
            _patient setVariable [QGVAR(Coagulation_LastClotTime), CBA_missionTime];
            _exit = false;
        };

        // A wound the clot could seal at lower pressure: keep waiting, so falling pressure (shock, permissive
        // hypotension, arrest) lets it seal later without needing a new wound event to restart this worker.
        if (_exit && {_capacityMax > _maximumWoundSeverity}
            && {(_openWoundsOnPart findIf {(_x select 1) > 0 && (_x select 2) > 0 && (((_x select 0) % 10) + 1) <= _capacityMax}) != -1}) then {
            _patient setVariable [QGVAR(Coagulation_LastClotTime), CBA_missionTime];
            _exit = false;
        };
    } forEach ALL_BODY_PARTS_PRIORITY;

    if (_exit) exitWith {
        _patient setVariable [QGVAR(Coagulation_PFH), -1];
        _patient setVariable [QGVAR(Coagulation_Active), false, true];
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };
}, 1, [_patient]] call CBA_fnc_addPerFrameHandler;

_patient setVariable [QGVAR(Coagulation_PFH), _id];
