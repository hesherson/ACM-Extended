// Logging. Every verdict is written once, in the actor's RPT: other machines send their lines there.
SYN_me = if (isServer) then {"server"} else {profileName};
SYN_isActor = hasInterface && {profileName == "actor"};
SYN_log = {diag_log text ("SYN|" + _this)};
SYN_pass = 0; SYN_fail = 0; SYN_skip = 0;
SYN_line = {
    // [text]: PASS, FAIL and SKIP lines are counted here
    params ["_t"];
    if ((_t select [0, 5]) == "PASS|") then {SYN_pass = SYN_pass + 1};
    if ((_t select [0, 5]) == "FAIL|") then {SYN_fail = SYN_fail + 1};
    if ((_t select [0, 5]) == "SKIP|") then {SYN_skip = SYN_skip + 1};
    _t call SYN_log;
};
SYN_say = {
    // to the actor's log, from any machine
    if (SYN_isActor) exitWith {[_this] call SYN_line};
    if (isNil "MPX_actor") exitWith {("UNSENT|" + _this) call SYN_log};
    ["SYN_line", [_this], MPX_actor] call CBA_fnc_targetEvent;
};
SYN_case = {
    // [name, true/false, detail]
    params ["_id", "_ok", "_txt"];
    (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _id, _txt]) call SYN_say;
};
SYN_info = {("INFO|" + _this) call SYN_say};
SYN_skipped = {params ["_id", "_why"]; (format ["SKIP|%1|%2", _id, _why]) call SYN_say};
["SYN_line", {_this call SYN_line}] call CBA_fnc_addEventHandler;
["SYN_vest", {params ["_u"]; _u addVest "V_PlateCarrier1_rgr"}] call CBA_fnc_addEventHandler;   // (where he is local)
SYN_wait = {
    // wait until the condition holds, at most _max seconds; returns whether it holds
    params ["_cond", "_max", ["_args", []]];
    private _t = diag_tickTime;
    waitUntil {sleep 0.1; (_args call _cond) || {diag_tickTime - _t > _max}};
    _args call _cond
};
// One clock for all machines (they run on one PC): seconds since the server's start value.
SYN_clock = {
    private _t = systemTimeUTC;
    private _s = (_t select 3) * 3600 + (_t select 4) * 60 + (_t select 5) + (_t select 6) / 1000;
    private _d = _s - (missionNamespace getVariable ["SYN_base", _s]);
    if (_d < -40000) then {_d = _d + 86400};     // (midnight)
    _d
};
