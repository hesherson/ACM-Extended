/* B441: whether a casualty whose plate carrier was taken off is back on his own feet.
 *
 * ("ensure that Remove Plate Carrier truly removes the plate carrier until we want to put it back on. the state
 * should stay with the patient ... if we want to move, transfer or put someone on things like litter or sked, that it
 * does not glitch out and disappear", mavis 2026-12-12.)
 *
 * A removed carrier now stays off until someone uses Replace Plate Carrier. Waking up, being dragged, carried,
 * strapped to a litter or SKED, docked, lifted or loaded into a vehicle no longer puts it back. The one exception is
 * a casualty who gets up and stands or crouches by himself: he picks his own carrier back up (as ACM's Get Up does).
 *
 * Arguments: 0: casualty. Returns: bool.
 */
params [["_patient", objNull, [objNull]]];
if (isNull _patient || {!alive _patient}) exitWith {false};
if ((_patient getVariable ["ACE_isUnconscious", false]) || {_patient getVariable ["ace_medical_unconscious", false]}) exitWith {false};
if (!isNull objectParent _patient || {!isNull attachedTo _patient}) exitWith {false};
if (!isNull (_patient getVariable ["acme_sked_litter", objNull])) exitWith {false};
if ((_patient call ace_common_fnc_isBeingDragged) || {_patient call ace_common_fnc_isBeingCarried}) exitWith {false};
if ((_patient getVariable ["ACME_headElevated", false]) || {_patient getVariable ["ACME_headElev_Suspended", false]}) exitWith {false};
private _lying = _patient getVariable ["ACM_core_Lying_State", false];
if (if (_lying isEqualType true) then {_lying} else {_lying isEqualType 0 && {_lying > 0}}) exitWith {false};
(stance _patient) in ["STAND", "CROUCH"]
