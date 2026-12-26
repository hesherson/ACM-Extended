/* B452: the tank the ventilator ran on is empty, out of reach or gone with whoever carried it: it goes on with the
   casualty's own tank, if he carries one with something left. Never with another medic's. A supply that was taken off on
   purpose stays off, and one that is his own already needs nothing here: his next tank is opened by itself.
   Not either where ACE's setting leaves a casualty's own equipment alone ("Allow shared equipment": No).
   Opens a new supply session as a medic's attach does (fn_ventOxygenCommit.sqf), but what is paid for already stays.
   [patient] call ACME_fnc_ventOxygenOwnTank  Returns whether it changed over. */
params [["_patient",objNull,[objNull]]];
if (isNull _patient || {!local _patient} || {!alive _patient}) exitWith {false};
private _source=_patient getVariable ["ACME_vent_o2Source",objNull];
private _epoch=[_patient] call ACME_fnc_clinicalEpoch;
private _custody=_patient getVariable ["ACME_vent_custodyId",""];
if ((_patient getVariable ["ACME_vent_o2Session",""])=="" || {_source isEqualTo _patient}
    || {!isNull _source && {!((_patient getVariable ["ACME_vent_o2Status","NONE"]) in ["EMPTY","UNAVAILABLE"])}}
    || {!(_patient getVariable ["ACME_vent_onPatient",false])} || {_custody==""}
    || {(_patient getVariable ["ACME_vent_o2Epoch",-1])!=_epoch}
    || {(_patient getVariable ["ACME_vent_o2Custody",""])!=_custody}
    || {(missionNamespace getVariable ["ace_medical_treatment_allowSharedEquipment",0]) isEqualTo 2}
    || {([_patient] call ACME_fnc_oxygenTankCarried)==""}) exitWith {false};
private _serial=(_patient getVariable ["ACME_vent_o2Serial",0])+1;
{_patient setVariable [_x select 0,_x select 1,true];} forEach [
    ["ACME_vent_o2Serial",_serial],["ACME_vent_o2Session",format ["%1:%2:%3:%4",netId _patient,_custody,_epoch,_serial]],
    ["ACME_vent_o2Source",_patient],["ACME_vent_o2Sequence",0],["ACME_vent_o2Status","VERIFYING"],["ACME_vent_o2VerifiedUntil",-1],
    ["ACME_vent_o2ReserveUnits",0],["ACME_vent_o2ReserveL",0],["ACME_vent_o2Tank",""],["ACME_vent_o2Pending",[]]
];
// (his own machine asks at once: the wait between two questions and the retry were the old tank's)
_patient setVariable ["ACME_vent_o2NextProbe",-1,false];
_patient setVariable ["ACME_vent_o2Retry",[],false];
private _medic=_patient getVariable ["ACME_vent_o2Medic",objNull];
if (!isNull _medic) then {
    ["ace_common_displayTextStructured",["Ventilator: now on the casualty's own oxygen tank.",3],_medic] call CBA_fnc_targetEvent;
};
true
