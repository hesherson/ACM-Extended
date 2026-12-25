/* Unknown delivery is not rejection: retain exact escrow until an owner-authored terminal receipt arrives. */
params ["_id"];
private _requests = missionNamespace getVariable ["ACME_piggybackRequests",createHashMap];
private _pending = _requests getOrDefault [_id,[]];
if (_pending isEqualTo [] || {_pending param [2,false]}) exitWith {};
private _args = _pending select 0;
private _provider = _args select 0;
private _patient = _args select 1;
if (isNull _provider || {!local _provider}) exitWith {};
// The casualty is no longer there (his player left, he was removed): no answer can come any more, so the set and the drug
// in it go back to the medic.
if (isNull _patient) exitWith {
    [_provider,_id,false] call ACME_fnc_inventoryLedgerSettle;
    private _escrow = _provider getVariable ["ACME_piggybackEscrow",createHashMap];
    _escrow deleteAt (_args select 3); _provider setVariable ["ACME_piggybackEscrow",_escrow,true];
    _requests deleteAt _id; missionNamespace setVariable ["ACME_piggybackRequests",_requests];
    uiNamespace setVariable ["ACME_preparedRowSig","__force__"];
    [_provider,"The casualty is gone. The prepared bag was returned."] call ACME_fnc_clinicalNotice;
};
if !(([_provider,"prepared",_args select 3,_id] call ACME_fnc_inventoryLedgerCertificate) isEqualTo []) then {
    [_patient,"piggybackAttach",_args] call ACME_fnc_ownerDispatch;
};
// Keep reconciliation active but bounded. A later menu reopening can retry retained requests.
if (CBA_missionTime - (_pending select 1) <= 120) then {
    [{_this call ACME_fnc_piggybackRetry;},[_id],1] call CBA_fnc_waitAndExecute;
} else {
    [ACE_player,"Piggyback connection is awaiting owner confirmation. The prepared bag remains reserved; reopen the menu to reconcile."] call ACME_fnc_clinicalNotice;
};
