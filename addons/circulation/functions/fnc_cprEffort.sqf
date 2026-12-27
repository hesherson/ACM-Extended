#include "..\script_component.hpp"
// Called by the provider's existing controller. Only the owner can sample ACE
// fatigue. Keep the work history on the person, independent of the casualty.
params ["_medic", "_lastSample"];
private _now = CBA_missionTime;
private _previous = _medic getVariable [QGVAR(cprCapacity), 1];
if !(missionNamespace getVariable [QGVAR(cprFatigueEnabled), true]) exitWith {
    if (_previous != 1) then {_medic setVariable [QGVAR(cprCapacity), 1, true];};
    _medic setVariable [QGVAR(cprEffortHistory), [], false];
};

// ACE passes its perceived fatigue (the worse of the two reserves) to
// handleEffects, which stores it on this unit. Ignore stale ACE data when off.
private _physical = -1;
if (missionNamespace getVariable [QACEGVAR(advanced_fatigue,enabled), false]) then {
    _physical = _medic getVariable [QACEGVAR(advanced_fatigue,aimFatigue), -1];
};
if (_physical < 0) then {_physical = getFatigue _medic;};

// A new session or a resume settles time off compressions lazily. No idle
// worker or recovery from kneeling while actually compressing.
private _history = _medic getVariable [QGVAR(cprEffortHistory), []];
private _load = _history param [0, 0];
private _elapsed = (_now - (_history param [1, _now])) max 0;
if (_lastSample < 0) then {
    _load = _load - _elapsed / ((missionNamespace getVariable [QGVAR(cprRecoverySeconds), 90]) max 1);
} else {
    _load = _load + _elapsed / ((missionNamespace getVariable [QGVAR(cprEnduranceSeconds), 180]) max 1);
};
_load = ((_load max _physical) max 0) min 1;
private _floor = missionNamespace getVariable [QGVAR(cprFatigueFloor), 0.2];
private _capacity = (round (100 * (1 - (1 - _floor) * _load * _load))) / 100;
private _warned = (_history param [2, false]) && {_capacity < 0.8};
if (!_warned && {_capacity <= 0.65} && {_lastSample >= 0}) then {
    [LLSTRING(CPR_Rotate), 4, _medic] call ACEFUNC(common,displayTextStructured);
    _warned = true;
};
_medic setVariable [QGVAR(cprEffortHistory), [_load, _now, _warned], false];
// One bounded, public value for both the casualty owner and remote monitors.
if (_capacity != _previous) then {_medic setVariable [QGVAR(cprCapacity), _capacity, true];};
