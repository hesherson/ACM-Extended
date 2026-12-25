/*
 * On his own machine, as he takes something up (a tow, a handle, a lift in front, ACE's Carry or Drag): the care that
 * needed his hands ends, Direct Pressure and a held treatment (a head tilt-chin lift). Until 2026-12-24 only ACE's Carry and
 * Drag ended the pressure: with a chest lifted in front or a tow in his hand it went on, and two seconds later he knelt
 * down in the pressure pose with the load still hanging on him; a head tilt went on with nobody's hands on the jaw.
 * (CPR, bagging and a raised IV bag are not ended: nothing can be taken up during those, fn_holding.sqf.)
 * Argument: 0: rescuer.
 */
params [["_unit", objNull]];
if (!hasInterface || {isNull _unit} || {!local _unit}) exitWith {};
if (!isNil "ACME_DP_transportStop") then {[_unit, "Direct pressure released."] call ACME_DP_transportStop;};
private _held = missionNamespace getVariable ["ACM_core_ContinuousAction_Controller", []];
if (missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false] && {(_held param [0, objNull]) isEqualTo _unit}) then {
    // (the treatment it ends reopens no medical menu: ACM core's openMedicalMenu)
    private _patient = _held param [1, objNull];
    if (!isNull _patient) then {_patient setVariable ["ACME_movedAt", CBA_missionTime];};
    [false] call ACM_core_fnc_setContinuousActionActive;
    ["Stopped: your hands are full.", 2, _unit] call ace_common_fnc_displayTextStructured;
};
// ACE's Carry and Drag play their own moves: the pressure leaves his pose to them (fn_directPressurePoseExit.sqf), and with it
// it left him tied to a kneel. ACE waits 5 s for him to stand before a litter or a crate comes into his arms, and its own
// request only waits in line behind a held pose, which never ends by itself: he goes straight up from there.
if (_unit getVariable ["ace_dragging_isCarrying", false] || {_unit getVariable ["ace_dragging_isDragging", false]}) then {
    _unit setUnitPos "AUTO";
    private _load = _unit getVariable ["ace_dragging_carriedObject", objNull];
    if (!isNull _load && {!(_load isKindOf "CAManBase")} && {((toLowerANSI animationState _unit) find "acm") == 0}) then {
        [_unit, "AmovPercMstpSnonWnonDnon", 1] call ACME_fnc_doAnim;
    };
};
