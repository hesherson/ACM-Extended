// Log lines, checks, waiting, and code run on the server. Every machine loads this file.
LOD_who = if (isDedicated) then {"server"} else {profileName};
LOD_log = {diag_log text ("LOD|" + _this)};
// LOD|INFO|<hold>|<machine>|<what>|<text>
LOD_info = {
    params ["_win", "_what", "_text"];
    // a log line is cut at about 1000 characters: a longer text goes on in the next lines
    private _part = 1;
    while {count _text > 850} do {
        (["INFO", _win, LOD_who, format ["%1 (part %2)", _what, _part], _text select [0, 850]] joinString "|") call LOD_log;
        _text = _text select [850];
        _part = _part + 1;
    };
    (["INFO", _win, LOD_who, if (_part > 1) then {format ["%1 (part %2)", _what, _part]} else {_what}, _text] joinString "|") call LOD_log;
};

LOD_pass = 0;
LOD_fail = 0;
LOD_skip = 0;
// Every check line is written by the actor, so all checks and their count are in one file.
// The other machines send theirs to him. _ok: true, false, or "skip" (the check could not run).
LOD_checkLog = {
    params ["_name", "_ok", "_detail"];
    if (missionNamespace getVariable ["LOD_isDone", false]) exitWith {(format ["INFO|late check|%1|%2|%3", _name, _ok, _detail]) call LOD_log};
    if (_ok isEqualType "") exitWith {
        LOD_skip = LOD_skip + 1;
        (["SKIP", _name, _detail] joinString "|") call LOD_log;
    };
    if (_ok) then {LOD_pass = LOD_pass + 1} else {LOD_fail = LOD_fail + 1};
    ([["FAIL", "PASS"] select _ok, _name, _detail] joinString "|") call LOD_log;
};
LOD_check = {
    params ["_name", "_ok", "_detail"];
    if (count _detail > 700) then {_detail = (_detail select [0, 700]) + " ..."};
    if (LOD_who == "actor") exitWith {[_name, _ok, _detail] call LOD_checkLog};
    LOD_chk = [_name, _ok, _detail];
    publicVariable "LOD_chk";
};
if (LOD_who == "actor") then {
    "LOD_chk" addPublicVariableEventHandler {(_this select 1) call LOD_checkLog};
};

// Wait for a condition, at most so many seconds. Returns true if it came true.
LOD_wait = {
    params ["_code", "_limit", ["_args", []]];
    private _t = diag_tickTime;
    private _ok = false;
    waitUntil {
        sleep 0.05;
        _ok = _args call _code;
        if (isNil "_ok") then {_ok = false};
        _ok || {diag_tickTime - _t > _limit}
    };
    _ok
};

// Run code on the server and wait for its answer (nil after 12 s): [code as text, arguments] call LOD_srv
LOD_srvN = 0;
LOD_srv = {
    params ["_code", ["_args", []]];
    LOD_srvN = LOD_srvN + 1;
    private _r = format ["LOD_r_%1_%2", clientOwner, LOD_srvN];
    LOD_do = [_code, _args, _r];
    publicVariableServer "LOD_do";
    [{!isNil {missionNamespace getVariable (_this select 0)}}, 12, [_r]] call LOD_wait;
    missionNamespace getVariable _r
};
