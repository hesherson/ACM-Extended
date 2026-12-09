/* Inventory placement already completed on the server. A late client event
 * can refresh its original owner, but cannot credit the newly controlled unit. */
params ["_actor","_patient","_stand","_setId",["_route",[]]];
if (isNull _actor || {!local _actor}) exitWith {};
private _tracked = missionNamespace getVariable ["ACME_inventoryTracked",[]];
_tracked pushBackUnique _actor;
missionNamespace setVariable ["ACME_inventoryTracked",_tracked];
[_actor] call ACME_fnc_inventoryLedgerReconcile;
if (!hasInterface || {_actor isNotEqualTo (call ACME_fnc_controlledProvider)}) exitWith {};
if (isNull _patient) exitWith {[_actor,"Set returned to your inventory."] call ACME_fnc_clinicalNotice};
private _display = findDisplay 86000;
[{
    params ["_actor","_setId"];
    if (!local _actor) exitWith {true};
    [_actor] call ACME_fnc_inventoryLedgerReconcile;
    [_actor,"prepared",_setId] call ACME_fnc_inventoryLedgerPossessed
}, {
    params ["_actor","_setId","_patient","_stand","_route","_display"];
    if (!local _actor || {_actor isNotEqualTo (call ACME_fnc_controlledProvider)} || {!alive _patient}
        || {!([_actor,_stand] call ACME_fnc_ivStandInReach)} || {_patient distance _stand > (missionNamespace getVariable ["ACME_hang_leash",3]) && {!([_stand,_patient] call ACME_fnc_ivCordReach)}}) exitWith {};
    if (_route isNotEqualTo []) exitWith {
        private _current = [missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target",objNull],
            missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart",""],
            missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV",true],
            missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite",-1]];
        private _intent = _actor getVariable ["ACME_poleSelection",[]];
        if (isNull _display || {_display isNotEqualTo findDisplay 86000} || {_intent isNotEqualTo [_display,_route]}
            || {_current isNotEqualTo (_route select [0,4])}
            || {(_route select 4) != ([_patient] call ACME_fnc_clinicalEpoch)}
            || {(missionNamespace getVariable ["ACME_piggybackPending",[]]) isNotEqualTo []}) exitWith {};
        _actor setVariable ["ACME_poleSelection",[]];
        _actor setVariable ["ACME_ivStand_connect",[_stand,_patient,_setId,CBA_missionTime + 180,[]]];
        [_setId] call ACME_fnc_hangPreparedSet;
    };
    if (!isNull findDisplay 86000 && {(missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target",objNull]) isNotEqualTo _patient}) exitWith {};
    _actor setVariable ["ACME_ivStand_connect",[_stand,_patient,_setId,CBA_missionTime + 180,[]]];
    private _parts = ["leftarm","rightarm","leftleg","rightleg","body","head"] select {
        [_patient,_x,0,-1] call ACM_circulation_fnc_hasIV || {[_patient,_x,0] call ACM_circulation_fnc_hasIO}
    };
    if (_parts isNotEqualTo []) then {[_actor,_patient,_parts select 0] call ACM_circulation_fnc_openTransfusionMenu;};
}, [_actor,_setId,_patient,_stand,_route,_display],8,{
    params ["_actor"];
    if (_actor isEqualTo (call ACME_fnc_controlledProvider)) then {[_actor,"The set is in your inventory. Reopen Prepared IV Sets."] call ACME_fnc_clinicalNotice;};
}] call CBA_fnc_waitUntilAndExecute;
