#include "..\script_component.hpp"
/*
 * ACME 1.3.0 blast ocular injury.
 *
 * CBA's per-unit "explosion" class event supplies [unit, damage]. The imported implementation
 * expected a source object that this event does not guarantee and therefore could not be made
 * owner-authoritative for remote casualties. Use the engine's already proximity-scaled damage as
 * the blast-strength input instead.
 */
params ["_unit", ["_damage",0,[0]]];

if (!GVAR(enable) || {isNull _unit} || {!local _unit} || {!alive _unit} || {_damage <= 0}) exitWith {};
if (!(isDamageAllowed _unit) || {!(_unit getVariable [QACEGVAR(medical,allowDamage),true])}) exitWith {};

private _strength = linearConversion [0.05,0.80,_damage,0,1,true];
// A distant or minor blast does nothing to the eyes. Only a blast close enough to hurt can.
if (_strength < EYE_BLAST_IRRITATION_MIN) exitWith {};

// One protection rule for every eye hazard (see getEyeProtection).
private _eyeProtection = ([_unit] call FUNC(getEyeProtection)) max 0 min 1;
private _unprotected = 1 - _eyeProtection;
if (_unprotected <= 0) exitWith {};

// Blink is presentation only. Durable injury state is still created for AI and other players.
if (hasInterface && {_unit isEqualTo ACE_player}) then {
    [0.15 + (0.40 * _strength),true] call FUNC(effectEyeBlink);
};

// Structural trauma needs a close, strong blast. Glasses cut the chance a lot and other facewear a
// little; full eye protection already exited above.
private _heavyPercent = 0;
if (_strength >= EYE_BLAST_TRAUMA_MIN) then {
    _heavyPercent = GVAR(probability_dust_heavy)
        * linearConversion [EYE_BLAST_TRAUMA_MIN,1,_strength,0.5,2.5,true]
        * _unprotected;
};

if ((random 100) < _heavyPercent) then {
    private _eyes = _unit getVariable [QGVAR(eyeInjuries),[1,1]];
    if !(_eyes isEqualType [] && {count _eyes == 2}
        && {(_eyes findIf {!(_x isEqualType 0) || {!finite _x}}) == -1}) then {_eyes = [1,1];};

    // A blast can injure one or both eyes. An actively worn rigid shield strongly protects only
    // the covered eye; it does not grant whole-face protection or alter the uncovered eye.
    private _shieldItem = _unit getVariable [QGVAR(eyeShieldItem),""];
    private _shieldIndex = _unit getVariable [QGVAR(eyeShieldIndex),-1];
    private _shieldActive = _shieldIndex in [0,1]
        && {_shieldItem == (["ACME_EyeCover_Right","ACME_EyeCover_Left"] select _shieldIndex)}
        && {(hmd _unit) == _shieldItem};
    private _shieldProtection = 0.90;

    private _first = floor random 2;
    if (_shieldActive && {_first == _shieldIndex} && {random 1 < _shieldProtection}) then {
        _first = 1 - _shieldIndex;
    };
    _eyes set [_first,0];

    // Both eyes only for a very strong blast with nothing at all on the face.
    if (_strength > 0.85 && {_unprotected >= 1} && {random 1 < 0.25}) then {
        private _second = 1 - _first;
        if !(_shieldActive && {_second == _shieldIndex} && {random 1 < _shieldProtection}) then {
            _eyes set [_second,0];
        };
    };

    _unit setVariable [QGVAR(eyeInjuries),_eyes,true];
    _unit setVariable [QGVAR(eyeInjurySevere),({ _x < 0.25 } count _eyes) >= 2,true];
    if (!isNil QGVAR(activePatients)) then {GVAR(activePatients) pushBackUnique _unit;};
    _unit setVariable [QGVAR(structuralLastTick),CBA_missionTime,false];

    if (hasInterface && {_unit isEqualTo ACE_player}) then {
        [true,_eyes] call FUNC(effectHurtEye);
    };
} else {
    // Non-structural blast debris is eyewash-reversible and clears on its own. Any facewear blocks it.
    if (_eyeProtection > 0) exitWith {};
    private _dust = _unit getVariable [QGVAR(dustInjuryLight),0];
    private _increase = linearConversion [EYE_BLAST_IRRITATION_MIN,1,_strength,0.3,1.2,true];
    _unit setVariable [QGVAR(dustInjuryLight),(_dust + _increase) min 5,true];
    if (!isNil QGVAR(activePatients)) then {GVAR(activePatients) pushBackUnique _unit;};
    if (hasInterface && {_unit isEqualTo ACE_player}) then {
        [true,GET_DUST_INJURY(_unit)] call FUNC(effectEyeInjury);
        [] call FUNC(irritationHint);
    };
};
