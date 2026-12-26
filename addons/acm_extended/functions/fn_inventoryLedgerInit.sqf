if (missionNamespace getVariable ["ACME_inventoryLedgerInitialized",false]) exitWith {};
missionNamespace setVariable ["ACME_inventoryLedgerInitialized",true];
["ACME_inventoryBroker",{_this call ACME_fnc_inventoryLedgerBroker;}] call CBA_fnc_addEventHandler;
["ACME_inventoryReply",{_this call ACME_fnc_inventoryLedgerReply;}] call CBA_fnc_addEventHandler;
["ACME_syringeDead",{_this call ACME_fnc_syringeDeadTick;}] call CBA_fnc_addEventHandler;
["ACME_coolerBoxBroker",{_this call ACME_fnc_coolerBoxBroker;}] call CBA_fnc_addEventHandler;
["ACME_coolerBoxReply",{_this call ACME_fnc_coolerBoxReply;}] call CBA_fnc_addEventHandler;
["ACME_coolerBoxLock",{params ["_box","_locked"]; if (!isNull _box) then {_box lockInventory _locked;};}] call CBA_fnc_addEventHandler;
// He dropped out while picking up a cooler: nobody else could finish or call off his pickup, and the box stayed locked
// with its blood until the mission ended. What he already had in hand is finished, anything else is called off.
if (isServer) then {
    addMissionEventHandler ["HandleDisconnect", {
        params ["_unit"];
        if (!isNull _unit) then {
            {
                private _box = _x;
                if (!isNull _box && {_box getVariable ["ACME_coolerPacking", false]} && {(_box getVariable ["ACME_coolerPackOwner", objNull]) isEqualTo _unit}) then {
                    {
                        private _record = missionNamespace getVariable [format ["ACME_inventoryToken_%1", _box getVariable ["ACME_boxCoolerToken", 0]], []];
                        if (count _record >= 9 && {_box getVariable ["ACME_coolerPacking", false]}) then {
                            [_x, _unit, _record select 1, _box, _record select 4] call ACME_fnc_coolerBoxBroker;
                        };
                    } forEach ["placed", "cancel"];
                };
            } forEach (values (missionNamespace getVariable ["ACME_coolerPackingBoxes", createHashMap]));
        };
        false
    }];
    // The part of a push that was under way to a machine that has left the game: nobody can answer for it any more
    // (ACME_fnc_syringeDeliveryServerTick). Its medic could not use another syringe until he respawned.
    addMissionEventHandler ["PlayerDisconnected", {
        params ["", "", "", "", "_owner"];
        private _nonce = (missionNamespace getVariable ["ACME_syringeDeliveryMachines", createHashMap]) getOrDefault [str _owner, ""];
        if (_nonce != "") then {
            private _left = missionNamespace getVariable ["ACME_syringeDeliveryLeft", []];
            _left pushBackUnique _nonce;
            missionNamespace setVariable ["ACME_syringeDeliveryLeft", _left];
        };
    }];
    // The mission is over: the numbers it reserved and did not use go back. Every mission kept 256 of the 65,534 for
    // itself, and after about 256 starts the server had none left for a syringe, an IV set or a cooler. The reservation
    // ends here too, so an item made after this reserves again. (Only while the profile still says what this mission wrote.)
    {
        addMissionEventHandler [_x, {
            private _reached = missionNamespace getVariable ["ACME_inventoryTokenSequence", 0];
            private _through = missionNamespace getVariable ["ACME_inventoryTokenReservedThrough", 0];
            if (_reached < _through && {(profileNamespace getVariable ["ACME_inventoryTokenHighWater_v1", 0]) isEqualTo _through}) then {
                missionNamespace setVariable ["ACME_inventoryTokenReservedThrough", _reached];
                profileNamespace setVariable ["ACME_inventoryTokenHighWater_v1", _reached];
                saveProfileNamespace;
            };
        }];
    } forEach ["MPEnded", "Ended"];
    // A saved game brings back the reservation of the moment it was saved. What was left of it went back when that mission
    // ended, and other missions may have used those numbers since: it goes on from the number in the profile.
    addMissionEventHandler ["Loaded", {missionNamespace setVariable ["ACME_inventoryTokenReservedThrough", nil];}];
};
["ACME_syringeDelivery",{if (isServer) then {isNil {_this call ACME_fnc_syringeDeliveryBroker;};};}] call CBA_fnc_addEventHandler;
["ACME_syringeDeliveryReply",{isNil {_this call ACME_fnc_syringeDeliveryReply;};}] call CBA_fnc_addEventHandler;
["ACME_syringeDeliveryMachine",{_this call ACME_fnc_syringeDeliveryMachine;}] call CBA_fnc_addEventHandler;
["ACME_syringeDeliveryPatientQuery",{isNil {_this call ACME_fnc_syringeDeliveryPatientQuery;};}] call CBA_fnc_addEventHandler;
private _machineNonce = format ["syringe-machine:%1:%2:%3",clientOwner,diag_tickTime,random 1e9];
missionNamespace setVariable ["ACME_syringeDeliveryMachineNonce",_machineNonce];
["ACME_syringeDeliveryMachine",[clientOwner,_machineNonce]] call CBA_fnc_serverEvent;
[{
    private _nonce = missionNamespace getVariable ["ACME_syringeDeliveryMachineNonce",""];
    private _machines = missionNamespace getVariable ["ACME_syringeDeliveryMachines",createHashMap];
    if ((_machines getOrDefault [str clientOwner,""]) != _nonce) then {
        ["ACME_syringeDeliveryMachine",[clientOwner,_nonce]] call CBA_fnc_serverEvent;
    };
    call ACME_fnc_syringeDeliveryServerTick;
    call ACME_fnc_syringeDeliveryTick;
},1] call CBA_fnc_addPerFrameHandler;
// Native cargo reads deliberately bypass ACE's item-count cache during Take/Put.
["CAManBase","Take",{
    params ["_unit","_container","_class"];
    private _kind = getText (configFile >> "CfgMagazines" >> _class >> "ACME_inventoryKind");
    if (!(_kind in ["prepared","syringe","cooler"]) || {!local _unit}) exitWith {};
    private _tracked = missionNamespace getVariable ["ACME_inventoryTracked",[]]; _tracked pushBackUnique _unit; missionNamespace setVariable ["ACME_inventoryTracked",_tracked];
    private _internal = _container isEqualTo _unit || {_container in [uniformContainer _unit,vestContainer _unit,backpackContainer _unit]}
        || {!isNull _container && {objectParent _container isEqualTo _unit}};
    if (!_internal) then {[_unit,_kind] call ACME_fnc_inventoryLedgerMarkIncoming;};
    [{[_this select 0] call ACME_fnc_inventoryLedgerReconcile;},[_unit]] call CBA_fnc_execNextFrame;
}] call CBA_fnc_addClassEventHandler;
["CAManBase","Put",{params ["_unit","_container","_class"]; private _kind = getText (configFile >> "CfgMagazines" >> _class >> "ACME_inventoryKind"); if (_kind in ["prepared","syringe","cooler"] && {local _unit}) then {private _tracked = missionNamespace getVariable ["ACME_inventoryTracked",[]]; _tracked pushBackUnique _unit; missionNamespace setVariable ["ACME_inventoryTracked",_tracked];[{[_this select 0] call ACME_fnc_inventoryLedgerReconcile;},[_unit]] call CBA_fnc_execNextFrame;};}] call CBA_fnc_addClassEventHandler;
["CAManBase","Local",{
    params ["_unit","_local"];
    if (!_local || {isNull _unit}) exitWith {};
    [_unit] call ACME_fnc_syringeDeliveryRecover;
    [_unit] call ACME_fnc_coolerRecover;
    private _participates = count (_unit getVariable ["ACME_inventoryPending",createHashMap]) > 0
        || {count (_unit getVariable ["ACME_inventoryEscrow",createHashMap]) > 0}
        || {count (_unit getVariable ["ACME_inventoryMutations",createHashMap]) > 0}
        || {count ([_unit] call ACME_fnc_inventoryLedgerNative) > 0};
    if (_participates) then {
        [_unit] call ACME_fnc_inventoryLedgerMarkIncoming;
        private _tracked = missionNamespace getVariable ["ACME_inventoryTracked",[]]; _tracked pushBackUnique _unit;
        missionNamespace setVariable ["ACME_inventoryTracked",_tracked];
        [_unit] call ACME_fnc_inventoryLedgerReconcile;
        [_unit] call ACME_fnc_preparedInventoryRecover;
    };
}] call CBA_fnc_addClassEventHandler;
[{
    private _tracked = (missionNamespace getVariable ["ACME_inventoryTracked",[]]) select {!isNull _x && {local _x}};
    missionNamespace setVariable ["ACME_inventoryTracked",_tracked];
    {
        private _owner = _x;
        if (isNull _owner || {!local _owner}) then {continue;};
        private _pending = _owner getVariable ["ACME_inventoryPending",createHashMap];
        {
            private _p = _y;
            if ((_p select 3) != (_owner getVariable ["ACME_equipmentKitEpoch",0])) then {_pending deleteAt _x; continue;};
            if ((_p param [6,"pending"]) == "blocked" || {CBA_missionTime < (_p param [4,0])}) then {continue;};
            private _n = (_p param [5,0])+1; _p set [5,_n]; _p set [4,CBA_missionTime+((2^(_n min 4)) min 15)]; _pending set [_x,_p];
            ["ACME_inventoryBroker",["register",_owner,_p select 0,_p select 1,_p select 2,""]] call CBA_fnc_serverEvent;
        } forEach _pending;
        _owner setVariable ["ACME_inventoryPending",_pending,false];
        private _requests = _owner getVariable ["ACME_inventoryRequests",createHashMap];
        {
            private _r = _y;
            if (CBA_missionTime < (_r select 1)) then {continue;};
            private _n = (_r select 2)+1; _r set [2,_n]; _r set [1,CBA_missionTime+((2^(_n min 4)) min 15)]; _requests set [_x,_r];
            ["ACME_inventoryBroker",_r select 0] call CBA_fnc_serverEvent;
        } forEach _requests;
        _owner setVariable ["ACME_inventoryRequests",_requests,false];
        if (!isNil "ACME_fnc_skInventoryImportNative") then {
            private _rows = _owner getVariable ["ACME_narcStore",[]];
            private _imported = [_owner,_rows] call ACME_fnc_skInventoryImportNative;
            if (_imported isNotEqualTo _rows) then {[_owner,_imported,true] call ACME_fnc_narcStoreCommit;};
        };
        [_owner] call ACME_fnc_inventoryLedgerReconcile;
        [_owner] call ACME_fnc_coolerRecover;
        [_owner] call ACME_fnc_preparedInventoryRecover;
        [_owner] call ACME_fnc_syringeDeadTick;
    } forEach _tracked;
},1] call CBA_fnc_addPerFrameHandler;

["unit",{params ["_unit"]; private _tracked = missionNamespace getVariable ["ACME_inventoryTracked",[]]; _tracked pushBackUnique _unit; missionNamespace setVariable ["ACME_inventoryTracked",_tracked];},true] call CBA_fnc_addPlayerEventHandler;
