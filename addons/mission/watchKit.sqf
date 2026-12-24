// The issued pack contains hundreds of doses. Track actual remaining
// stock and partial bottle charges, never refill from defaultLoadout.
// Skip manual moves, changes of kit and any interval spanning an inventory UI.
// A change that Zeus makes to the pack on another machine is put back too: set ACME_testZoneManualMove on the unit first.
params ["_unit"];
private _opened = _unit addEventHandler ["InventoryOpened",{
    (_this#0) setVariable ["ACME_testZoneManualMove",true];
    false
}];
[{
    params ["_args","_id"];
    _args params ["_unit","_previous","_mass","_items","_tanks","_opened"];
    if (!alive _unit || {!local _unit} || {!(_unit getVariable ["ACME_testZoneInfinite",false])}) exitWith {
        if (!isNull _unit) then {_unit removeEventHandler ["InventoryOpened",_opened]};
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    private _pack = backpackContainer _unit;
    if (isNull _pack || {!isNull findDisplay 602} || {!isNull findDisplay 312}
        || {!isNull findDisplay 1127001} || {!isNull findDisplay 314}
        || {_unit getVariable ["ACME_testZoneManualMove",false]}
        || {_pack != ((_unit getVariable ["ACME_issuedContainers",[]]) param [2,objNull])}) exitWith {
        _unit setVariable ["ACME_testZoneManualMove",nil];
        _args set [1,objNull];
    };
    private _weight = loadAbs _pack;
    private _bottles = (magazinesAmmoCargo _pack) select {(_x#0) in ["ACME_OxygenTank_425","ACME_OxygenTank_255"]};
    // Bottle charge changes do not change the mass of the pack.
    if (_pack == _previous && {_weight == _mass}) exitWith {_args set [4,_bottles]};
    private _stock = getItemCargo _pack;
    if (_pack == _previous && {_weight < _mass}) then {
        // One action cannot consume several distinct stacks. Only repair
        // complete multi-class losses from the same worn pack.
        private _names = _stock#0;
        private _missing = (_items#0) select {(_x find "ACME_") == 0 && {!(_x in _names)}};
        if (count _missing >= 5) then {
            private _worn = (getItemCargo uniformContainer _unit)#0 + (getItemCargo vestContainer _unit)#0;
            {
                if !(_x in _worn) then {
                    _pack addItemCargoGlobal [_x,(_items#1) select ((_items#0) find _x)];
                };
            } forEach _missing;
            _stock = getItemCargo _pack;
            diag_log format ["[ACME] Testing Zone pack lost %1 item classes at once",count _missing];
        };
        if (_bottles isEqualTo [] && {count _tanks >= 2} && {(_tanks#0#0) != (_tanks#1#0)}
            && {isNull (_unit getVariable ["ACME_nrb_handBottle",objNull])}
            && {((magazineCargo uniformContainer _unit + magazineCargo vestContainer _unit) findIf {
                _x in ["ACME_OxygenTank_425","ACME_OxygenTank_255"]
            }) < 0}) then {
            {_pack addMagazineAmmoCargo [_x#0,1,_x#1]} forEach _tanks;
            _bottles = _tanks;
            diag_log "[ACME] Testing Zone pack lost both cylinder types at once";
        };
    };
    _args set [1,_pack];
    _args set [2,loadAbs _pack];
    _args set [3,_stock];
    _args set [4,_bottles];
},.4,[_unit,objNull,-1,[[],[]],[],_opened]] call CBA_fnc_addPerFrameHandler;
