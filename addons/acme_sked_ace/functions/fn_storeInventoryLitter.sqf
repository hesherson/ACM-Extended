// The server serializes competing pickup requests and writes to the actual inventory container.
params ["_actor", "_target", "_item", ["_fromCargo",false]];
private _containers = [backpackContainer _actor, vestContainer _actor, uniformContainer _actor];
private _idx = _containers findIf {!isNull _x && {_x canAdd _item}};
if (_idx < 0) exitWith {false};
private _container = _containers select _idx;
private _before = {_x == _item} count itemCargo _container;
_container addItemCargoGlobal [_item, 1];
if (({_x == _item} count itemCargo _container) != _before + 1) exitWith {false};
if (_fromCargo) exitWith {
    private _stock = {_x == _item} count itemCargo _target;
    if (_stock > 0) then {_target addItemCargoGlobal [_item,-1];};
    if (_stock <= 0 || {({_x == _item} count itemCargo _target) != _stock - 1}) exitWith {
        _container addItemCargoGlobal [_item,-1];
        false
    };
    true
};
_target setVariable ["acme_talon_busy", true, true];
deleteVehicle _target;
true
