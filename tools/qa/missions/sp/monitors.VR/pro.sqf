// Tempus Pro: every key, the Send answer, the kept state, automatic pressures with the screen closed, a finger without a pulse.
private _o = createVehicle ["ACME_TempusPro", _pos vectorAdd [0.8, 1, 0], [], 0, "CAN_COLLIDE"];
_o setDir 180;
[_o, _pat] call ACME_fnc_tempusConnect;
_o setVariable ["acme_tempus_sensors", [true, true, true, true, true], true];
[_o, true] call ACME_fnc_tempusPower;
sleep 1;
[_o] call ACME_fnc_tempusUse;
private _open = [{!isNull (uiNamespace getVariable ["ACME_Tempus_dlg", displayNull])}, 8] call MON_wait;
private _d = uiNamespace getVariable ["ACME_Tempus_dlg", displayNull];
private _b = _d displayCtrl 100;
private _ready = [{(((uiNamespace getVariable ["ACME_Tempus_dlg", displayNull]) displayCtrl 100) getVariable ["acme_tempus_ready", false])}, 20] call MON_wait;
["Pro screen opens", _open && _ready, format ["open %1, page ready %2", _open, _ready]] call MON_case;
if (!_ready) exitWith {};
[_b, "pro"] call MON_hook;
sleep 13; // the start-up of the monitor
private _ask = [_b] call MON_read;
("Pro asks: " + _ask) call MON_log;
["Pro asks for the patient after its self test", "Admit new patient" in _ask, _ask select [0, 200]] call MON_case;
_b ctrlWebBrowserAction ["ExecJS", "document.querySelector('.startup-new-later').click()"];
sleep 4;
private _on = (_o getVariable ["acme_tempus_pw", []]) param [2, false];
private _home = [_b] call MON_read;
("Pro home: " + _home) call MON_log;
["Pro runs after its start-up", _on && {count _home > 40}, format ["measuring %1, %2 letters on the screen", _on, count _home]] call MON_case;
private _seen = [];
{
    _x params ["_key", "_back"];
    [_d, "pro", "home"] call MON_key; sleep 0.8;
    private _was = ([_b] call MON_read) call MON_words;
    private _found = [_d, "pro", _key] call MON_key;
    sleep 0.8;
    private _now = [_b] call MON_read;
    (format ["Pro %1: %2", _key, _now]) call MON_log;
    [format ["Pro key %1 does something", _key], _found && {(_now call MON_words) != _was}, format ["key found %1, other words than on Home %2", _found, (_now call MON_words) != _was]] call MON_case;
    _seen pushBack [_key, _now call MON_words];
} forEach [["main"], ["display"], ["alarms"], ["tc3"], ["events"], ["snapshot"], ["send"]];
// Two different keys never lead to the same screen (a snapshot and Send answer on the screen that is open).
private _same = [];
{private _a = _x; {if ((_a select 0) != (_x select 0) && {(_a select 1) == (_x select 1)}) then {_same pushBack [_a select 0, _x select 0]}} forEach _seen} forEach _seen;
["Pro keys lead to different screens", _same isEqualTo [], str _same] call MON_case;
sleep 3;
[_d, "pro", "home"] call MON_key; sleep 0.8;
[_d, "pro", "events"] call MON_key; sleep 0.8;
private _ev = [_b] call MON_read;
["Pro snapshot is in the events", "napshot" in _ev, _ev select [0, 300]] call MON_case;
[_d, "pro", "main"] call MON_key; sleep 0.8;
[_d, "pro", "previous"] call MON_key; sleep 0.8;
["Pro previous goes back", (([_b] call MON_read) call MON_words) == (_ev call MON_words), ([_b] call MON_read) select [0, 200]] call MON_case;
[_d, "pro", "home"] call MON_key; sleep 0.8;
["Pro home comes back", (([_b] call MON_read) call MON_words) != (_ev call MON_words), ""] call MON_case;
private _st = _o getVariable ["acme_tempus_st", ""];
["Pro keeps its state on the device", count _st > 20, format ["%1 letters", count _st]] call MON_case;
// The state is changed as another medic would change it, then the screen is closed: a pressure every minute.
private _auto = "{""nibpMode"":""Auto"",""nibpInterval"":1}";
_o setVariable ["acme_tempus_st", _auto, true];
sleep 2;
["Pro takes over another medic's setting", !isNull _d && {(_b getVariable ["acme_tempus_sSt", ""]) in [_auto, _o getVariable ["acme_tempus_st", ""]]}, _b getVariable ["acme_tempus_sSt", ""]] call MON_case;
closeDialog 2;
sleep 1;
[_o, "pro_world.png"] call MON_look;
private _bp0 = _o getVariable ["acme_tempus_bp", []];
MON_dev = _o; MON_bp0 = _bp0;
private _t = diag_tickTime;
private _got = [{(MON_dev getVariable ["acme_tempus_bp", []]) isNotEqualTo MON_bp0}, 100] call MON_wait;
["Pro automatic pressure with the screen closed", _got, format ["%1 after %2 s", _o getVariable ["acme_tempus_bp", []], round (diag_tickTime - _t)]] call MON_case;
// No pulse: the finger probe has no signal, and the screen says so.
[_pat, true] call ace_medical_status_fnc_setCardiacArrestState;
sleep 5;
private _v = _o getVariable ["acme_tempus_v", []];
["Pro finger without a pulse gives no number", (_v param [5, 0]) == -1, str _v] call MON_case;
[_o] call ACME_fnc_tempusUse;
[{(((uiNamespace getVariable ["ACME_Tempus_dlg", displayNull]) displayCtrl 100) getVariable ["acme_tempus_ready", false])}, 20] call MON_wait;
_d = uiNamespace getVariable ["ACME_Tempus_dlg", displayNull]; _b = _d displayCtrl 100;
[_b, "pro"] call MON_hook;
sleep 7;
private _arrest = [_b] call MON_read;
["Pro reopened in an arrest", count _arrest > 40, _arrest select [0, 700]] call MON_case;
// The alarms take turns at the top of the screen, each after its own delay.
private _named = "";
for "_i" from 1 to 14 do {
    private _t = [_b] call MON_read;
    {if (_x in _t && {!(_x in _named)}) then {_named = _named + _x + "; "}} forEach ["Asystole", " VF ", " VT ", "No breaths", "Heart rate low", "Resp low", "Pulse rate"];
    sleep 1.5;
};
["Pro calls a flat line asystole", "Asystole" in _named, _named] call MON_case;
_pat setVariable ["ACM_circulation_Cardiac_RhythmState", 2, true];
private _vf = "";
for "_i" from 1 to 10 do {
    if (" VF " in _vf) exitWith {};
    sleep 1.5; _vf = [_b] call MON_read;
};
["Pro names a fibrillation", " VF " in _vf, _vf select [0, 160]] call MON_case;
closeDialog 2;
sleep 1;
[_o, "pro_arrest.png"] call MON_look;
_pat setVariable ["ACM_circulation_Cardiac_RhythmState", 0, true];
[_pat, false] call ace_medical_status_fnc_setCardiacArrestState;
MON_pro = _o;
