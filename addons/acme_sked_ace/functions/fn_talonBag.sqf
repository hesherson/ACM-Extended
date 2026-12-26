/*
 * The Talon II carry bag, worn in the launcher slot: a folded Talon II goes in, comes out, and is laid out from it.
 * The bag sits in the launcher slot (tools/build_talon_carry_bag.py; each machine draws it, fn_talonWorn.sqf):
 * ACME_TalonCarryBag on the left half of the back when there is no backpack, ACME_TalonCarryBag_Pack right beside
 * the backpack's left side when there is one that covers the left half of the back (Kitbag and the like). r8b
 * (2026-12-15 QA): a backpack that leaves the left half free (the Spiritus Delta Bag sits on the right half) gets the
 * no-backpack bag, on the back: the _Pack bag beside it stood off the shoulder with its strap through the air. The
 * backpack's left edge is read once per class from its model (local simple object, bounding box) and kept.
 * Arguments: 0: mode, 1: unit, 2: (ground) the folded Talon II.
 * Modes: "has", "canPack", "pack", "canUnpack", "unpack", "canGround", "ground", "give" (runs where the unit is local),
 * "fit" (wears the model that suits the unit's backpack, or lack of one).
 */
params ["_mode", "_unit", ["_target", objNull]];
#define BAGS ["ACME_TalonCarryBag", "ACME_TalonCarryBag_Pack"]
#define ITEM "ACME_TestZone_Talon"
// a backpack whose model reaches no further left of the spine (model x, + to his right) than this leaves the left half
// of the back free for the bag
#define LEFT_FREE -0.04
// r8c: backpacks that sit on the right half of the back although their model's outline (shoulder straps over both
// shoulders) reaches as far left as a Kitbag's: the Spiritus Delta Bag (SPDB_, its left edge reads -0.215 like the
// Kitbag's -0.215). Any other mod can mark a slim pack with acme_slimPack = 1 in its CfgVehicles class.
#define SLIM_PREFIXES ["SPDB_"]
private _free = {
    params ["_unit"];
    alive _unit && {local _unit} && {isNull objectParent _unit} && {!(_unit getVariable ["ACE_isUnconscious", false])}
};
private _coversLeft = {
    params ["_pack"];
    if (_pack == "") exitWith {false};
    if (SLIM_PREFIXES findIf {(toUpper _pack) find _x == 0} >= 0) exitWith {false};
    if (getNumber (configFile >> "CfgVehicles" >> _pack >> "acme_slimPack") == 1) exitWith {false};
    if (isNil "acme_sked_packLeft") then {acme_sked_packLeft = createHashMap};
    private _left = acme_sked_packLeft getOrDefault [_pack, 1e9];
    if (_left == 1e9) then {
        _left = -1;     // unknown model: as before, the bag beside the pack
        private _model = getText (configFile >> "CfgVehicles" >> _pack >> "model");
        if (_model != "") then {
            if !(".p3d" in toLower _model) then {_model = _model + ".p3d"};
            private _o = createSimpleObject [_model, [0, 0, -1000], true];
            if (!isNull _o) then {
                _left = ((boundingBoxReal _o) select 0) select 0;
                deleteVehicle _o;
            };
        };
        acme_sked_packLeft set [_pack, _left];
    };
    _left < LEFT_FREE
};
switch (_mode) do {
    case "coversLeft": {[backpack _unit] call _coversLeft};
    case "has": {secondaryWeapon _unit in BAGS};
    case "fit": {
        private _have = secondaryWeapon _unit;
        if !(local _unit && {_have in BAGS}) exitWith {};
        private _want = BAGS select ([0, 1] select ([backpack _unit] call _coversLeft));
        if (_have == _want) exitWith {};
        private _current = currentWeapon _unit;
        _unit removeWeapon _have;
        _unit addWeapon _want;
        // the bag is never in the hands
        if (_current != "" && {_current != _have}) then {_unit selectWeapon _current};
    };
    case "give": {
        if (!local _unit) exitWith {};
        if (secondaryWeapon _unit == "") exitWith {
            _unit addWeapon (BAGS select 0);
            ["fit", _unit] call acme_sked_fnc_talonBag;
        };
        // the slot was taken meanwhile: the folded Talon II goes in the inventory, or at the feet
        if (_unit canAdd ITEM) exitWith {_unit addItem ITEM};
        private _holder = createVehicle ["GroundWeaponHolder", _unit getRelPos [0.6, 0], [], 0, "CAN_COLLIDE"];
        _holder addItemCargoGlobal [ITEM, 1];
    };
    case "canPack": {[_unit] call _free && {secondaryWeapon _unit == ""} && {([_unit, ITEM, false] call ACME_fnc_itemCount) > 0}};
    case "pack": {
        if !(["canPack", _unit] call acme_sked_fnc_talonBag) exitWith {};
        [3, [_unit], {
            params ["_args"];
            _args params ["_unit"];
            if !(["canPack", _unit] call acme_sked_fnc_talonBag) exitWith {};
            if !([_unit, ITEM] call ACME_fnc_itemTake) exitWith {};
            ["give", _unit] call acme_sked_fnc_talonBag;
        }, {}, "Packing Talon II into its carry bag...", {
            ["canPack", (_this select 0) select 0] call acme_sked_fnc_talonBag
        }] call ace_common_fnc_progressBar;
    };
    case "canUnpack": {[_unit] call _free && {["has", _unit] call acme_sked_fnc_talonBag} && {_unit canAdd ITEM}};
    case "unpack": {
        if !(["canUnpack", _unit] call acme_sked_fnc_talonBag) exitWith {};
        [3, [_unit], {
            params ["_args"];
            _args params ["_unit"];
            if !(["canUnpack", _unit] call acme_sked_fnc_talonBag) exitWith {};
            _unit removeWeapon secondaryWeapon _unit;
            _unit addItem ITEM;
        }, {}, "Taking Talon II out of its carry bag...", {
            ["canUnpack", (_this select 0) select 0] call acme_sked_fnc_talonBag
        }] call ace_common_fnc_progressBar;
    };
    case "canGround": {
        [_unit] call _free && {secondaryWeapon _unit == ""} && {typeOf _target == "ACME_Talon_Folded"}
            && {[_unit, _target] call acme_sked_fnc_canHandleEmpty}
    };
    case "ground": {
        if !(["canGround", _unit, _target] call acme_sked_fnc_talonBag) exitWith {};
        [3, [_unit, _target], {
            params ["_args"];
            _args params ["_unit", "_target"];
            if !(["canGround", _unit, _target] call acme_sked_fnc_talonBag) exitWith {};
            // the server takes the litter away and hands the bag back (fn_request.sqf, "bagTalon")
            [_unit, "bagTalon", _target] call acme_sked_fnc_request;
        }, {}, "Packing Talon II into its carry bag...", {
            (_this select 0) params ["_unit", "_target"];
            ["canGround", _unit, _target] call acme_sked_fnc_talonBag
        }] call ace_common_fnc_progressBar;
    };
    default {false};
};
