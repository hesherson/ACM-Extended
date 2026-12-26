// Tempus LS: every key on its screen, a shock without a charge, one with it, and what is left after it was switched off.
private _o = createVehicle ["ACME_TempusLS", _pos vectorAdd [-0.8, 1, 0], [], 0, "CAN_COLLIDE"];
_o setDir 180;
[_o, _pat] call ACME_fnc_tempusLsConnect;
[_o, true] call ACME_fnc_tempusLsPower;
sleep 12;
[_o] call ACME_fnc_tempusLsUse;
private _ready = [{(((uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull]) displayCtrl 100) getVariable ["acme_tempusls_ready", false])}, 20] call MON_wait;
["LS screen opens", _ready, ""] call MON_case;
if (!_ready) exitWith {};
private _d = uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull];
private _b = _d displayCtrl 100;
[_b, "ls"] call MON_hook;
sleep 6;
private _home = [_b] call MON_read;
("LS start: " + _home) call MON_log;
{
    private _was = [_b] call MON_read;
    private _found = [_d, "ls", _x] call MON_key;
    sleep 0.9;
    private _now = [_b] call MON_read;
    (format ["LS %1: %2", _x, _now]) call MON_log;
    // (the energy itself: the clocks on the screen run on their own)
    private _joules = {params ["_t"]; private _i = _t find " Energy J"; if (_i < 0) then {_t} else {_t select [(_i - 4) max 0, 4]}};
    private _changed = if (_x in ["up", "down"]) then {([_now] call _joules) != ([_was] call _joules)} else {(_now call MON_words) != (_was call MON_words)};
    [format ["LS key %1 does something", _x], _found && _changed, format ["key found %1, screen changed %2", _found, _changed]] call MON_case;
// (Sync and Tactical first: the pacer's page has no fourth key)
} forEach ["up", "down", "soft3", "soft4", "soft1", "soft2", "soft5"];
// The energy keys once more and SHOCK without a charge: no shock, and the reason is said.
private _shocks = count (_o getVariable ["acme_tempusls_shocks", []]);
[_d, "ls", "shock"] call MON_key; sleep 1.5;
["LS shock without a charge gives none", count (_o getVariable ["acme_tempusls_shocks", []]) == _shocks, ""] call MON_case;
closeDialog 2; sleep 1;
[_o, false] call ACME_fnc_tempusLsPower; sleep 2;
[_o, true] call ACME_fnc_tempusLsPower; sleep 12;
[_o] call ACME_fnc_tempusLsUse;
[{(((uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull]) displayCtrl 100) getVariable ["acme_tempusls_ready", false])}, 20] call MON_wait;
_d = uiNamespace getVariable ["ACME_TempusLS_dlg", displayNull]; _b = _d displayCtrl 100;
[_b, "ls"] call MON_hook;
sleep 6;
private _again = [_b] call MON_read;
["LS starts fresh after it was switched off", (_again call MON_words) == (_home call MON_words), _again select [0, 400]] call MON_case;
MON_dev = _o;
[_d, "ls", "charge"] call MON_key;
private _armed = [{[MON_dev] call ACME_fnc_tempusLsArmed}, 15] call MON_wait;
sleep 0.5;
[_d, "ls", "shock"] call MON_key; sleep 2;
private _n = count (_o getVariable ["acme_tempusls_shocks", []]);
["LS charge and shock from its keys", _armed && {_n == _shocks + 1 || {_n == 1}} && {!([_o] call ACME_fnc_tempusLsArmed)}, format ["charged %1, shocks %2 (before %3)", _armed, _n, _shocks]] call MON_case;
private _after = [_b] call MON_read;
("LS after the shock: " + _after) call MON_log;
closeDialog 2; sleep 1;
[_o, "ls_world.png"] call MON_look;
