/* The vehicle a casualty is in: the one he sits in, or the one whose cabin floor his litter stands on. He hangs on the
 * vehicle there and has no seat, so objectParent alone says he is outside. Until 2026-12-24 a casualty flown on the floor
 * got no aircraft power for his ventilator, no cabin chill, his brain went on herniating as if nobody evacuated him, the
 * Personal Aid Kit stayed refused, and loading him tore out the IV of a bag somebody held up.
 * Arguments: 0: casualty.
 * Returns: OBJECT (objNull: in none)
 */
params [["_patient", objNull, [objNull]]];
private _seat = objectParent _patient;
if (!isNull _seat) exitWith {_seat};
private _litter = _patient getVariable ["acme_sked_litter", objNull];
if (isNull _litter) exitWith {objNull};
_litter getVariable ["acme_sked_inVehicle", objNull]
