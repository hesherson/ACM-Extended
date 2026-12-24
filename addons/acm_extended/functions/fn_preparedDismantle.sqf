/* B443: "Dismantle Set" in Prepared IV sets. A set that has never been on a patient comes apart again: the IV line or
 * Y tubing and every bag return to the medic as if the set had never been built. Loose blood goes back into a
 * carried cooler with room by the usual auto-store. The carrier is reserved and certified by the server first,
 * exactly like a hang, so a set can never be both dismantled and hung. */
private _display = findDisplay 86000;
if (isNull _display) exitWith {};
private _medic = ACE_player;
if (isNull _medic || {!local _medic} || {!alive _medic} || {_medic getVariable ["ACE_isUnconscious",false]}
    || {_medic getVariable ["ACME_persistenceFrozen",false]}) exitWith {};
private _setList = _display displayCtrl 86145;
private _row = if (isNull _setList) then {-1} else {lbCurSel _setList};
private _setId = if (_row >= 0) then {_setList lbData _row} else {""};
if (_setId == "") exitWith {["Select a prepared IV set first.", 2.5, _medic, 13] call ace_common_fnc_displayTextStructured;};
private _sets = _medic getVariable ["ACME_preparedIVSets",[]];
private _index = _sets findIf {(_x param [0,""]) isEqualTo _setId};
if (_index < 0) exitWith {[_medic,"That prepared set is no longer available."] call ACME_fnc_clinicalNotice;};
private _meds = _medic getVariable ["ACME_infusion_PreparedBags",[]];
private _medIndex = _meds findIf {(_x param [0,""]) isEqualTo _setId};
if (([_sets select _index, if (_medIndex >= 0) then {_meds select _medIndex} else {[]}] call ACME_fnc_preparedDismantleParts) isEqualTo []) exitWith {
    [_medic,"Only a set that has never been on a patient, with no medication added, can be dismantled."] call ACME_fnc_clinicalNotice;
};
// (a request that got no answer is forgotten after 15 s)
if ((_medic getVariable ["ACME_preparedDismantlePending",""]) != "" && {diag_tickTime < (_medic getVariable ["ACME_preparedDismantleUntil",1e10])}) exitWith {};
// v1.4.1.2: the first press only asks "Confirm?" (red); a second press on the same set dismantles it. Any other button,
// tab or set, or leaving Prepared IV sets, drops the question (fn_layoutTransfusionMenu, fn_updateTransfusionControls).
if ((_display getVariable ["ACME_txDismantleArm",""]) != _setId) exitWith {
    _display setVariable ["ACME_txDismantleArm",_setId];
    call ACME_fnc_updateTransfusionControls;
};
_display setVariable ["ACME_txDismantleArm",""];
private _serial = (missionNamespace getVariable ["ACME_preparedDismantleSerial",0]) + 1;
missionNamespace setVariable ["ACME_preparedDismantleSerial",_serial];
private _request = format ["preparedDismantle:%1:%2:%3",clientOwner,_serial,floor (diag_tickTime * 1000)];
// The reservation removes the native carrier into escrow; the parts are paid only on the server's certificate.
private _receipt = [_medic,"prepared",_setId,_request] call ACME_fnc_inventoryLedgerReserve;
if (_receipt isEqualTo []) exitWith {[_medic,"That set is awaiting inventory confirmation or is no longer carried."] call ACME_fnc_clinicalNotice;};
_medic setVariable ["ACME_preparedDismantlePending",_request];
_medic setVariable ["ACME_preparedDismantleUntil",diag_tickTime + 15];
[_medic,_request,{
    params ["_accepted","_args"];
    _args params ["_medic","_request","_setId","_receipt"];
    if (isNull _medic) exitWith {};
    _medic setVariable ["ACME_preparedDismantlePending",""];
    // The certified payload is authoritative: [id, set record, medication record].
    private _payload = _receipt param [1,[]];
    private _parts = [_payload param [1,[]], _payload param [2,[]]] call ACME_fnc_preparedDismantleParts;
    if (!_accepted || {_parts isEqualTo []}) exitWith {
        [_medic,_request,false] call ACME_fnc_inventoryLedgerSettle;
        [_medic,"The set could not be dismantled. It stays in Prepared IV Sets."] call ACME_fnc_clinicalNotice;
    };
    // Blood keeps the age it had on the line. Only a unit put into his own gear can carry it, so there has to be room.
    private _bloodAt = _parts findIf {([_x] call ACME_fnc_coolerBagVolume) > 0 && {(_x find "ACME_SpoiledBlood") != 0}};
    private _clock = if (_bloodAt < 0) then {[]} else {[_payload param [1,[]],"prepared","get"] call ACME_fnc_bloodUseRow};
    private _age = if (_clock isEqualTo []) then {0} else {[_clock,"age"] call ACME_fnc_bloodUseClock};
    if (_age > 0 && {!(_medic canAdd [_parts select _bloodAt,1,true])}) exitWith {
        [_medic,_request,false] call ACME_fnc_inventoryLedgerSettle;
        [_medic,"Make room for the blood bag first. The set stays in Prepared IV Sets."] call ACME_fnc_clinicalNotice;
    };
    [_medic,_request,true] call ACME_fnc_inventoryLedgerSettle;
    if (_age > 0 && {[_medic,[_parts select _bloodAt,_age],false] call ACME_fnc_coolerGiveBag}) then {_parts deleteAt _bloodAt;};
    private _sets = +(_medic getVariable ["ACME_preparedIVSets",[]]);
    _medic setVariable ["ACME_preparedIVSets",_sets select {(_x param [0,""]) != _setId},true];
    private _ground = 0;
    {
        if (([_medic,_x,true] call ACME_fnc_providerStoreItem) == "ground") then {_ground = _ground + 1;};
    } forEach _parts;
    _medic setVariable ["ACME_storeGroundHolder",objNull];
    [_medic,["Set dismantled. Its parts are back in your inventory.","Set dismantled. Parts with no room were left at your feet."] select (_ground > 0)] call ACME_fnc_clinicalNotice;
    uiNamespace setVariable ["ACME_preparedRowSig","__force__"];
    if (!isNull (findDisplay 86000) && {_medic isEqualTo ACE_player}) then {
        [false] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory;
        call ACME_fnc_updateTransfusionControls;
    };
},[_medic,_request,_setId,_receipt]] call ACME_fnc_inventoryLedgerClaim;
