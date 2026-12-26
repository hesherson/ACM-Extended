/*
 * Sends a ventilator setting once more when nobody has turned it for a second and a half.
 * Any medic at the panel writes a setting himself, for everybody. Two who turn the same dial at the same moment write past
 * each other, and one of them can be left with another number than the ventilator works with (dedicated server, 25 December
 * 2026: 13 on one screen, 11 everywhere else, for good). What the casualty's own machine has is what the ventilator does.
 *
 * Arguments: 0: patient, local <OBJECT>
 * Returns: nothing
 * Example: [_patient] call ACME_fnc_ventDialsSettle
 */
params ["_patient"];
private _names = (call ACME_fnc_ventDeviceFields) - ["ACME_vent_battery"];
private _now = _names apply {_patient getVariable [_x, "unset"]};
(_patient getVariable ["ACME_vent_dialsSeen", [_now, [], -1]]) params ["_seen", "_turned", "_until"];
if (_now isNotEqualTo _seen) exitWith {
    {if (_x isNotEqualTo (_seen select _forEachIndex)) then {_turned pushBackUnique (_names select _forEachIndex);};} forEach _now;
    _patient setVariable ["ACME_vent_dialsSeen", [_now, _turned, CBA_missionTime + 1.5], false];
};
if (_turned isEqualTo []) exitWith {
    if (_until < 0) then {_patient setVariable ["ACME_vent_dialsSeen", [_now, [], 0], false];};
};
if (CBA_missionTime < _until) exitWith {};
{
    private _value = _patient getVariable _x;
    if (!isNil "_value") then {_patient setVariable [_x, _value, true];};
} forEach _turned;
_patient setVariable ["ACME_vent_dialsSeen", [_now, [], 0], false];
