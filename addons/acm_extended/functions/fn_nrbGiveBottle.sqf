// The hand-held cylinder has its own cargo slot, so reserve draws cannot switch to a second tank.
params ["_mode","_medic","_patient",["_session",""],["_until",-1]];
private _ready = {
    alive _medic && {alive _patient} && {_medic isNotEqualTo _patient} && {_medic distance _patient < 3}
    && {stance _patient == "STAND"} && {stance _medic in ["STAND","CROUCH"]} && {isNull objectParent _patient}
    && {isNull objectParent _medic} && {(isNull attachedTo _patient && {isNull (_patient getVariable ["acme_sked_litter",objNull])})} && {!(_patient getVariable ["ACM_core_Lying_State",false])}
    && {!(_patient getVariable ["ACE_isUnconscious",false])} && {!(_medic getVariable ["ACE_isUnconscious",false])}
    && {_patient getVariable ["ACME_nrb_on",false]} && {_patient getVariable ["ACME_nrb_hasO2",false]}
    && {(_patient getVariable ["ACME_nrb_oxygenSource",objNull]) isEqualTo _medic}
    && {isNull (_patient getVariable ["ACME_nrb_handBottle",objNull])}
};
if (_mode == "can") exitWith {call _ready && {(([_medic,true] call ACME_fnc_oxygenTankCarried) param [3,-1]) in [0,1,2]}};
if (_mode == "give") exitWith {
    ["ACME_nrbBottle",["reserve",_medic,_patient,_patient getVariable ["ACME_nrb_session",""]],_patient] call CBA_fnc_targetEvent;
};
if (_session == "" || {_session != (_patient getVariable ["ACME_nrb_session",""])} || {!(call _ready)}) exitWith {};
if (_mode == "reserve" && {local _patient}) exitWith {
    if ((_patient getVariable ["ACME_nrb_drawPending",[]]) isNotEqualTo []) exitWith {
        ["ACME_ivStandMessage",["Oxygen flow is updating. Try handing over the bottle again.",2],_medic] call CBA_fnc_targetEvent;
    };
    if (serverTime < (_patient getVariable ["ACME_nrb_handoffUntil",-1])) exitWith {};
    _until = serverTime + 4;
    _patient setVariable ["ACME_nrb_handoffUntil",_until,true];
    ["ACME_nrbBottle",["transfer",_medic,_patient,_session,_until]] call CBA_fnc_serverEvent;
};
if (_mode != "transfer" || {!isServer} || {serverTime >= _until}) exitWith {};
private _tank = [_medic,true] call ACME_fnc_oxygenTankCarried;
private _index = _tank param [3,-1];
if !(_index in [0,1,2]) exitWith {};
private _origin = [uniformContainer _medic,vestContainer _medic,backpackContainer _medic] select _index;
private _mag = _tank select 1;
private _charge = _tank select 4;
private _matches = {[_mag,_charge] isEqualTo _x} count magazinesAmmoCargo _origin;
if (_matches == 0) exitWith {};
private _holder = createVehicle ["GroundWeaponHolder_Scripted",getPosATL _patient,[],0,"CAN_COLLIDE"];
_holder hideObjectGlobal true;
_holder attachTo [_patient,[0,0,0]];
_origin addMagazineAmmoCargo [_mag,-1,_charge];
if (({[_mag,_charge] isEqualTo _x} count magazinesAmmoCargo _origin) >= _matches) exitWith {deleteVehicle _holder;};
_holder addMagazineAmmoCargo [_mag,1,_charge];
if !([_mag,_charge] in magazinesAmmoCargo _holder) exitWith {_origin addMagazineAmmoCargo [_mag,1,_charge]; deleteVehicle _holder;};
_patient setVariable ["ACME_nrb_handBottle",_holder,true];
_patient setVariable ["ACME_nrb_oxygenSource",_patient,true];
ACME_nrb_handBottles pushBack [_patient,_session,_holder];
