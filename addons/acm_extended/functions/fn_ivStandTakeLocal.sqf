/* Unscheduled on the patient owner. A hook generation funds one immutable
 * prepared carrier. A retry returns the first cut, never a fresher bag. */
params ["_stand", "_slot", "_patient", "_actor", "_part", "_line", "_stamp", "_token", "_epoch"];
if (!local _patient || {isNull _patient}) exitWith {};
private _receipt = "ACME_poleCut_" + str _token;
if (!isNil {_patient getVariable _receipt}) exitWith {};
private _finish = {
    _patient setVariable [_receipt,_this,true];
    ["ACME_ivStandStaging",["cutResult",[_stamp,_token,_this]]] call CBA_fnc_serverEvent;
};
private _fail = {[false,_this] call _finish};
if (isNull _stand || {isNull _actor} || {!alive _actor} || {!([_actor,_stand] call ACME_fnc_ivStandInReach)}
    || {_patient getVariable ["ACME_persistenceFrozen",false]} || {_actor getVariable ["ACME_persistenceFrozen",false]}
    || {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)}
    || {((_stand getVariable ["ACME_ivStand_bound",[[],[]]]) select _slot) isNotEqualTo [_stamp,_part,_line]}) exitWith {"The hook or patient changed. Select the set again." call _fail};
if ([uniformContainer _actor,vestContainer _actor,backpackContainer _actor] isEqualTo [objNull,objNull,objNull]) exitWith {
    "Equip a uniform, vest or backpack to take the set. It remains on the pole." call _fail
};
// The server may deliver the event before the replicated grant. Its watch
// retries the same token on the current patient owner until it has a receipt.
if ((_stand getVariable [format ["ACME_poleGrant_%1",_slot],[]]) isNotEqualTo [_stamp,_token,_actor]) exitWith {};
private _match = [_patient,_part,_line] call ACME_fnc_ivRunningBag;
if (_match isEqualTo []) exitWith {"That bag is no longer connected." call _fail};
private _bag = _match select 1;
private _uid = _bag param [8,""];
if (_uid != (_line param [2,""])) exitWith {"Bag identity has changed." call _fail};
private _map = +(_patient getVariable ["ACM_circulation_IV_Bags",createHashMap]);
private _storagePart = (keys _map) select {toLowerANSI _x == _part};
if (_storagePart isEqualTo []) exitWith {"The line changed." call _fail};
_storagePart = _storagePart select 0;
private _bags = _map get _storagePart;
private _site = _bag select 3;
private _iv = _bag select 4;
private _isY = [_patient,_part,_iv,_site] call ACME_fnc_isYLineAccess;
private _reserve = [];
if (_isY) then {
    _reserve = _bags select {(_x select 3) == _site && {(_x select 4) == _iv}
        && {(_x select 0) in ["Saline","ACME_SalineY","ACME_EmptySaline"]} && {_x isNotEqualTo _bag}};
};
if (count _reserve > 1) exitWith {
    "The reserve is changing. Try again when the line is ready." call _fail
};
private _group = [_bag] + _reserve;
private _type = _bag select 0;
private _capacity = _bag param [9,_bag select 6];
private _class = [_type,_capacity,_bag select 5] call ACM_circulation_fnc_formatFluidBagName;
private _fresh = [];
if (_type == "FreshBlood") then {
    private _donor = [_bag param [7,-1],_bag param [10,[]],_bag select 5] call ACME_fnc_freshBloodResolve;
    _fresh = if (_donor isEqualTo []) then {["freshMissingV1"]} else {["freshV1",_donor select 3,_donor select 4,_donor select 2]};
    _class = format ["ACME_FreshBloodBag_%1",_capacity];
};
private _sid = format ["pole-return:%1",_token];
private _meds = _patient getVariable ["ACME_infusion_BagMedications",[]];
private _index = _bags find _bag;
private _mine = _meds select {
    if ((_x param [23,""]) != "") then {(_x select 23) == _uid} else {
        (_x select 1) == _part && {(_x select 2) == _index} && {(_x select 4) == _site} && {(_x select 5) == _iv}
    }
};
private _label = format ["%1 (%2 mL)",_type,round (_bag select 1)];
if (_mine isNotEqualTo []) then {_label = format ["%1 (%2 mL)",(_mine apply {_x select 11}) joinString " + ",round (_bag select 1)];};
private _reserveMl = (_reserve param [0,[]]) param [1,0];
if (_isY) then {_label = format ["%1 + saline reserve (%2 mL)",_label,round _reserveMl];};
// Store the physical fields used on rehang. The donor and exposure clock use
// their normal prepared positions so save/restore ages both correctly.
private _rows = _group apply {[_x select 0,_x select 1,_x select 5,_x select 6,_x param [9,_x select 6],_x param [11,""]]};
private _doses = _mine apply {[_x select 11,_x select 12,_x select 14,_x select 19,_x select 20,_x select 21,_x select 22]};
private _salineClass = if (_reserve isEqualTo []) then {""} else {
    private _saline = _reserve select 0;
    ["Saline",_saline param [9,_saline select 6],-1] call ACM_circulation_fnc_formatFluidBagName
};
private _set = [_sid,_class,"",_salineClass,"",netId _patient,_label,false,"poleRecovered",_bag select 1,_reserveMl,_fresh,
    [_bag,"native","get"] call ACME_fnc_bloodUseRow,[_rows,_isY,_doses]];
private _retained = _bags select {!(_x in _group)};
_map set [_storagePart,_retained];
[_patient,_map,true] call ACME_fnc_ivBagsCommit;
if (((_patient getVariable ["ACM_circulation_IV_Bags",createHashMap]) get _storagePart) isNotEqualTo _retained) exitWith {"Bag removal could not be confirmed." call _fail};
{[_patient,_x,true] call ACME_fnc_infusionDeliver;} forEach _mine;
if (_mine isNotEqualTo []) then {[_patient,_meds - _mine] call ACME_fnc_infusionMedicationStateCommit;};
if (_isY) then {
    private _key = toLowerANSI format ["%1#%2#%3",_part,_iv,_site];
    [_patient,(_patient getVariable ["ACME_YLines",[]]) select {toLowerANSI _x != _key}] call ACME_fnc_yLinesCommit;
};
private _pi = ACME_infusion_bodyParts find _part;
_patient setVariable [format ["ACME_clampRate_%1_%2_%3",_pi,_iv,_site],-1];
[_patient,_part] call ACM_circulation_fnc_updateActiveFluidBags;
[true,_set] call _finish;
