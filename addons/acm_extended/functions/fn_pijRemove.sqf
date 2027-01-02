/* Remove only the named peripheral IJ catheter. The optional final argument
   is used locally by the native tubing-snap handler after matching the bag. */
params [["_patient",objNull,[objNull]],["_medic",objNull,[objNull]],["_epoch",-1,[0]],
    ["_uid","",[""]],["_snappedBag","",[""]]];
if (isNull _patient || {isNull _medic} || {_uid == ""} || {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)}) exitWith {false};
if (!local _patient) exitWith {
    [_patient,"pijRemove",[_medic,_epoch,_uid]] call ACME_fnc_ownerDispatch;
    false
};
if (canSuspend) exitWith {private _ok = false; isNil {_ok = _this call ACME_fnc_pijRemove;}; _ok};
private _line = [_patient] call ACME_fnc_pijLine;
if ((_line param [0,""]) != _uid || {_patient getVariable ["ACME_persistenceFrozen",false]}) exitWith {false};
private _allowed = if (_snappedBag == "") then {
    alive _medic && {!(_medic getVariable ["ACE_isUnconscious",false])}
        && {!(_medic getVariable ["ACME_persistenceFrozen",false])}
        && {([_medic,_patient] call ACME_fnc_patientInteractionDistance) <= (missionNamespace getVariable ["ace_medical_gui_maxDistance",3])}
        && {[_medic,_patient] call ACME_fnc_sameCabin}
} else {
    ([_patient,"head",[2,true,_snappedBag]] call ACME_fnc_ivRunningBag) isNotEqualTo []
};
if (!_allowed) exitWith {false};
private _marks = _patient getVariable ["ACME_IV_Marks",[]];
private _index = _marks findIf {(_x param [14,""]) == _uid && {(_x param [4,""]) == "hub"}
    && {(_x param [0,""]) == "ej"} && {(_x param [10,""]) == "pij"}};
if (_index >= 0 && {(((_marks select _index) param [15,[]]) param [5,0]) > 0}) exitWith {false};
private _retired = +(_patient getVariable ["ACME_pijRetired",[]]);
_retired pushBackUnique _uid;
_patient setVariable ["ACME_pijRetired",_retired,true];
_patient setVariable ["ACME_pijLine",[],true];
_patient setVariable ["ACME_ivCompromised_head_2",nil,true];
private _pairs = _patient getVariable ["ACME_PiggybackLines",createHashMap];
if ("head#true#2" in _pairs) then {
    _pairs deleteAt "head#true#2";
    [_patient,_pairs] call ACME_fnc_piggybackLinesCommit;
};
[_patient,"head",2] call ACME_fnc_ivAccessoryUnplug;
[_patient,"head",true,2,_medic] call ACME_fnc_lineWarmerDetach;
_patient setVariable ["ACME_pijWrite",[_uid,0],false];
[_medic,_patient,"head",0,true,2,_epoch,[],[],_uid] call ACM_circulation_fnc_setIVLocal;
_patient setVariable ["ACME_pijWrite",nil,false];
if (_index >= 0) then {
    private _row = _marks select _index;
    private _sig = ["ej",_row select 1,_row select 2,_row select 3,"pij",_row select 7];
    private _hole = format ["\acm_extended\ui\holes\hole%1_ca.paa",1+floor random 8];
    [_patient,"remove",[_sig,_hole],_epoch,_uid] call ACME_fnc_ivMarkCommit;
};
if (_snappedBag == "") then {
    [_patient,"activity","%1 removed the %2 IJ peripheral IV",
        [[_medic,false,true] call ace_common_fnc_getName,_line select 1]] call ace_medical_treatment_fnc_addToLog;
} else {
    [_patient,"activity","Tension pulled out the %1 IJ peripheral IV",[_line select 1]] call ace_medical_treatment_fnc_addToLog;
};
true
