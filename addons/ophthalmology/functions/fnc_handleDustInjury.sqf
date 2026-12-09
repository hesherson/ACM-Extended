#include "..\script_component.hpp"
/*
 * Author: MiszczuZPolski, Inferno
 * Handles the possibility to have dust in the eye.
 *
 * Arguments:
 * 0: Player <OBJECT>
 * 1: Cause <STRING>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, "dust"] call ACM_ophthalmology_fnc_handleDustInjury;
 *
 * Public: No
 */

params ["_unit", "_cause"];
if (!GVAR(enable) || {isNull _unit} || {!local _unit} || {!alive _unit}) exitWith {};
if (!(isDamageAllowed _unit) || {!(_unit getVariable [QACEGVAR(medical,allowDamage),true])}) exitWith {};

if (_cause in ["dust", "rotorWash"]) then {
    if (_cause == "rotorWash" && {!(([_unit] call FUNC(eyeRotorWash)) select 0)}) exitWith {
        // ACE emits this event immediately after enabling its eye effect. Cancel this
        // wash in the same frame, leaving its physical rotor query available to other mods.
        if (_unit == ACE_player && {missionNamespace getVariable ["ace_goggles_PostProcessEyes_Enabled",false]}
            && {!(_unit getVariable ["ACE_EyesDamaged",false])}) then {
            ace_goggles_PostProcessEyes ppEffectEnable false;
            ace_goggles_PostProcessEyes_Enabled = false;
        };
    };
    // Any eyewear, facewear, protective visor or a closed vehicle keeps grit out (see getEyeProtection).
    if (([_unit] call FUNC(getEyeProtection)) > 0) exitWith {
        _unit setVariable [QGVAR(rotorExposure), nil];
        _unit setVariable [QGVAR(dustExposure), nil];
    };
    private _now = CBA_missionTime;
    if (_cause == "dust") then {
        // ACE emits dust on completion of a dust episode. Require repeated episodes over 10 s,
        // so one puff of dust never does anything.
        (_unit getVariable [QGVAR(dustExposure), [_now, _now]]) params ["_start", "_last"];
        if (_now - _last > 12 || {_now < _last}) then {_start = _now;};
        _unit setVariable [QGVAR(dustExposure), [_start, _now]];
    };
    if (_cause == "dust" && {_now - ((_unit getVariable QGVAR(dustExposure)) select 0) < 10}) exitWith {};
    if (_now < (_unit getVariable [QGVAR(nextDustRoll), -1])) exitWith {};
    _unit setVariable [QGVAR(nextDustRoll), _now + 10];
    private _random = floor (random 100);
    if (_random < GVAR(probability_dust)) exitWith {
        [0.1, false] call FUNC(effectEyeBlink);

        if (_random < GVAR(probability_dust_heavy)) then {
            private _dustInjuryHeavy = _unit getVariable [QGVAR(dustInjuryHeavy), 0];
            _unit setVariable [QGVAR(dustInjuryHeavy), ((_dustInjuryHeavy + (0.5 + random 0.5)) min 5), true];
        } else {
            private _dustInjuryLight = _unit getVariable [QGVAR(dustInjuryLight), 0];
            _unit setVariable [QGVAR(dustInjuryLight), ((_dustInjuryLight + (0.5 + random 0.5)) min 5), true];
        };
        if (!isNil QGVAR(activePatients)) then {GVAR(activePatients) pushBackUnique _unit;};

        // Dust is irritation only. It clears on its own or with eyewash and never becomes a
        // structural eye injury; only a close blast can do that (handleExplosion).
        if (_unit == ACE_player) then {
            [true, GET_DUST_INJURY(_unit)] call FUNC(effectEyeInjury);
            [] call FUNC(irritationHint);
        };
    };
};
