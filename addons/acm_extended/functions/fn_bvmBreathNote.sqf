/* The rate a casualty is bagged at, from the breaths themselves (manual breaths, 2026-11-27).
 *   [patient] call ACME_fnc_bvmBreathNote            a breath was just accepted (on the casualty's owner)
 *   [patient, true] call ACME_fnc_bvmBreathNote      -> breaths a minute now (0 when none came in the last 20 s)
 * The rate is three times the breaths of the last 20 s: one every 6 s reads 9-12, a click every 1.23 s reads 48,
 * and it falls to 0 within 20 s of the last squeeze. Before, the rate read 10 whenever a bag was on the face.
 * Kept on the casualty, on his owner's machine (the respiration rate is worked out there).
 */
params [["_patient", objNull, [objNull]], ["_read", false, [false]]];
if (isNull _patient) exitWith {0};
private _now = CBA_missionTime;
private _times = (_patient getVariable ["ACME_bvm_breathTimes", []]) select {_x > _now - 20 && {_x <= _now}};
if (!_read) then {_times pushBack _now;};
_patient setVariable ["ACME_bvm_breathTimes", _times, false];
3 * (count _times)
