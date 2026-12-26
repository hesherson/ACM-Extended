#include "..\script_component.hpp"
/*
 * Author: Blue
 * Modify oxygen tank contents: spend one unit from the tank the unit's next breath is drawn from.
 * Either portable tank (M9 or D, ACME_fnc_oxygenTankTypes) is accepted. Which one is chosen by
 * ACME_fnc_oxygenTankCarried, so every consumer and every machine agrees: the charged tank with the
 * least charge left first, M9 before D on a tie. A used-up tank becomes its own empty class.
 *
 * Arguments:
 * 0: Unit <OBJECT>
 *
 * Return Value:
 * Success? <BOOL>
 *
 * Example:
 * [player] call ACM_breathing_fnc_useOxygenTankReserve;
 *
 * Public: No
 */

params ["_unit"];

private _return = false;

// A zero-charge loose cylinder never shadows a usable cylinder or the EFAK kit fallback: the choice
// only considers charged tanks.
private _tank = [_unit, true] call ACME_fnc_oxygenTankCarried;
if (count _tank == 0) exitWith {false};
_tank params ["", "_fullClass", "_emptyClass", "_containerIndex", "_charge"];
// In the kit that is put away while he lies on a litter or in the HPMK-I: written down, and taken off the tank later.
if (_containerIndex == 4) exitWith {[_unit, "draw", _fullClass, _charge] call ACME_fnc_oxygenStored};

if (_containerIndex >= 0) then {
    private _container = [uniformContainer _unit, vestContainer _unit, backpackContainer _unit, _unit getVariable ["ACME_nrb_handBottle",objNull]] select _containerIndex;

    _container addMagazineAmmoCargo [_fullClass, -1, _charge];

    private _newCount = _charge - 1;

    if (_newCount < 1) then {
        if (_containerIndex == 3) then {_container addItemCargoGlobal [_emptyClass,1];} else {
            [_unit, _emptyClass, ["uniform", "vest", "backpack"] select _containerIndex] call ACEFUNC(common,addToInventory);
        };
    } else {
        _container addMagazineAmmoCargo [_fullClass, 1, _newCount];
    };
    _return = true;
} else {
    // No loose tank: one packed in an Enhanced First Aid Kits kit is drawn from right inside the kit, where it
    // stays opened. drawCharge answers the units left in it, -1 when no kit holds that tank, so the next type
    // is tried when the chosen one turns out not to be packed after all.
    if (!isNil "efak_medical_fnc_drawCharge") then {
        {
            _x params ["_packedClass", "_packedEmpty"];
            private _left = [_unit, _packedClass] call efak_medical_fnc_drawCharge;
            if (_left >= 0) exitWith {
                if (_left == 0) then {
                    [_unit, _packedEmpty] call ACEFUNC(common,addToInventory);
                };
                _return = true;
            };
        } forEach (call ACME_fnc_oxygenTankTypes);
    };
};

_return;
