/* Materialize one unit only after native readback proves placement. */
params ["_owner","_entry",["_manual",true]];
_entry params ["_class","_warm"];
if (isNull _owner || {!local _owner}) exitWith {false};
if (_warm >= ([_class] call ACME_fnc_bloodWarmLimit) && {(["spoil"] call ACME_fnc_bloodTiming)}) then {_class=[_class] call ACME_fnc_bloodSpoiledClass;};
if ((_class find "ACME_SpoiledBlood")!=0 && {count (_owner getVariable ["ACME_bloodSeedPending",createHashMap])>=128}) exitWith {false};
private _before = { _x == _class } count ((uniformItems _owner)+(vestItems _owner)+(backpackItems _owner));
// B443: only real container room counts, as in the inventory ledger. The plain check also refused a soldier past
// the game's own carry limit, so every draw from a cooler failed for a heavily loaded medic (and the Testing Zone kit).
if !(_owner canAdd [_class,1,true]) exitWith {false};
missionNamespace setVariable ["ACME_coolerAutoStoreSuppressUntil",diag_tickTime+5];
missionNamespace setVariable ["ACME_coolerAutoStoreBusy",true];
_owner addItem _class;
if (({ _x == _class } count ((uniformItems _owner)+(vestItems _owner)+(backpackItems _owner))) == _before) then {
    // The add can still be refused for the carry limit; a worn container with room takes the unit directly.
    {
        if (!isNull _x && {_x canAdd _class}) exitWith {_x addItemCargoGlobal [_class,1];};
    } forEach [uniformContainer _owner, vestContainer _owner, backpackContainer _owner];
};
missionNamespace setVariable ["ACME_coolerAutoStoreBusy",false];
private _after = { _x == _class } count ((uniformItems _owner)+(vestItems _owner)+(backpackItems _owner));
if (_after != _before+1) exitWith {false};
if ((_class find "ACME_SpoiledBlood")!=0) then {
    private _serial=(missionNamespace getVariable ["ACME_bloodExposureSerial",0])+1;
    missionNamespace setVariable ["ACME_bloodExposureSerial",_serial];
    private _request=[clientOwner,_serial];
    private _seeds=_owner getVariable ["ACME_bloodSeedPending",createHashMap];
    _seeds set [str _request,[_class,_request,_warm,([] call ACME_fnc_clinicalClock),serverTime,_after]];
    _owner setVariable ["ACME_bloodSeedPending",_seeds,true];
    ["ACME_bloodExposureRequest",["seed",_owner,_class,_request,_warm,([] call ACME_fnc_clinicalClock),_after]] call CBA_fnc_serverEvent;
};
if (_manual) then {missionNamespace setVariable ["ACME_coolerManualOut",(missionNamespace getVariable ["ACME_coolerManualOut",0])+1];};
true
