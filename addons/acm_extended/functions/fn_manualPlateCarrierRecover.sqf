// A litter returned the rest of the kit but the vest slot was rejected. Hand only
// that undelivered slot to the ordinary Replace Plate Carrier / Get Up path.
// A manual removal already has live custody and never needs another copy.
params ["_patient", "_slot"];
if (!local _patient || {!alive _patient} || {vest _patient != ""} || {!isNull objectParent _patient}
    || {!isNull attachedTo _patient} || {(_patient getVariable ["ACME_manualPlateCarrierState", ""]) != ""}
    || {(_patient getVariable ["ACME_manualPlateCarrierLease", ""]) != ""}
    || {(_patient getVariable ["ACME_chestAccess_vestBusy", ""]) != ""}
    || {!isNull (_patient getVariable ["ACME_carrierCargo", objNull])}
    || {(_patient getVariable ["ACME_chestAccess_vestLoadout", []]) isNotEqualTo []}
    || {(_patient getVariable ["ACME_CS_vestLoadout", []]) isNotEqualTo []}
    || {(_patient getVariable ["ACME_headElev_vestLoadout", []]) isNotEqualTo []}
    || {count (_patient getVariable ["ACME_chestAccess_leases", createHashMap]) != 0}
    || {!(([_slot] call ACM_core_fnc_carrierLegacySnapshot) select 0)}) exitWith {false};

private _serial = (_patient getVariable ["ACME_manualPlateCarrierSerial", 0]) + 1;
private _lease = format ["manualpc:%1:%2:%3", netId _patient, _serial, round (serverTime * 1000)];
_patient setVariable ["ACME_manualPlateCarrierSerial", _serial];
_patient setVariable ["ACME_chestAccess_vestLoadoutLive", false, true];
_patient setVariable ["ACME_chestAccess_vestLoadoutSettled", false, true];
_patient setVariable ["ACME_chestAccess_vestLoadoutKitEpoch", _patient getVariable ["ACME_equipmentKitEpoch", 0], true];
_patient setVariable ["ACME_chestAccess_vestLoadout", +_slot, true];
_patient setVariable ["ACME_chestAccess_leases", createHashMapFromArray [[_lease, [objNull, CBA_missionTime, "manualplatecarrier"]]], true];
_patient setVariable ["ACME_chestAccess_readyLease", _lease, true];
_patient setVariable ["ACME_chestAccess_readyServer", serverTime, true];
_patient setVariable ["ACME_manualPlateCarrierLease", _lease, true];
_patient setVariable ["ACME_manualPlateCarrierProvider", objNull, true];
_patient setVariable ["ACME_manualPlateCarrierRemoved", true, true];
_patient setVariable ["ACME_manualPlateCarrierState", "off", true];
["ACME_manualPlateCarrierTrack", [_patient]] call CBA_fnc_localEvent;
true
