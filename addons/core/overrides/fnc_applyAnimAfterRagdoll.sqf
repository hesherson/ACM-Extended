#include "..\script_component.hpp"
/*
 * Author: diwako
 * Apply a fitting unconscious animation to a knocked out unit
 *
 * Arguments:
 * 0: Unit <OBJECT>
 * 1: Animation <STRING>
 * 2: The pose he was seen in on this machine while he fell, for a player who joined later (acme_sked_fnc_joinCasualties; default: "") <STRING>
 *
 * Return Value:
 * None
 *
 * Example:
 * [_unit, _anim] call ace_medical_engine_fnc_applyAnimAfterRagdoll;
 *
 * Public: No
 */

params ["_unit", "_anim", ["_synced", ""]];
TRACE_2("applyAnimAfterRagdoll",_unit,_anim);

if !(IS_UNCONSCIOUS(_unit) &&                   // do not run if unit is conscious
    {alive _unit &&                             // do not run if unit is dead
    {isNull objectParent _unit}}) exitWith {};  // do not run if unit in any vehicle

private _animsArray = ACEGVAR(medical_engine,animations) getOrDefault [toLowerANSI _anim, [""]];
private _random = (toArray (hashValue _unit)) param [0, 0];
private _index = _random % (count _animsArray);
private _unconsciousAnimation = _animsArray select _index;

// B393: this runs on each machine by itself when its own ragdoll of the unit ends, which can be well after a provider
// put the casualty into another pose. Never put a raised, wrapped, litter or provider-held casualty back into a
// lying sprawl on one machine only: show the pose he is in everywhere else.
private _secured = if (isNil "acme_sked_fnc_securedPose") then {""} else {[_unit] call acme_sked_fnc_securedPose};
if (_secured != "") exitWith {_unit switchMove _secured;};
// (B443c: not while he hangs on anything or is being laid on a litter: that pose is the litter's)
if ((_unit getVariable ["ACME_headElevated", false]) && {!(_unit getVariable ["ACME_headElev_Suspended", false])}
    && {!(_unit getVariable ["ACME_headElev_noAnimation", false])}
    && {isNull attachedTo _unit} && {isNull (_unit getVariable ["acme_sked_placing", objNull])}) exitWith {
    _unit switchMove "ACME_HeadElevPatientHold";
};
if ((_unit getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]) exitWith {_unit switchMove "ACME_Litter_Side";};
if (!isNull attachedTo _unit || {!isNull (_unit getVariable ["acme_sked_litter", objNull])}) exitWith {};
if (_synced != "") exitWith {_unit switchMove _synced;};
if (!isNil "ACME_fnc_patientAnimHeld" && {[_unit] call ACME_fnc_patientAnimHeld}) exitWith {};

// (or his raised head was laid flat for a treatment: the others see him in this pose too)
if (_unit getVariable [QGVAR(Lying_State), false]
    || {(_unit getVariable ["ACME_headElevated", false]) && {_unit getVariable ["ACME_headElev_Suspended", false]}
        && {!(_unit getVariable ["ACME_headElev_noAnimation", false])}}) exitWith {
    _unit switchMove "ACM_LyingState";
};

if (_unconsciousAnimation isEqualTo "") exitWith {
    // not a valid animation found
    ERROR_1("No valid animation found! [from anim: %1]",_anim);
};

// Apply the animation only locally on the machine and do not broadcast it to others
// Reason is the nature of setUnconscious' end of ragdoll animation is not synced on all machines either
// Not synced animations are preferred over units snapping from one to another animation
TRACE_2("switchMove",_unit,_unconsciousAnimation);
_unit switchMove _unconsciousAnimation;
