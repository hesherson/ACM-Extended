// A plate carrier that came off for the chest and cannot go back on yet (ACME_fnc_chestAccessVestRestore).
private _man = {
    params ["_at"];
    private _u = (createGroup [west, true]) createUnit ["B_Soldier_F", _at, [], 0, "CAN_COLLIDE"];
    _u disableAI "ALL"; _u addVest "V_PlateCarrier1_rgr"; _u allowDamage false; sleep 0.5;
    _u
};
private _down = {
    params ["_at"];
    private _u = [_at] call _man;
    [_u, true, 600, true] call ace_medical_fnc_setUnconscious; sleep 3;
    _u
};
// the carrier comes off for a look at the chest and the medic is done with it
private _look = {
    params ["_p", "_m"];
    [_p, _m, "ALO", true, "acme_inspectchest", ""] call ACME_fnc_chestAccessVestEvent;
    private _off = [{(count (_p getVariable ["ACME_chestAccess_vestLoadout", []])) == 2 && {(_p getVariable ["ACME_chestAccess_vestBusy", ""]) == ""}}, 12] call ALO_wait;
    _off
};
private _waits = {count (missionNamespace getVariable ["CBA_common_waitUntilAndExecArray", []])};
private _medic = [[4100, 4100, 0]] call _man;

// ======== somebody bags him: the return waits, and waits only once ========
private _p = [[4101, 4100, 0]] call _down;
private _off = [_p, _medic] call _look;
["the carrier comes off for the chest", _off && {vest _p == ""}, format ["parked %1, worn '%2'", _off, vest _p]] call ALO_case;
// (the medic holds the bag and rests between two breaths)
[_p, [["bvmMedic", _medic]], true] call ACM_breathing_fnc_setRuntimeState;
sleep 0.5;
private _before = call _waits;
[_p, _medic, "ALO", false, "acme_inspectchest", ""] call ACME_fnc_chestAccessVestEvent;
private _t = time; private _bagged = true;
while {time - _t < 20} do {sleep 0.5; if !([_p] call ACME_fnc_chestAccessManeuverActive) then {_bagged = false}};
private _more = (call _waits) - _before;
["bagged for 20 s: no waits pile up", _bagged && {_more <= 5}, format ["%1 more waits than before (%2 now), bagged all the time %3", _more, call _waits, _bagged]] call ALO_case;
["and he does not wear it", vest _p == "", format ["worn '%1'", vest _p]] call ALO_case;
[_p, [["bvmMedic", objNull]], true] call ACM_breathing_fnc_setRuntimeState;
private _on = [{vest _p != "" && {(count (_p getVariable ["ACME_chestAccess_vestLoadout", []])) == 0}}, 12] call ALO_wait;
["the bag is put away: he gets it back", _on, format ["worn '%1'", vest _p]] call ALO_case;

// ======== strapped down while it was off, then a seat: the chest is free ========
private _s = [[4111, 4100, 0]] call _down;
private _medic2 = [[4110, 4100, 0]] call _man;
_off = [_s, _medic2] call _look;
[_s] call acme_sked_fnc_gearHide; sleep 0.5;
private _bare = (_s getVariable ["acme_sked_gear", []]) isNotEqualTo [];
[_s, _medic2, "ALO", false, "acme_inspectchest", ""] call ACME_fnc_chestAccessVestEvent;
sleep 2;
["undressed: the carrier stays beside him", _off && {_bare} && {(count (_s getVariable ["ACME_chestAccess_vestLoadout", []])) == 2} && {vest _s == ""},
    format ["parked first %1, undressed %2, worn '%3'", _off, _bare, vest _s]] call ALO_case;
private _car = createVehicle ["B_Truck_01_transport_F", [4120, 4100, 0], [], 0, "NONE"];
_s moveInCargo _car;
private _in = [{!isNull objectParent _s}, 5] call ALO_wait;
{
    _x params ["_class", "_context", "_ready"];
    if (_context == "access") then {[_s, _medic2, "ALO2", true, _class, ""] call ACME_fnc_chestAccessVestEvent} else {
        // (as ACME_fnc_chestSealPatientBegin leaves it for this preparation)
        _s setVariable ["ACME_CS_vestLoadout", +(_s getVariable ["ACME_chestAccess_vestLoadout", []]), true];
        _s setVariable ["ACME_CS_PreparationToken", "ALO", true]; _s setVariable ["ACME_CS_ProcedureTokens", ["ALO"], true];
        _s setVariable [_ready, -1, true];
        [_s, _medic2, "chestseal", false] call ACME_fnc_chestAccessVestAcquire;
    };
    private _free = [{(_s getVariable [_ready, -1]) >= 0}, 5] call ALO_wait;
    [format ["%1 in a seat: the chest is free at once", _class], _in && {_free}, format ["in the truck %1, ready %2", _in, _s getVariable [_ready, -1]]] call ALO_case;
} forEach [["thoracostomy", "access", "ACME_chestAccess_readyServer"], ["chest seal", "chestseal", "ACME_CS_vestReadyServer"]];
