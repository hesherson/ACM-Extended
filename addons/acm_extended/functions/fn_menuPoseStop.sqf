/* Release only this display's continuous crouch. Silent calls hand ownership to another procedure. */
params [["_medic", objNull, [objNull]], ["_silent", false, [false]], ["_epoch", -1, [0]]];
if (isNull _medic) exitWith {};
private _state = _medic getVariable ["ACME_menuPose", []];
// A silent handoff can be rejected after removing the state. Its original display
// still owns the right to release that orphan, but never a later menu generation.
private _currentEpoch = _state param [0, _medic getVariable ["ACME_menuPoseEpoch", -1]];
if (_state isEqualTo [] && {_epoch < 0}) exitWith {};
if ((_medic getVariable ["ACME_menuPoseReleasedEpoch", -2]) == _currentEpoch) exitWith {};
if (_epoch >= 0 && {_currentEpoch != _epoch}) exitWith {};
private _rate = if (missionNamespace getVariable ["ACME_interventionAnimations", true]) then {
    [] call ACME_fnc_choreographyRate
} else {1};
// The faster animation speed this menu's crouch was entered with ends once the way out has been played. A stance
// handed to DP or a held bag is not ownership of animation SPEED: those never touch it, so it ends here for them too.
private _speedOver = {
    params ["_medic", "_epoch", "_rate"];
    // (only a later menu with its own crouch has taken the speed over, and ends it itself. A first look at a casualty,
    // opened within this half second, did neither: everybody else saw him 1.5 times too fast until his next treatment)
    if (isNull _medic || {(_medic getVariable ["ACME_menuPoseGenericEpoch", -1]) > _epoch}) exitWith {};
    [_medic, _rate] call ACME_fnc_animSpeedRelease;
};
private _handedOver = _state isNotEqualTo [] && {local _medic}
    && {(_medic getVariable ["ACME_menuPoseGenericEpoch", -1]) == _currentEpoch};
_medic setVariable ["ACME_menuPose", []];
if (_silent) exitWith {
    if (_handedOver) then {[_speedOver, [_medic, _currentEpoch, _rate], 0.85 / _rate] call CBA_fnc_waitAndExecute;};
};
if (!local _medic) exitWith {_medic setVariable ["ACME_menuPoseReleasedEpoch", _currentEpoch];};
if ([_medic, true] call ACME_fnc_providerStanceOwned) exitWith {
    if (_handedOver) then {[_speedOver, [_medic, _currentEpoch, _rate], 0.85 / _rate] call CBA_fnc_waitAndExecute;};
};
_medic setVariable ["ACME_menuPoseReleasedEpoch", _currentEpoch];
_medic setVariable ["ACME_menuPoseAfterTreatment", objNull];
_medic setUnitPos "AUTO";
if (!alive _medic || {_medic getVariable ["ACE_isUnconscious", false]} || {[_medic] call ACME_fnc_animBlocked}) exitWith {
    _medic setAnimSpeedCoef 1;
    ["ace_common_setAnimSpeedCoef", [_medic, 1]] call CBA_fnc_globalEvent;
};
// First-contact menus never acquired empty hands or an animation-speed override.
// Releasing that menu must leave its current weapon stance alone.
if ((_medic getVariable ["ACME_menuPoseGenericEpoch", -1]) != _currentEpoch) exitWith {};
_medic setAnimSpeedCoef _rate;
["ace_common_setAnimSpeedCoef", [_medic, _rate]] call CBA_fnc_globalEvent;
[_medic, [_medic, "AmovPknlMstpSnonWnonDnon"] call ACME_fnc_providerAnimation, 1] call ACME_fnc_doAnim;
[_speedOver, [_medic, _currentEpoch, _rate], 0.85 / _rate] call CBA_fnc_waitAndExecute;
