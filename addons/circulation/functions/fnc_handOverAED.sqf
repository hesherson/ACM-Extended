#include "..\script_component.hpp"
/*
 * Author: mavis
 * B452: the medic whose LifePak the sensors hang on is too far away (or left the game). A medic beside the casualty who has
 * a LifePak of his own, and nobody else on it, plugs the sensors into his: they stay on, and the readings go on. Until then
 * all of them came off. Runs where the casualty is local, at the end of the leash (fnc_handleAED.sqf).
 *
 * Arguments:
 * 0: Patient <OBJECT>
 * 1: Medic who left <OBJECT>
 *
 * Return Value:
 * Somebody took over <BOOL>
 *
 * Example:
 * [cursorTarget, player] call ACM_circulation_fnc_handOverAED;
 *
 * Public: No
 */

params [["_patient",objNull,[objNull]],["_medic",objNull,[objNull]]];
if (isNull _patient || {!local _patient} || {!([_patient] call ACM_circulation_fnc_hasAED)}) exitWith {false};
private _limit = missionNamespace getVariable ["ACM_circulation_AEDDistanceLimit",5];
private _near = (allPlayers - [_medic,_patient]) select {
    alive _x && {[_x] call ace_common_fnc_isAwake}
    && {[_x,_patient] call ACME_fnc_sameCabin}
    && {([_x,_patient] call ACME_fnc_patientInteractionDistance) <= _limit}
    && {[_x,missionNamespace getVariable ["ACM_circulation_allowAED",0]] call ace_medical_treatment_fnc_isMedic}
    && {([_x,"ACME_AED"] call ACME_fnc_itemCount) > 0}
    && {
        private _other = _x getVariable ["ACM_circulation_AED_Target_Patient",objNull];
        isNull _other || {_other isEqualTo _patient} || {!([_other] call ACM_circulation_fnc_hasAED)}
    }
};
if (_near isEqualTo []) exitWith {false};
private _distances = _near apply {_x distance _patient};
private _next = _near select (_distances find (selectMin _distances));
private _name = [_next,false,true] call ace_common_fnc_getName;

[_patient getVariable ["ACM_circulation_AED_PFH",-1]] call CBA_fnc_removePerFrameHandler;
_patient setVariable ["ACM_circulation_AED_PFH",-1];
if (!isNull _medic) then {
    if ((_medic getVariable ["ACM_circulation_AED_Target_Patient",objNull]) isEqualTo _patient) then {
        _medic setVariable ["ACM_circulation_AED_Target_Patient",objNull,true];
        _medic setVariable ["ACM_circulation_AED_Medic_InUse",false,true];
    };
    ["ace_common_displayTextStructured",[format ["The casualty is on the LifePak of %1 now.",_name],3],_medic] call CBA_fnc_targetEvent;
};
// (an analysis or a charge under way goes on, as after a change of the machine that owns him)
[_next,_patient,true] call ACM_circulation_fnc_handleAED;
["ace_common_displayTextStructured",["You took over the casualty's sensors with your LifePak.",3],_next] call CBA_fnc_targetEvent;
[_patient,"activity","%1 took over the LifePak",[_name]] call ace_medical_treatment_fnc_addToLog;
true
