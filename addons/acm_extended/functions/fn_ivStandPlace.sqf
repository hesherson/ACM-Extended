/* Server-only. Cargo commands target the worn container directly. Restoring
 * its original limit leaves only this funded token over capacity. */
params ["_actor", "_class", "_token"];
if (!isServer || {isNull _actor}) exitWith {false};
private _worn = [uniformContainer _actor, vestContainer _actor, backpackContainer _actor] select {!isNull _x};
private _tuple = [_class, _token];
if ((_worn findIf {_tuple in magazinesAmmoCargo _x}) >= 0) exitWith {true};
if (_worn isEqualTo []) exitWith {false};
private _at = _worn findIf {_x canAdd [_class, 1]};
private _container = _worn select (_at max 0);
private _limit = maxLoad _container;
if (_at < 0) then {
    _container setMaxLoad (_limit max (loadAbs _container + getNumber (configFile >> "CfgMagazines" >> _class >> "mass") + 1));
};
_container addMagazineAmmoCargo [_class, 1, _token];
if (_at < 0) then {_container setMaxLoad _limit;};
_tuple in magazinesAmmoCargo _container
