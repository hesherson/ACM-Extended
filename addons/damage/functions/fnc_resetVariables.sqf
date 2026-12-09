#include "..\script_component.hpp"
/*
 * Author: Blue
 * Reset variables.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_damage_fnc_resetVariables;
 *
 * Public: No
 */

params ["_patient"];

_patient setVariable [VAR_WRAPPED_WOUNDS, createHashMap, true];
_patient setVariable [VAR_CLOTTED_WOUNDS, createHashMap, true];
_patient setVariable [VAR_INTERNAL_WOUNDS, createHashMap, true];

_patient setVariable [QGVAR(Coagulation_Active), false, true];
_patient setVariable [QGVAR(IBCoagulation_Active), false, true];
// B399: a full heal starts a new injury clock and forgets clot age; the rebleed watcher stops on no clots.
_patient setVariable ["ACME_hemo_injuredAt", -1, true];
_patient setVariable ["ACME_hemo_lastClotAt", nil, true];
_patient setVariable ["ACME_hemo_clotMAP", -1];
_patient setVariable ["ACME_hemo_cache", nil];
// B107: a full heal/respawn must never retain temporary hemostasis from an interrupted dressing.
_patient setVariable [QGVAR(BandageProgress), createHashMap, true];
