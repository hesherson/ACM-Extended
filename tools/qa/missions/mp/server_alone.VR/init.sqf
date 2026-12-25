// What can be proven on the dedicated server alone (B451): AI sit in the players' slots and belong to the server, so no client and no
// Steam ticket is needed.
//   run_mp.ps1 -Part alone -Mission missions\mp\server_alone.VR -ServerOnly -LimitMin 4 -DonePattern "ALO\|DONE"
//   carrier.sqf   a plate carrier that is off while he is bagged, and while he is strapped down undressed
//   respawn.sqf   a new life starts clean, whatever he died with
if (!isServer) exitWith {};
ALO_log = {diag_log text ("ALO|" + _this)};
ALO_pass = 0; ALO_fail = 0;
ALO_case = {
    params ["_name", "_ok", "_text"];
    if (_ok) then {ALO_pass = ALO_pass + 1} else {ALO_fail = ALO_fail + 1};
    (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _name, _text]) call ALO_log;
};
ALO_wait = {params ["_cond", "_max"]; private _t = time; waitUntil {sleep 0.05; (call _cond) || {time - _t > _max}}; call _cond};
[] spawn {
    waitUntil {sleep 0.2; time > 5};
    ALO_slots = playableUnits;
    (format ["%1 AI in the players' slots", count ALO_slots]) call ALO_log;
    {_x disableAI "ALL"; _x setPosATL [4000 + 10 * _forEachIndex, 4000, 0];} forEach ALO_slots;
    sleep 1;
    private _runs = ["carrier.sqf", "respawn.sqf"] apply {[] execVM _x};
    waitUntil {sleep 0.5; (_runs findIf {!scriptDone _x}) < 0};
    (format ["DONE|%1|%2", ALO_pass, ALO_fail]) call ALO_log;
};
