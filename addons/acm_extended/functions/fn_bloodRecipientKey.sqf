// Only the patient owner issues an identity, on the first returned blood bag.
// The request is unique across machines. SP units need distinct IDs even without a netId.
params ["_patient", ["_request",""]];
private _key = _patient getVariable ["ACME_bloodRecipientId",""];
if (_key != "") exitWith {_key};
private _stable = _patient getVariable ["ACME_persistenceId",""];
if (_stable != "") exitWith {"recipient:stable:" + _stable};
if (_request == "") exitWith {""};
_key = "recipient:bag:" + _request;
_patient setVariable ["ACME_bloodRecipientId",_key,true];
_key
