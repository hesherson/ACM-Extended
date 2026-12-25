/* Only the source's committed receipt can grant prepaid gas; duplicate ACK cannot grant twice. */
params [["_patient",objNull,[objNull]],["_source",objNull,[objNull]],["_session","",[""]],
    ["_sequence",0,[0]],["_kind","",[""]],["_ok",false,[false]],["_remaining",0,[0]]];
if (isNull _patient || {!local _patient} || {isNull _source}) exitWith {};
private _pending=_patient getVariable ["ACME_vent_o2Pending",[]];
if (count _pending!=4 || {(_pending select 0)!=_session} || {(_pending select 1)!=_sequence}
    || {(_pending select 2)!=_kind} || {(_patient getVariable ["ACME_vent_o2Session",""])!=_session}
    || {!((_patient getVariable ["ACME_vent_o2Source",objNull]) isEqualTo _source)}
    || {(_patient getVariable ["ACME_vent_o2Epoch",-1])!=([_patient] call ACME_fnc_clinicalEpoch)}
    || {(_patient getVariable ["ACME_vent_o2Custody",""])!=(_patient getVariable ["ACME_vent_custodyId",""])}) exitWith {};
private _receipt=(_source getVariable ["ACME_vent_o2DrawLedger",createHashMap]) getOrDefault [_session,[]];
if !(count _receipt==7 && {(_receipt select 0)==_sequence} && {(_receipt select 1)==_kind}
    && {(_receipt select 2) isEqualTo _ok} && {(_receipt select 3)==_remaining}
    && {(_receipt select 4) isEqualTo _patient}) exitWith {};
// The receipt names the tank (M9 or D) and the litres left; one drawn unit credits that tank's own
// litres per unit from ACME_fnc_oxygenTankTypes.
private _tankName=_receipt select 5;
private _types=call ACME_fnc_oxygenTankTypes;
(_types select ((_types findIf {(_x select 4)==_tankName}) max 0)) params ["","","_fullUnits","_fullLitres"];
if (_ok && {_kind=="draw"}) then {
    [_patient,"ACME_vent_o2Credit",(_patient getVariable ["ACME_vent_o2Credit",0])+(_fullLitres/_fullUnits)] call ACME_fnc_setVarNet;
};
{[_patient,_x select 0,_x select 1] call ACME_fnc_setVarNet;} forEach [
    ["ACME_vent_o2ReserveUnits",_remaining],["ACME_vent_o2ReserveL",_receipt select 6],["ACME_vent_o2Tank",_tankName]
];
_patient setVariable ["ACME_vent_o2Pending",[],true];
// Asked again after 4 s (every second, this was most of a ventilator's traffic). The answer holds for longer than that
// and a retry together, or he would be on room air between two questions. Distance is read live (fn_ventOxygenState.sqf).
_patient setVariable ["ACME_vent_o2VerifiedUntil",if (_ok) then {serverTime+7} else {-1},true];
_patient setVariable ["ACME_vent_o2NextProbe",serverTime+4,false];
[_patient,"ACME_vent_o2Status",if (_ok) then {"READY"} else {if (_remaining==0) then {"EMPTY"} else {"UNAVAILABLE"}}] call ACME_fnc_setVarNet;
