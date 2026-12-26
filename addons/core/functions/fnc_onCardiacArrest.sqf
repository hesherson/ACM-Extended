#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle patient cardiac arrest event. (LOCAL)
 *
 * Arguments:
 * 0: Patient <OBJECT>
 * 1: In Cardiac Arrest <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, true] call ACM_core_fnc_onCardiacArrest;
 *
 * Public: No
 */

params ["_patient", "_active"];
private _acmeBinding = "NA4:onCardiacArrest";
if (_patient getVariable ["ACME_clinicalRestoring", false]) exitWith {};

[_patient, _active] call ACME_fnc_seizureArrestTrack;

if ((_patient getVariable [QEGVAR(circulation,Cardiac_RhythmState), ACM_Rhythm_Sinus]) == ACM_Rhythm_Asystole || !_active) exitWith {};

// ACE announces an arrest that is already running once more when the casualty passes to another machine
// (ace_medical_statemachine_fnc_localityChangedEH). Taken for a new one, a heart in ventricular fibrillation got its pulse
// back with nobody treating it, or its rhythm was drawn again. A new arrest has no start time yet, or asks for another
// rhythm than the one that is there (an asystole asked for waits behind a PEA for as long as that lasts).
private _rhythm = _patient getVariable [QEGVAR(circulation,Cardiac_RhythmState), ACM_Rhythm_Sinus];
if (_rhythm in [ACM_Rhythm_VF, ACM_Rhythm_PVT, ACM_Rhythm_PEA]
    && {_rhythm == ACM_Rhythm_PEA || {(_patient getVariable [QEGVAR(circulation,CardiacArrest_TargetRhythm), ACM_Rhythm_Sinus]) in [ACM_Rhythm_Sinus, _rhythm]}}
    && {!isNil {_patient getVariable QEGVAR(circulation,CardiacArrest_Time)} || {!isNil {_patient getVariable QEGVAR(circulation,ReversibleCardiacArrest_Time)}}}) exitWith {
    [_patient, true] call EFUNC(circulation,handleCardiacArrest);
};

[_patient] call EFUNC(circulation,updateCirculationState);

if (!(GET_CIRCULATIONSTATE(_patient)) || (GET_BLOOD_VOLUME(_patient) < ACM_REVERSIBLE_CA_BLOODVOLUME)) then {
    [QEGVAR(circulation,handleReversibleCardiacArrest), [_patient], _patient] call CBA_fnc_targetEvent;
    _patient setVariable [QEGVAR(circulation,CardiacArrest_Time), CBA_missionTime, true];
} else {
    if ((IS_OVERDOSED(_patient) || random 1 < EGVAR(circulation,cardiacArrestChance)) || (_patient getVariable [QEGVAR(circulation,CardiacArrest_TargetRhythm), ACM_Rhythm_Sinus]) != ACM_Rhythm_Sinus) then {
        [QEGVAR(circulation,handleCardiacArrest), _patient] call CBA_fnc_localEvent;
        _patient setVariable [QEGVAR(circulation,CardiacArrest_Time), CBA_missionTime, true];
    } else {
        [_patient] call FUNC(handleKnockOut);
        [QEGVAR(circulation,attemptROSC), _patient] call CBA_fnc_localEvent;
    };
};
