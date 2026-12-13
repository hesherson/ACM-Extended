/* Stable B183: eligibility for the persistent manual plate-carrier chest-access lease. */
params [
    ["_medic", objNull, [objNull]],
    ["_patient", objNull, [objNull]],
    ["_restore", false, [false]]
];

if (isNull _medic || {isNull _patient} || {!(_patient isKindOf "CAManBase")}) exitWith {false};
if (_medic isEqualTo _patient) exitWith {false};
if (!(alive _medic)) exitWith {false};
if (!([_medic] call ace_common_fnc_isAwake)) exitWith {false};

private _state = _patient getVariable ["ACME_manualPlateCarrierState", ""];
private _manualLease = _patient getVariable ["ACME_manualPlateCarrierLease", ""];
private _leases = _patient getVariable ["ACME_chestAccess_leases", createHashMap];
if !(_leases isEqualType createHashMap) then {_leases = createHashMap;};
private _otherLeases = (keys _leases) select {_x != _manualLease};

private _procedureBusy =
    (_patient getVariable ["ACME_CS_ProcedureActive", false])
    || {_patient getVariable ["ACME_Thora_ChestAccessActive", false]}
    || {(count _otherLeases) > 0}
    || {[_patient] call ACME_fnc_chestAccessManeuverActive}
    || {(_patient getVariable ["ACME_CS_vestBusy", ""]) != ""}
    || {(_patient getVariable ["ACME_CS_vestLoadout", []]) isNotEqualTo []};
if (_procedureBusy) exitWith {false};

// B441: an undressed casualty (strapped on a litter with gear hidden, or wrapped in the HPMK-I) wears nothing to take
// off, and a carrier put back on now would be lost when he is dressed again (acme_sked_ace fn_gearShow.sqf). The
// removed carrier stays with him and Replace comes back when he is dressed.
if ((_patient getVariable ["acme_sked_gear", []]) isNotEqualTo []) exitWith {false};

private _accessSaved = +(_patient getVariable ["ACME_chestAccess_vestLoadout", []]);
private _worn = vest _patient;

if (_restore) exitWith {
    _state == "off"
        && {_manualLease != ""}
        && {(count _accessSaved) == 2}
        && {_worn == ""}
};

// A fresh removal is a down-casualty intervention. B441: the carrier then stays off until Replace Plate Carrier, by any
// provider, through every move. It may also be taken off on a litter, SKED or Talon (there without the lift), but not
// in a vehicle seat (the seat owns his gear) or while ACE drags or carries him.
if (_state != "" || {_manualLease != ""} || {_worn == ""}) exitWith {false};
if (!isNull objectParent _patient) exitWith {false};
if (_patient call ace_common_fnc_isBeingDragged || {_patient call ace_common_fnc_isBeingCarried}) exitWith {false};

private _awake = alive _patient && {!(_patient getVariable ["ACE_isUnconscious", false])}
    && {!(_patient getVariable ["ace_medical_unconscious", false])};

// A conscious casualty keeps his own carrier on: Remove Plate Carrier is for a casualty who is actually down.
!_awake
