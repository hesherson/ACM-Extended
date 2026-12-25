/* Retire both an in-progress charge and its completed, patient-bound authorization. The machine of the casualty spends only
   the completed one: the medic may have begun the next charge while the shock was on its way. */
params ["_o", ["_begun", true]];
if (isNull _o) exitWith {};
if (_begun) then { _o setVariable ["acme_tempusls_charging", [], true] };
_o setVariable ["acme_tempusls_charge", [], true];
_o setVariable ["acme_tempusls_armed", false, true];
