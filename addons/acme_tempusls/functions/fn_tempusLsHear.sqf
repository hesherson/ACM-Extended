/* The sounds of one device for this player, taken from its public state. A late joiner hears nothing old. */
params ["_o"];
private _play = {
    params ["_sound", ["_volume", 3]];
    ([_o] call ACME_fnc_tempusLsLoud) params ["_factor", "_range"];
    playSound3D ["\x\ACM\addons\circulation\sound\" + _sound + ".wav", objNull, false, getPosASL _o, _volume * _factor, 1, _range, 0, true];
};
private _said = _o getVariable ["acme_tempusls_said", []];
if (_said isNotEqualTo []) then {
    private _heard = _o getVariable ["acme_tempusls_heard", 0];
    {
        _x params ["_number", "_sound", "_at"];
        if (_number > _heard && {serverTime - _at < 3}) then {[_sound] call _play;};
    } forEach _said;
    _o setVariable ["acme_tempusls_heard", (_said select (count _said - 1)) select 0];
};
if !((_o getVariable ["acme_tempusls_pw", [false]]) select 0) exitWith {};
// The first tone comes half a second after the charge is there. It ends with the medic who left the game, as it always did.
private _operator = _o getVariable ["acme_tempusls_operator", objNull];
if (isNull _operator || {!([_o] call ACME_fnc_tempusLsArmed)}) exitWith {
    _o setVariable ["acme_tempusls_alarmAt", diag_tickTime + 0.53];
};
// One tone lasts 0.53 s and the next follows without a gap. This looks only ten times a second, so it books the next one.
private _next = (_o getVariable ["acme_tempusls_alarmAt", 0]) max diag_tickTime;
if (_next > diag_tickTime + 0.2) exitWith {};
_o setVariable ["acme_tempusls_alarmAt", _next + 0.53];
[{
    params ["_o", "_play"];
    if (!isNull _o && {[_o] call ACME_fnc_tempusLsArmed}) then {["aed_alarm", 2] call _play;};
}, [_o, _play], _next - diag_tickTime] call CBA_fnc_waitAndExecute;
