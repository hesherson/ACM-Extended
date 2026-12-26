// ======== V: every vehicle model in the loaded game: seat a strapped casualty, take him out (server, srv.sqf) ========
// AI rescuers on the server send the request that the left click of the transfer selector sends, and ACE's own unload.
["every vehicle", {
    LFT_sweepDone = nil;
    ["server", {params ["_s", "_n"]; [_s, _n] spawn LFT_S_sweep; true}, [270, 12]] call LFT_on;
    private _end = [{!isNil "LFT_sweepDone"}, 345] call LFT_wait;
    ["the sweep came to its end", _end, ""] call LFT_ok;
    sleep 1;
}, 355] call LFT_step;
