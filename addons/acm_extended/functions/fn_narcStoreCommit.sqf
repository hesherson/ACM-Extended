/* Provider-owner writer for the persistent Narc Box syringe/medication store.
 * Live Hardcore plunger steps and rejected-dose corrections stay local; final settlement
 * publishes the reconciled store once. Never broadcast the 20 Hz plunger updates.
 * B405: every write clears the per-frame store cache of fn_skStoreEnsureIds. A public commit also lets the
 * next read import native syringes immediately; private plunger writes do not, so a slow push cannot turn the
 * 2 Hz import throttle into a per-frame inventory scan.
 */
params ["_owner", "_store", ["_public", true, [true]]];
if (isNull _owner || {!local _owner}) exitWith {false};
if (_public && {!isNil "ACME_fnc_inventoryLedgerCommit"}) then {
    _store = [_owner,_store] call ACME_fnc_skInventoryCommit;
};
_owner setVariable ["ACME_narcStore", _store, _public];
uiNamespace setVariable ["ACME_SK_StoreCache", []];
if (_public) then {
    _owner setVariable ["ACME_SK_NextNativeImport", 0];
    if (missionNamespace getVariable ["ACME_SK_DebugCounters", false]) then {
        missionNamespace setVariable ["ACME_SK_DbgStorePublic", (missionNamespace getVariable ["ACME_SK_DbgStorePublic", 0]) + 1];
    };
};
true
