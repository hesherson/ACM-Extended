/* Choose an oxygen donor in ACE's provider/patient treatment order. Loose ACM
   cylinders are ammo-bearing magazines in worn containers; EFAK may also hold
   a usable cylinder inside a kit. Retain its real donor for owner-local debit. */
params ["_medic", "_patient"];
private _source = objNull;
{
    // Either portable tank (M9 or D) with charge, loose or packed in an EFAK kit. ACME_fnc_oxygenTankCarried
    // applies the same rule ACM_breathing_fnc_useOxygenTankReserve debits by on the donor's owner, and it
    // only reads container contents, so it also answers for a donor that is not local.
    if (([_x] call ACME_fnc_oxygenTankCarried) != "") exitWith {_source = _x;};
} forEach ([_medic, _patient] call ACME_fnc_treatmentSupplyOrder);
_source
