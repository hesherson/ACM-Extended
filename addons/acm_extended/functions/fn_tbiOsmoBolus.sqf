// Reserve the physical item on the provider. The existing medication transaction
// rechecks the catheter generation on the patient owner and refunds a rejected push.
params ["_medic", "_patient", "_bodyPart", "_args"];
_args params ["", "_dose", "_item"];
if (!alive _patient || {!([_medic, "htsBolus"] call ACME_fnc_procedureAllowed)}) exitWith {false};
private _line = [_patient, _bodyPart] call ACME_fnc_medicationLineIdentity;
if (_line isEqualTo []) exitWith {false};
private _receipt = [_medic, _patient, [_item]] call ACME_fnc_treatmentSupplyTake;
if (_receipt isEqualTo []) exitWith {false};
private _label = getText (configFile >> "CfgWeapons" >> _item >> "displayName");
[_medic, _patient, _bodyPart, [[_item, _dose, true, _label]], "administer", _line select 0, [[],[],[],[_receipt]]] call ACME_fnc_medicationRequest
