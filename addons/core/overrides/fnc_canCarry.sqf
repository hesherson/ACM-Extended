#include "..\script_component.hpp"
/*
 * Author: commy2, Dystopian
 * Checks if unit can carry the object. Doesn't check weight.
 *
 * Arguments:
 * 0: Unit that should do the carrying <OBJECT>
 * 1: Object to carry <OBJECT>
 *
 * Return Value:
 * Can the unit carry the object? <BOOL>
 *
 * Example:
 * [player, cursorTarget] call ace_dragging_fnc_canCarry
 *
 * Public: No
 */

params ["_unit", "_target"];
private _acmeReconcile = "B106:ace321Carry";

private _alive = alive _target;
private _isPerson = _target isKindOf "CAManBase";

if !(
    (_alive || _isPerson)
    && {_target getVariable [QACEGVAR(dragging,canCarry), false]}
    && {!_isPerson || {isNull objectParent _target}}
) exitWith {false};

if !([_unit, _target, []] call ACEFUNC(common,canInteractWith)) exitWith {false};

// One thing at a time: not with a load in front of him or an IV bag held up, nor while he compresses or bags. A tow or a
// litter's handle he lets go of by himself as this begins (acme_sked_fnc_holding).
if (!isNil "acme_sked_fnc_holding" && {[_unit, "stays"] call acme_sked_fnc_holding}) exitWith {false};

// A litter in a vehicle comes out with "Unload litter". One that is lifted, held, dragged or on the hoist belongs to
// those who have it: carried off, it left them holding nothing and its casualty behind.
if (_target isKindOf "ACME_SKED_Base" && {
    !isNull (_target getVariable ["acme_sked_inVehicle", objNull])
    || {_target getVariable ["acme_sked_lifted", false]}
    || {((_target getVariable ["acme_sked_bearers", []]) findIf {!isNull _x}) >= 0}
    || {!isNull (_target getVariable ["acme_drag_by", objNull])}
    || {!isNull (_target getVariable ["acme_hoistHook", objNull])}
    || {(_target getVariable ["acme_slingWork", []]) isNotEqualTo []}
    || {_target getVariable ["acme_hoistRigged", false]}
    // (being mounted on a carrier, folded or unfolded: as fn_dragCan.sqf)
    || {_target getVariable ["acme_talon_busy", false]}
    // (somebody is being strapped into it: fn_canHandleEmpty.sqf)
    || {isNull (_target getVariable ["acme_sked_patient", objNull])
        && {serverTime - ((_target getVariable ["acme_sked_placer", []]) param [1, -100]) < 30}}
}) exitWith {false};

// Not while somebody compresses his chest or bags him (review 2026-11-27): the provider is held at the casualty and
// went along in his pose, kneeling in the air on a carry, with the compressions still counting.
if (_isPerson && {
    [_target getVariable [QEGVAR(circulation,CPR_Medic), objNull], _target] call EFUNC(circulation,cprSessionValid)
    || {[_target getVariable [QEGVAR(breathing,BVM_Medic), objNull], _target] call EFUNC(breathing,bvmSessionValid)}
}) exitWith {false};

// #2644 - Units with injured legs cannot bear the extra weight of carrying an object
// The fireman carry animation does not slow down for injured legs, so you could carry and run
if ((_unit getHitPointDamage "HitLegs") >= 0.5) exitWith {false};

// Units need to be unconscious or limping; Units also need to not be in ragdoll if alive, as that causes desync issues
if (_isPerson) exitWith {
    ((!_alive) && {missionNamespace getVariable [QACEGVAR(dragging,canMoveDead), true]}) ||
    {_alive && {_target getVariable ["ACME_obtunded", false]}} ||
    {(isAwake _target) && // not ragdolled if alive
    {!(_target call ACEFUNC(common,isAwake)) ||
    {_target getVariable [QGVAR(Lying_State), false] ||
    {_target getHitPointDamage "HitLegs" >= 0.5 ||
    {_target getVariable ["ACME_XStat_impaired", false]}}}}}
};

// Static weapons need to be empty for carrying (ignore UAV AI)
if (_target isKindOf "StaticWeapon") exitWith {
    (crew _target) findIf {!unitIsUAV _x} == -1
};

// Check max items for WeaponHolders
if (["WeaponHolder", "WeaponHolderSimulated"] findIf {_target isKindOf _x} != -1) exitWith {
    (count (weaponCargo _target + magazineCargo _target + itemCargo _target)) <= MAX_DRAGGED_ITEMS
};

true // return
