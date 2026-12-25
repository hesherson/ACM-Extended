#include "..\script_component.hpp"
/*
 * What is the same for every treatment of this casualty by this medic in this frame.
 * An open menu asks for some 1200 pairs of treatment and body part in one frame. Training, weapon, supplies, water and
 * access to a corpse do not change between them, so they are looked at once. In the next frame, or for another medic or
 * casualty, a new list is begun: nothing here is ever older than the frame.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * 0: Frame, 1: Medic, 2: Patient
 * 3: Admission by treatment, see canTreatCached <HASHMAP>
 * 4: Everything but the condition by treatment, see canTreat <HASHMAP>
 * 5: Is a person <BOOL>, 6: Zeus <BOOL>, 7: Training 0 to 2 <ARRAY of BOOL>
 * 8: Weapon check, for examinations and for the rest <ARRAY>, 9: Supplies within reach <ARRAY> (0 = not looked at yet)
 * 10: Swimming <BOOL>, 11: Access to a corpse, see canTreatCached (0 = alive, or not looked at yet)
 *
 * Public: No
 */
params ["_medic", "_patient"];

private _memo = missionNamespace getVariable [QGVAR(treatmentMemo), [-1]];
if ((_memo select 0) == diag_frameNo && {(_memo select 1) isEqualTo _medic} && {(_memo select 2) isEqualTo _patient}) exitWith {_memo};

_memo = [
    diag_frameNo, _medic, _patient,
    createHashMap,
    createHashMap,
    _patient isKindOf "CAManBase",
    _medic isEqualTo player && {!isNull findDisplay 312},
    [0, 1, 2] apply {[_medic, _x] call ACEFUNC(medical_treatment,isMedic)},
    [0, 0],
    0,
    _medic call ACEFUNC(common,isSwimming),
    0
];
GVAR(treatmentMemo) = _memo;
_memo
