/* B430: with two bags up (fn_hangBagSecond.sqf), take one down and keep the other up.
 * _which: 0 = the first bag (ACME_hang_*): its arm lowers, and the bag in the other hand becomes the first, so the
 *             rest of the hold (tick, stop, IV stand hand-over) goes on with the one that is left
 *         1 = the second bag (ACME_hang2_*): its arm lowers
 *         2 = the whole hold is ending (fn_hangBagStop.sqf lowers the arms): only take the second bag's pieces away,
 *             after _delay seconds
 * Returns true when there was a second bag and this dealt with it; false when only one bag is up (the caller then
 * ends the hold as before). */
params [["_medic", objNull, [objNull]], ["_which", 1, [0]], ["_why", "", [""]], ["_delay", 0, [0]]];
if (isNull _medic || {!(_medic getVariable ["ACME_hang2_Active", false])}) exitWith {false};
private _firstHand = _medic getVariable ["ACME_hang_Hand", 0];
private _from = ["ACME_hang_", "ACME_hang2_", "ACME_hang2_"] select _which;
private _props = ["Rope", "LineAnchor", "BagHelper", "Bag"] apply {_medic getVariable [_from + _x, objNull]};
private _epoch2 = _medic getVariable ["ACME_hang2_VisualEpoch", -1];
private _jip2 = _medic getVariable ["ACME_hang2_VisualJip", ""];

if (_which < 2) then {
    // the arm of the bag that comes down lowers, the other keeps its hold (the tick then asserts the one-arm hold)
    private _hand = [_firstHand, 1 - _firstHand] select _which;
    private _ours = ((toLowerANSI gestureState _medic) find "acme_hangbag") == 0;
    if (local _medic && {_ours} && {missionNamespace getVariable ["ACME_interventionAnimations", true]}
        && {alive _medic} && {!(_medic getVariable ["ACE_isUnconscious", false])} && {isNull objectParent _medic}) then {
        _delay = missionNamespace getVariable ["ACME_hang_gestureOutTime", 0.45];
        [_medic, [_medic, "drop", _hand] call ACME_fnc_hangBagArms] call ACME_fnc_hangBagGesture;
        _medic setVariable ["ACME_hang_GestureAssertAt", CBA_missionTime + _delay + 0.05];
        _medic setVariable ["ACME_hang_GestureShareAt", CBA_missionTime + _delay + 0.3];
    };
    if (_why != "") then {[_why, 2, _medic] call ace_common_fnc_displayTextStructured;};
};

if (_which == 0) then {
    // the bag that stays up becomes the first bag
    {_medic setVariable ["ACME_hang_" + _x, _medic getVariable ["ACME_hang2_" + _x, objNull]];} forEach ["Rope", "LineAnchor", "BagHelper", "Bag"];
    _medic setVariable ["ACME_hang_Part", _medic getVariable ["ACME_hang2_Part", ""]];
    _medic setVariable ["ACME_hang_Line", _medic getVariable ["ACME_hang2_Line", []]];
    _medic setVariable ["ACME_hang_FluidType", _medic getVariable ["ACME_hang2_FluidType", ""], true];
    _medic setVariable ["ACME_hang_sawFlow", true];
    _medic setVariable ["ACME_hang_TuneContext", nil];
    _medic setVariable ["ACME_hang_Hand", 1 - _firstHand];
    private _rope = _medic getVariable ["ACME_hang_Rope", objNull];
    if (!isNull _rope) then {_rope setVariable ["ACME_ivLineBinding", [_medic, "ACME_hang_Rope"]];};
    _medic setVariable ["ACME_hang_RopeShown", !isNull _rope, true];
    // the other machines: the first slot now shows the bag that stayed (a newer episode replaces the lowered one)
    private _oldJip = _medic getVariable ["ACME_hang_VisualJip", ""];
    if (_oldJip != "") then {[_oldJip] call CBA_fnc_removeGlobalEventJIP;};
    private _visualEpoch = (_medic getVariable ["ACME_hang_VisualEpoch", 0]) + 1;
    _medic setVariable ["ACME_hang_VisualEpoch", _visualEpoch, true];
    _medic setVariable ["ACME_hang_VisualEpisode", [_visualEpoch, true], true];
    private _visualJip = format ["ACME_hangVisual_%1_%2", netId _medic, _visualEpoch];
    _medic setVariable ["ACME_hang_VisualJip", _visualJip];
    ["ACME_hangBagVisualSync", [_medic, _visualEpoch, "show", _medic getVariable ["ACME_hang2_VisualData", []], clientOwner], _visualJip] call CBA_fnc_globalEventJIP;
    [_visualJip, _medic] call CBA_fnc_removeGlobalEventJIP;
};

// the second slot is free again
_medic setVariable ["ACME_hang2_Active", false];
{_medic setVariable ["ACME_hang2_" + _x, nil];} forEach ["Rope", "LineAnchor", "BagHelper", "Bag", "Part", "Line", "FluidType", "VisualData", "VisualJip"];

private _retire = {
    params ["_medic", "_props", "_epoch2", "_jip2", "_hideNow"];
    _props params ["_rope", "_anchor", "_bagHelper", "_bag"];
    if (!isNull _rope) then {[_rope] call ACME_fnc_ivLineDestroy;};
    {if (!isNull _x) then {detach _x; deleteVehicle _x;};} forEach [_bagHelper, _anchor, _bag];
    if (_hideNow || {isNull _medic}) exitWith {};
    if ((_medic getVariable ["ACME_hang2_VisualEpisode", []]) isEqualTo [_epoch2, true]) then {
        _medic setVariable ["ACME_hang2_VisualEpisode", [_epoch2, false], true];
    };
    if (_jip2 != "") then {[_jip2] call CBA_fnc_removeGlobalEventJIP;};
    ["ACME_hangBagVisualSync", [_medic, _epoch2, "hide", [], -1, 1]] call CBA_fnc_globalEvent;
};
// (first bag down: the other machines' second-slot copy goes at once, their first slot has just taken that bag over)
if (_which == 0) then {
    if ((_medic getVariable ["ACME_hang2_VisualEpisode", []]) isEqualTo [_epoch2, true]) then {
        _medic setVariable ["ACME_hang2_VisualEpisode", [_epoch2, false], true];
    };
    if (_jip2 != "") then {[_jip2] call CBA_fnc_removeGlobalEventJIP;};
    ["ACME_hangBagVisualSync", [_medic, _epoch2, "hide", [], -1, 1]] call CBA_fnc_globalEvent;
};
private _args = [_medic, _props, _epoch2, _jip2, _which == 0];
if (_delay > 0) then {
    // the bag stays in the hand until the arm is down
    [{(_this select 0) call (_this select 1)}, [_args, _retire], _delay] call CBA_fnc_waitAndExecute;
} else {
    _args call _retire;
};
true
