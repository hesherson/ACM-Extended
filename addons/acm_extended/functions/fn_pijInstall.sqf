/* Commit a paid POCUS peripheral stick on the patient owner. A threaded
   miss occupies the same removable slot but fails the usual patency check. */
params [["_patient",objNull,[objNull]],["_medic",objNull,[objNull]],["_side","",[""]],
    ["_gauge",0,[0]],["_epoch",-1,[0]],["_uid","",[""]],["_pose",[],[[]]],["_miss",false]];
if (isNull _patient || {isNull _medic} || {_uid == ""} || {count _uid > 128}
    || {!(_miss isEqualType true)} || {!(_side in ["left","right"])} || {!(_gauge in [14,16,18,20])}
    || {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)}) exitWith {false};
if (!local _patient) exitWith {
    [_patient,"pijInstall",_this select [1,7]] call ACME_fnc_ownerDispatch;
    false
};
if (canSuspend) exitWith {private _ok = false; isNil {_ok = _this call ACME_fnc_pijInstall;}; _ok};
private _existing = [_patient] call ACME_fnc_pijLine;
if (_existing isNotEqualTo []) exitWith {(_existing select [0,4]) isEqualTo [_uid,_side,_gauge,_epoch]};
if (!alive _medic || {!alive _patient} || {_medic isEqualTo _patient}
    || {_medic getVariable ["ACE_isUnconscious",false]}
    || {_patient getVariable ["ACME_persistenceFrozen",false]} || {_medic getVariable ["ACME_persistenceFrozen",false]}
    || {(_medic getVariable ["ace_medical_medicClass",0]) isNotEqualTo 2}
    || {!([_medic,2] call ace_medical_treatment_fnc_isMedic)}
    || {!(missionNamespace getVariable ["ACME_allowUltrasound",true])}
    || {([_medic,"ACME_HandheldUltrasound",false] call ACME_fnc_itemCount) < 1}
    || {([_medic,_patient] call ACME_fnc_patientInteractionDistance) > (missionNamespace getVariable ["ace_medical_gui_maxDistance",3])}
    || {!([_medic,_patient] call ACME_fnc_sameCabin)}) exitWith {false};
private _head = (_patient getVariable ["ACM_circulation_IV_Placement",[]]) param [0,[0,0,0]];
if ((_head param [2,-1]) != 0 || {_uid in (_patient getVariable ["ACME_pijRetired",[]])}) exitWith {false};

// Only accept a neck pose from the selected side. Resolve the view texture
// from the local IV catalogue, never from a client-supplied path.
if (count _pose != 4) exitWith {false};
_pose params ["_u","_v","_frame","_angle"];
if !(_u isEqualType 0 && {finite _u} && {_u >= 0} && {_u <= 1} && {(_u >= 0.5) isEqualTo (_side == "left")}
    && {_v isEqualType 0} && {finite _v} && {_v >= 0} && {_v <= 1}
    && {_angle isEqualType 0} && {finite _angle} && {abs _angle <= 45.001}
    && {_frame in ["_ej_15_right","_ej_15_left","_ej"]}) exitWith {false};
private _view = (["ej",_side] call ACME_fnc_ivSiteData) param [0,""];
if (_view == "" || {((_patient getVariable ["ACME_IV_Marks",[]]) findIf {(_x param [14,""]) == _uid}) >= 0}) exitWith {false};
private _mark = ["ej",_view,_u,_v,"hub","",_frame,_gauge,-1,1,"pij",0,1,_angle];

private _gaugeIndex = [14,16,18,20] find _gauge;
private _type = [2,1,5,6] select _gaugeIndex;
_patient setVariable ["ACME_pijWrite",[_uid,_type],false];
[_medic,_patient,"head",_type,true,2,_epoch,[],[],_uid] call ACM_circulation_fnc_setIVLocal;
_patient setVariable ["ACME_pijWrite",nil,false];
private _generation = (_patient getVariable ["ACME_medicationLineGenerations",createHashMap]) getOrDefault ["head:2",0];
private _placed = (_patient getVariable ["ACM_circulation_IV_Placement",[]]) param [0,[]];
if (_generation <= 0 || {(_placed param [2,0]) != _type}) exitWith {false};
// Install the actual hub under the same UID as the catheter. If the mark
// cannot be published, do not leave behind an invisible, usable IV.
if !([_patient,"add",[_mark],_epoch,_uid] call ACME_fnc_ivMarkCommit) exitWith {
    _patient setVariable ["ACME_pijWrite",[_uid,0],false];
    [_medic,_patient,"head",0,true,2,_epoch,[],[],_uid] call ACM_circulation_fnc_setIVLocal;
    _patient setVariable ["ACME_pijWrite",nil,false];
    false
};
_patient setVariable ["ACME_clampRate_0_true_2",-1,false];
// Set the outcome before publishing the line identity. The UID check above
// makes duplicate packets harmless even after a subsequent patency test.
if (_miss) then {
    _patient setVariable ["ACME_ivCompromised_head_2",true,true];
    // Same neck inset and gauge-specific bruise radii as ivInfiltrated.
    // The owner has no access to the operator's dialog or local puncture.
    private _radius = [0.0413,0.0294,0.0214,0.0168] select _gaugeIndex;
    private _scale = (0.017 / _radius) min 1;
    private _bruise = ["ej",_view,_u,_v,"miss","","",_gauge,serverTime,_scale,"pij",random 360,0.72,0];
    [_patient,"add",[_bruise],_epoch] call ACME_fnc_ivMarkCommit;
} else {
    _patient setVariable ["ACME_ivCompromised_head_2",nil,true];
};
private _flow = +(_patient getVariable ["ACM_circulation_FluidBagsFlow_IV",[[1,1,1],[1,1,1],[1,1,1],[1,1,1],[1,1,1],[1,1,1]]]);
private _row = +(_flow select 0);
_row set [2,1];
_flow set [0,_row];
[_patient,[["fluidBagsFlowIV",_flow]],true] call ACM_circulation_fnc_setRuntimeState;
_patient setVariable ["ACME_pijLine",[_uid,_side,_gauge,_epoch,[2,_generation,_type]],true];
[_patient,"activity",["%1 established a %2G peripheral IV in the %3 IJ",
    "%1 attempted a %2G peripheral IV in the %3 IJ"] select _miss,
    [[_medic,false,true] call ace_common_fnc_getName,_gauge,_side]] call ace_medical_treatment_fnc_addToLog;
true
