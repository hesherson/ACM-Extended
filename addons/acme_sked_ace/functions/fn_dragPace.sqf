/*
 * Where a rescuer is local, every frame while he drags or carries: may he jog? While he holds the sprint key
 * (or has doubled the forward key) lift this transport's walk restriction. A SKED or Talon can use the engine's
 * sprint at reduced speed. Other targets retain their jog. With ACE's fatigue on, jogging with a load costs several times the effort (the duty
 * factor in XEH_postInit.sqf, setting acme_drag_jogDuty), and ACE's own forced walk of an exhausted man stays in
 * force: only this mod's reason for walking is lifted.
 * Arguments: 0: rescuer, 1: the reason his walk is forced under ("acme_drag", "acme_carry"), 2: he has let go
 * <BOOL> (default: false).
 */
params ["_unit", "_reason", ["_end", false]];
private _jog = !_end && {missionNamespace getVariable ["acme_drag_jog", true]}
    && {
        // (acme_drag_jogTest: for the scripted tests, which have no keys)
        (missionNamespace getVariable ["acme_drag_jogTest", false])
        || {hasInterface && {_unit isEqualTo (call ace_common_fnc_player)} && {(inputAction "turbo") > 0 || {(inputAction "MoveFastForward") > 0}}}
    };
private _owner = _unit getVariable ["acme_pace_reason",""];
if (_end && {_owner != _reason}) exitWith {};
if (_jog isEqualTo (_owner == _reason)) exitWith {};
_unit setVariable ["acme_pace_reason",["",_reason] select _jog];
_unit setVariable ["acme_drag_jogging", [nil, true] select _jog];
if (!_end) then {[_unit, "forceWalk", _reason, !_jog] call ace_common_fnc_statusEffect_set;};
private _pace = missionNamespace getVariable ["acme_drag_jogPace",0.72];
private _slot = switch (_reason) do {
    case "acme_frontCarry": {"acme_frontObject"};
    case "acme_carry": {"acme_carry_litter"};
    case "acme_sked": {"acme_sked_bearing"};
    default {"acme_drag_target"};
};
private _target = _unit getVariable [_slot,objNull];
private _litter = getNumber (configOf _target >> "acmeDragStrap") > 0 || {getNumber (configOf _target >> "acmeDragLift") > 0};
if (_litter && {!_end}) then {
    [_unit,"blockSprint",_reason,!_jog] call ace_common_fnc_statusEffect_set;
    _pace = _pace min .80;
};
// Keep a casualty's collar pull in the existing weapon-ready jog.
if (_reason == "acme_drag" && {_target isKindOf "CAManBase"}) then {
    _pace = _pace / 0.72 * 1.24;
    if (_jog && {hasInterface} && {_unit isEqualTo player} && {(_unit combatPace []) != "Toggle"}) then {
        _unit combatPace [true];
        _unit setVariable ["acme_drag_forcedCombatPace", true];
    };
};
if (!_jog && {_unit getVariable ["acme_drag_forcedCombatPace",false]}) then {
    if ((_unit combatPace []) == "Toggle") then {_unit combatPace [false];};
    _unit setVariable ["acme_drag_forcedCombatPace", nil];
};
_unit setVariable ["acme_pace_jog", [nil,_pace] select _jog];
[_unit] call acme_sked_fnc_paceApply;
