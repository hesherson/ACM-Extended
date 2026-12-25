// Owner-authoritative Pull Bag transaction for ACME's exact-volume used-bag workflow.
if (canSuspend) exitWith {private _ok = false; isNil {_ok = _this call ACME_fnc_transfusionPullCommit;}; _ok};
params [
    ["_patient", objNull, [objNull]], ["_medic", objNull, [objNull]], ["_part", "", [""]],
    ["_bagUid", "", [""]], ["_expectedIndex", -1, [0]], ["_expectedSig", [], [[]]],
    ["_epoch", -1, [0]], ["_requestId", "", [""]], ["_issued",-1,[0]]
];
if (isNull _patient || {!local _patient} || {_requestId == ""}) exitWith {false};
if (count _requestId > 128 || {!finite _issued} || {_issued < 0}
    || {serverTime - _issued > 10} || {_issued > serverTime + 2}) exitWith {false};
private _receipts = _patient getVariable ["ACME_txPullReceipts", createHashMap];
private _prior = _receipts getOrDefault [_requestId, []];
if !(_prior isEqualTo []) exitWith {
    private _source = (missionNamespace getVariable ["ACME_resourceReturnSources",createHashMap]) getOrDefault [_requestId,[]];
    if (count _source == 3 && {(_source select 1) == "funded"}) then {
        private _fingerprint = _source select 0;
        ["funded",[_fingerprint select 0,_fingerprint select 1,_requestId,_fingerprint select 2]] call ACME_fnc_resourceReturnSource;
    };
    if (!isNull _medic) then {["ACME_transfusionPullResult", _prior, _medic] call CBA_fnc_targetEvent;};
    _prior param [2, false]
};
private _times=_patient getVariable ["ACME_txPullReceiptsTimes",createHashMap];
{if (serverTime - (_times get _x) > 12) then {_receipts deleteAt _x;_times deleteAt _x;};} forEach keys _times;
if (count _receipts >= 512) exitWith {false};
private _reply = {
    params ["_accepted", ["_bag", []], ["_mode", ""], ["_onY", false], ["_reason", ""]];
    private _payload = [_patient, _requestId, _accepted, _bag, _part, _mode, _onY, _reason];
    _receipts set [_requestId, _payload];
    _times set [_requestId,serverTime]; [_patient,"ACME_txPullReceipts",_receipts] call ACME_fnc_setVarNet; [_patient,"ACME_txPullReceiptsTimes",_times] call ACME_fnc_setVarNet;
    if (!isNull _medic) then {["ACME_transfusionPullResult", _payload, _medic] call CBA_fnc_targetEvent;};
    _accepted
};
if (_patient getVariable ["ACME_persistenceFrozen",false] || {_medic getVariable ["ACME_persistenceFrozen",false]}) exitWith {[false, [], "", false, "Equipment is being saved. Try again shortly."] call _reply};
if (count (_medic getVariable ["ACME_resourceReturnPending",createHashMap]) >= 128) exitWith {[false, [], "", false, "Equipment is being saved. Try again shortly."] call _reply};
if (_epoch != ([_patient] call ACME_fnc_clinicalEpoch)) exitWith {[false, [], "", false, "Patient state changed. Reopen the transfusion menu."] call _reply};
if (isNull _medic || {!alive _medic} || {!([_medic] call ace_common_fnc_isAwake)} || {([_medic,_patient] call ACME_fnc_patientInteractionDistance) > ace_medical_gui_maxDistance}) exitWith {
    [false, [], "", false, "Provider can no longer pull that bag."] call _reply
};
private _originalMap = [_patient getVariable ["ACM_circulation_IV_Bags",createHashMap]] call ACME_fnc_syringeDeliveryCopy;
private _map = [_originalMap] call ACME_fnc_syringeDeliveryCopy;
private _arr = +(_map getOrDefault [_part, []]);
private _idx = -1;
if (_bagUid != "") then {_idx = _arr findIf {(_x param [8, "", [""]]) == _bagUid};}
else {
    if (_expectedIndex >= 0 && {_expectedIndex < count _arr}) then {
        private _candidate = _arr select _expectedIndex;
        if ((_candidate select [0,8]) isEqualTo _expectedSig) then {_idx = _expectedIndex;};
    };
};
if (_idx < 0) exitWith {[false, [], "", false, "That bag changed or was already pulled."] call _reply};
private _bag = +(_arr select _idx);
private _type = _bag param [0, ""];
if (_type == "FBTK") exitWith {[false, [], "", false, "Use native Remove Bag for an FBTK collection bag."] call _reply};
private _site = _bag param [3, -1];
private _iv = _bag param [4, true];
private _onY = [_patient, _part, _iv, _site] call ACME_fnc_isYLineAccess;

// A vacant Y port has no bag to remove. Its identity also invalidates stale clicks.
private _uid = _bag param [8, "", [""]];
if (_uid find "yport:" == 0) exitWith {[false, [], "", _onY, "This port already has no bag."] call _reply};
private _vacantPort = {
    params ["_markerType"];
    [_markerType, 0, _bag select 2, _site, _iv, -1, _bag select 6, -1, "yport:" + ([_uid, _requestId] select (_uid == ""))]
};
// Removing a spent bag never returns fluid. Keep its Y branch in the same slot.
if (_type in ["ACME_Empty", "ACME_EmptySaline"]) exitWith {
    private _returnArgs = [_medic,_patient,_requestId,[]];
    if !(["stage",_returnArgs] call ACME_fnc_resourceReturnSource) exitWith {[false,[],"",_onY,"Return custody could not be staged."] call _reply};
    if (_onY) then {_arr set [_idx, [_type] call _vacantPort];} else {_arr deleteAt _idx;};
    _map set [_part, _arr];
    [_patient, _map, true] call ACME_fnc_ivBagsCommit;
    private _actual = _patient getVariable ["ACM_circulation_IV_Bags",createHashMap];
    if (_actual isNotEqualTo _map) exitWith {
        [if (_actual isEqualTo _originalMap) then {"cancel"} else {"uncertain"},_returnArgs] call ACME_fnc_resourceReturnSource;
        [false,[],"",_onY,"Source custody could not be confirmed."] call _reply
    };
    ["funded",_returnArgs] call ACME_fnc_resourceReturnSource;
    [_patient, _part] call ACM_circulation_fnc_updateActiveFluidBags;
    [true, _bag, "empty", _onY, ""] call _reply
};

private _entries = _patient getVariable ["ACME_infusion_BagMedications",[]];
// Pull Bag salvages plain fluids only. An infusion remains intact until the
// provider deliberately uses its separate Remove Infusion action.
private _medicated = _type == "ACME_Propofol" || {(_entries findIf {
    if (_uid != "") then {(_x param [23,""]) == _uid} else {
        (_x param [1,""]) == _part && {(_x param [2,-1]) == _idx}
            && {(_x param [4,-1]) == _site} && {(_x param [5,true]) == _iv}
    }
}) >= 0};
if (_medicated) exitWith {[false,[],"",_onY,"Use Remove Infusion for a medicated bag. The infusion remains attached."] call _reply};
private _prepared = ["pull",_patient,_requestId,[_bag]] call ACME_fnc_resourceReturnProducts;
if !(_prepared select 0) exitWith {[false,[],"",_onY,"This bag's return data is invalid. It remains attached."] call _reply};
private _returnArgs = [_medic,_patient,_requestId,_prepared select 1];
if !(["stage",_returnArgs] call ACME_fnc_resourceReturnSource) exitWith {[false,[],"",_onY,"Return custody could not be staged. The bag remains attached."] call _reply};
if (_onY) then {
    private _markerType = ["ACME_EmptySaline", "ACME_Empty"] select (_type in ["Blood", "FreshBlood"]);
    _arr set [_idx, [_markerType] call _vacantPort];
} else {
    _arr deleteAt _idx;
};
_map set [_part, _arr];
[_patient, _map, true] call ACME_fnc_ivBagsCommit;
private _actual = _patient getVariable ["ACM_circulation_IV_Bags",createHashMap];
if (_actual isNotEqualTo _map) exitWith {
    [if (_actual isEqualTo _originalMap) then {"cancel"} else {"uncertain"},_returnArgs] call ACME_fnc_resourceReturnSource;
    [false,[],"",_onY,"Source custody could not be confirmed. No return was issued."] call _reply
};
["funded",_returnArgs] call ACME_fnc_resourceReturnSource;
[_patient, _part] call ACM_circulation_fnc_updateActiveFluidBags;
if (!isNil "ace_medical_treatment_fnc_addToLog") then {
    private _verb = "pulled a fluid bag";
    [_patient, "activity", "%1 %2", [[_medic, false, true] call ace_common_fnc_getName, _verb]] call ace_medical_treatment_fnc_addToLog;
};
[true, _bag, "used", _onY, ""] call _reply
