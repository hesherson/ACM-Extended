#include "..\script_component.hpp"
/*
 * Tells the other machines about the drugs a drip has brought into a casualty.
 * A push is sent at once where it is given. A drip brings a sample every three seconds, and with each of them the whole
 * list went to everybody, longer every time. Now it goes out at once when the drip starts and when it ends (bag empty,
 * taken off, stopped), and every ten seconds in between (ACME_medicationListNetInterval). What had to wait goes out by
 * itself after that time, so the last sample always arrives (B451).
 * Only his own machine counts with the list. The others look at it for a few checks (is the chest numb, how well does he
 * take the tube, may he be evacuated), and a sample a few seconds old has hardly begun to act. The machine that loses him
 * sends its list as well (fnc_sendVitals).
 *
 * Arguments:
 * 0: patient, local <OBJECT>
 * 1: drug of the drip that was just given, "" for none <STRING>
 * 2: whether it may wait; false sends what still waits now <BOOL>
 * Returns: nothing
 * Example: [_patient, "Propofol_IV", true] call ACM_core_fnc_sendMedications
 */
params ["_patient", ["_class", ""], ["_mayWait", false]];
if (isNull _patient || {!local _patient}) exitWith {};
if (_mayWait) then {_patient setVariable [QGVAR(MedicationsWait), true];};
if !(_patient getVariable [QGVAR(MedicationsWait), false]) exitWith {};
if (_class != "") then {
    private _drips = +(_patient getVariable [QGVAR(DripSampleAt), createHashMap]);
    // (none of this drug for ten seconds: the drip starts, or runs again)
    if (CBA_missionTime - (_drips getOrDefault [_class, -100]) > 10) then {_mayWait = false;};
    _drips set [_class, CBA_missionTime];
    _patient setVariable [QGVAR(DripSampleAt), _drips];
};
private _left = (_patient getVariable [QGVAR(MedicationsSentAt), -100])
    + (missionNamespace getVariable ["ACME_medicationListNetInterval", 10]) - CBA_missionTime;
if (_mayWait && {_left > 0}) exitWith {
    // (the time it is due, not a mark: at a respawn the new body gets a copy, and the one that waits belongs to the old body)
    if ((_patient getVariable [QGVAR(MedicationsLaterAt), -1]) > CBA_missionTime) exitWith {};
    _patient setVariable [QGVAR(MedicationsLaterAt), CBA_missionTime + _left];
    [{_this call FUNC(sendMedications);}, [_patient], _left] call CBA_fnc_waitAndExecute;
};
_patient setVariable [QGVAR(MedicationsWait), false];
_patient setVariable [QGVAR(MedicationsSentAt), CBA_missionTime];
{
    private _value = _patient getVariable _x;
    if (!isNil "_value") then {_patient setVariable [_x, _value, true];};
} forEach [VAR_MEDICATIONS, "ACME_medicationAdmitted", "ACME_medicationGenerations"];
