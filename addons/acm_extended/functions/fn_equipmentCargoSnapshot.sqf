/* Restart-safe removed-carrier cargo: native contents and each container's opaque ledgers.
 * This tree belongs to the patient checkpoint; do not also save its holder independently. */
if (canSuspend) exitWith {private _result = []; isNil {private _r = _this call ACME_fnc_equipmentCargoSnapshot; if (!isNil "_r") then {_result = _r;};}; _result};
params ["_container",["_depth",0],["_anybody",false]];
if (isNull _container || {_depth > 8}) exitWith {[]};
if (!local _container) exitWith {[]};
private _native = [_container] call ACME_fnc_carrierCargoSnapshot;
// This versioned tree carries opaque preparations and coolers, but no loose-
// blood exposure ledger. Refuse instead of exporting a silently freshened bag.
if (((_native select 0) findIf {([_x] call ACME_fnc_coolerBagVolume) > 0}) >= 0) exitWith {[]};
// Gear can place a carrier inside a nested pouch without changing the unit's
// top-level projection. Enroll the real physical holder before checkpointing.
// _anybody: this is part of somebody's own kit (his plate carrier beside him, a pouch in his vest) and is saved as it lies
// here, whoever a syringe or cooler in it is written down to. Enrolling takes it out of the container until the server has
// answered: a save made only once, as ACE's "Save Gear" at a death, then came back empty, and he lost the prepared syringes
// in it and all that goes with the kit. (B451)
private _clear = !_anybody || {(([_container] call ACME_fnc_inventoryLedgerNative) findIf {
    _x params ["_token","_kind"];
    private _record = missionNamespace getVariable [format ["ACME_inventoryToken_%1",_token],[]];
    private _heldBy = _record param [3,objNull];
    // (not known, under way, or whoever it is written down to has it on him too)
    count _record < 9 || {(_record select 5) != "held"}
        || {_heldBy isNotEqualTo objNull && {_heldBy isNotEqualTo _container} && {(([_heldBy,_kind] call ACME_fnc_inventoryLedgerNative) findIf {(_x select 0) == _token}) >= 0}}
}) < 0};
if (!_anybody || {!_clear}) then {
    private _tracked = missionNamespace getVariable ["ACME_inventoryTracked",[]];
    _tracked pushBackUnique _container;
    missionNamespace setVariable ["ACME_inventoryTracked",_tracked];
};
// (his own kit with something unsettled in it is enrolled within the next second, and this save says "not now")
if (!_clear) exitWith {[]};
if (!_anybody) then {[_container] call ACME_fnc_inventoryLedgerReconcile;};
private _inventory = [_container,_anybody] call ACME_fnc_inventorySnapshot;
private _coolers = [_container,"holder",_anybody] call ACME_fnc_coolerSnapshot;
if (_inventory isEqualTo [] || {_coolers isEqualTo []}) exitWith {[]};
private _children = [];
private _ok = true;
{
    private _child = [_x select 1,_depth + 1,_anybody] call ACME_fnc_equipmentCargoSnapshot;
    if (_child isEqualTo []) exitWith {_ok = false;};
    _children pushBack _child;
} forEach everyContainer _container;
if (!_ok || {!([_native,[_container] call ACME_fnc_carrierCargoSnapshot] call ACME_fnc_carrierCargoEqual)}) exitWith {[]};
private _tree = [_native,_inventory,_coolers,_children];
if !([_tree,_depth] call ACME_fnc_equipmentCargoValid) exitWith {[]};
_tree
