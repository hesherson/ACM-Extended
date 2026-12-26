#include "..\script_component.hpp"
/*
 * Author: Inferno, mavis
 * How well a unit's eyes are protected from grit, debris and blast fragments.
 *
 * One rule for every eye hazard:
 * - 1.0: ballistic eyewear (ACE_Protection), goggles, visors, respirators and gas masks, a helmet with
 *        an ACE-protected visor, or sitting inside a closed vehicle.
 * - 0.7: ordinary glasses and shades.
 * - 0.3: any other facewear (bandana, balaclava, scarf). It keeps grit out but does not stop fragments.
 * - 0.0: nothing on the face.
 * Any value above 0 blocks irritation from dust, rotor wash and blast debris. Structural blast injury
 * is scaled by (1 - protection), so only full protection stops it outright.
 *
 * Arguments:
 * 0: Unit <OBJECT>
 *
 * Return Value:
 * Protection coefficient, 0-1 <NUMBER>
 *
 * Example:
 * [player] call ACM_ophthalmology_fnc_getEyeProtection
 *
 * Public: No
 */

params ["_unit"];

// Inside a closed vehicle (not turned out) the cabin protects the eyes.
private _veh = [_unit] call ACME_fnc_patientVehicle;
private _inCabin = false;
if (!isNull _veh && {!isTurnedOut _unit}) then {
    private _attenuation = toLowerANSI getText (configOf _veh >> "attenuationEffectType");
    _inCabin = _attenuation != "" && {(_attenuation find "open") == -1};
};
if (_inCabin) exitWith {1};

// A helmet with a protective visor (pilot and vehicle crew helmets).
if (getNumber (configFile >> "CfgWeapons" >> headgear _unit >> "ACE_Protection") >= 1) exitWith {1};

// While ACME's exam gloves are on (they are worn in the facewear slot), the medic's own facewear is what protects.
private _goggles = _unit getVariable ["ACME_examGloves_facewear", goggles _unit];
if (_goggles == "") exitWith {0};

private _config = configFile >> "CfgGlasses" >> _goggles;
if (!isClass _config) exitWith {0.3};

// ACE_Protection (0-1) is ACE's eye protection flag; ACE_Resistance is lens breakage resistance
// only, and ACE uses it internally to decide whether eyewear renders a lens - so it is not used
// here. ace_goggles defines both on CfgGlasses >> None and config lookups resolve through
// inheritance, so the entry is present on nearly every item - test the value, never isNumber,
// or the fallback below is unreachable.
if (getNumber (_config >> "ACE_Protection") > 0) exitWith {1};

// Fallback for facewear that was never set up for ACE: read the classname and display name.
if (!GVAR(goggles_name_fallback)) exitWith {0.3};

private _name = toLowerANSI format ["%1 %2", _goggles, getText (_config >> "displayName")];

if ((EYE_PROTECTION_KEYWORDS findIf {_name find _x > -1}) > -1) exitWith {1};
if ((EYE_GLASSES_KEYWORDS findIf {_name find _x > -1}) > -1) exitWith {0.7};
0.3
