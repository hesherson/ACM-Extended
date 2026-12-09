#include "..\script_component.hpp"
/* Effective antibiotic coverage, using ACME's scalar/current-ACE compatibility boundary.
 * Ceftriaxone retains its own medication-record identity in the current fork.
 *
 * A real antibiotic dose covers far longer than the game's drug clock keeps it "in system", so a
 * dose that reaches working levels starts a course: full coverage (1.0) for
 * infectionAntibioticCourseMinutes after it was first seen. A new dose after the course ends starts
 * a new course. Only the patient's owner writes the course; other machines just read it.
 */
params ["_patient"];

private _coverage = 0;
{
    _coverage = _coverage + ([_patient, _x, false] call ACME_fnc_medicationCountCompat);
} forEach ["Ertapenem_IV", "Ertapenem", "Ceftriaxone_IV", "Ceftriaxone", "Moxifloxacin"];
_coverage = _coverage max 0 min 2;

private _now = CBA_missionTime;
private _courseUntil = _patient getVariable [QGVAR(Antibiotic_CourseUntil), -1];
if (_coverage >= 0.5 && {_courseUntil < _now} && {local _patient}) then {
    _courseUntil = _now + ((missionNamespace getVariable [QGVAR(antibioticCourseMinutes), 60]) max 1) * 60;
    _patient setVariable [QGVAR(Antibiotic_CourseUntil), _courseUntil, true];
};
if (_courseUntil >= _now) then {_coverage = _coverage max 1;};

_coverage
