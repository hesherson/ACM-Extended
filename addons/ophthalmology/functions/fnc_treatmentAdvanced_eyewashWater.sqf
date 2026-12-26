#include "..\script_component.hpp"
/*
 * Author: mavis
 * Wash the eyes with drinking water. Uses part of a canteen or water bottle instead of the whole
 * container: a full one becomes half full, a half full one becomes empty. Half full containers are
 * used first, the medic's own before the patient's.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Public: No
 */
params ["_medic", "_patient"];

private _next = createHashMapFromArray [
    ["ACE_Canteen_Half", "ACE_Canteen_Empty"],
    ["ACE_WaterBottle_Half", "ACE_WaterBottle_Empty"],
    ["ACE_Canteen", "ACE_Canteen_Half"],
    ["ACE_WaterBottle", "ACE_WaterBottle_Half"]
];

private _used = false;
{
    private _holder = _x;
    if (!isNull _holder && {!_used}) then {
        {
            // Loose first, else straight out of an EFAK kit; what is left in the bottle comes back loose.
            if (!_used && {([_holder, _x, false] call ACME_fnc_itemCount) > 0}) then {
                [_holder, _x] call ACME_fnc_itemTake;
                private _after = _next get _x;
                if (isClass (configFile >> "CfgWeapons" >> _after)) then {
                    [_holder, _after] call ACEFUNC(common,addToInventory);
                };
                _used = true;
            };
        } forEach ["ACE_Canteen_Half", "ACE_WaterBottle_Half", "ACE_Canteen", "ACE_WaterBottle"];
    };
} forEach [_medic, _patient];

[_patient] call FUNC(clearEyeInjury);

[_patient, LLSTRING(eyewash_item_water)] call ACEFUNC(medical_treatment,addToTriageCard);
[_patient, "activity", ACELSTRING(medical_treatment,Activity_usedItem), [[_medic] call ACEFUNC(common,getName), LLSTRING(eyewash_item_water)]] call ACEFUNC(medical_treatment,addToLog);
