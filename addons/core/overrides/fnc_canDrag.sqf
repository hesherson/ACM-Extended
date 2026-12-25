#include "..\script_component.hpp"
/*
 * Author: commy2, Dystopian
 * Checks if unit can drag the object. Doesn't check weight.
 *
 * Arguments:
 * 0: Unit that should do the dragging <OBJECT>
 * 1: Object to drag <OBJECT>
 *
 * Return Value:
 * Can the unit drag the object? <BOOL>
 *
 * Example:
 * [player, cursorTarget] call ace_dragging_fnc_canDrag
 *
 * Public: No
 */

params ["_unit", "_target"];
private _acmeReconcile = "B106:ace321Drag";

private _alive = alive _target;
private _isPerson = _target isKindOf "CAManBase";

if !(
    simulationEnabled _target && {(_alive || _isPerson)}
    && {_target getVariable [QACEGVAR(dragging,canDrag), false]}
    && {!_isPerson || {isNull objectParent _target}}
) exitWith {false};

if !([_unit, _target, ["isNotSwimming"]] call ACEFUNC(common,canInteractWith)) exitWith {false};

// One thing at a time: not with a load in front of him or an IV bag held up, nor while he compresses or bags. A tow or a
// litter's handle he lets go of by himself as this begins (acme_sked_fnc_holding).
if (!isNil "acme_sked_fnc_holding" && {[_unit, "stays"] call acme_sked_fnc_holding}) exitWith {false};

// Not while somebody compresses his chest or bags him (review 2026-11-27): the provider is held at the casualty and
// went along in his pose, kneeling in the air on a carry, with the compressions still counting.
if (_isPerson && {
    [_target getVariable [QEGVAR(circulation,CPR_Medic), objNull], _target] call EFUNC(circulation,cprSessionValid)
    || {[_target getVariable [QEGVAR(breathing,BVM_Medic), objNull], _target] call EFUNC(breathing,bvmSessionValid)}
}) exitWith {false};

// Units need to be unconscious or limping; Units also need to not be in ragdoll if alive, as that causes desync issues
if (_isPerson && {!isNil "acme_sked_fnc_dragEquipment"} && {!([_unit,_target] call acme_sked_fnc_dragEquipment)}) exitWith {false};
if (_isPerson) exitWith {
    ((!_alive) && {missionNamespace getVariable [QACEGVAR(dragging,canMoveDead), true]}) ||
    {_alive && {_target getVariable ["ACME_obtunded", false]}} ||
    {(isAwake _target) && // not ragdolled if alive
    {!(_target call ACEFUNC(common,isAwake)) ||
    {_target getVariable [QGVAR(Lying_State), false] ||
    {_target getHitPointDamage "HitLegs" >= 0.5 ||
    {_target getVariable ["ACME_XStat_impaired", false]}}}}}
};

// Static weapons need to be empty for dragging (ignore UAV AI)
if (_target isKindOf "StaticWeapon") exitWith {
    (crew _target) findIf {!unitIsUAV _x} == -1
};

// Check max items for WeaponHolders
if (["WeaponHolder", "WeaponHolderSimulated"] findIf {_target isKindOf _x} != -1) exitWith {
    (count (weaponCargo _target + magazineCargo _target + itemCargo _target)) <= MAX_DRAGGED_ITEMS
};

true // return
