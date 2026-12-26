/* Are a medic and a casualty in one place, as far as vehicles go: both on foot, both in the same vehicle, or the one in a
 * seat and the other on a litter on that vehicle's floor? He hangs on the vehicle there and sits in no seat. Until
 * 2026-12-24 most treatments compared the two seats only: the LifePak's pads and the oxygen mask came off a casualty on a
 * litter as soon as the medic sat down beside him in the helicopter, and pulse, airway and IV care were refused.
 * It says nothing about the distance of two on foot (ACME_fnc_patientInteractionDistance).
 * Arguments: 0: medic, 1: casualty.
 * Returns: BOOL
 */
params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]]];
if (isNull _medic || {isNull _patient}) exitWith {false};
private _seat = objectParent _medic;
private _patientSeat = objectParent _patient;
if (_seat isEqualTo _patientSeat) exitWith {true};
if (!isNull _seat && {!isNull _patientSeat}) exitWith {false};
if (!isNull _seat && {(attachedTo _patient) isEqualTo _seat}) exitWith {true};
[_medic, _patient, 5] call ACME_fnc_patientInteractionContact
