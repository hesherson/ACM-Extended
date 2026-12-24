// ======== L: eleven SKEDs carried by server rescuers, one thing goes wrong with each (srv.sqf, LFT_S_lanes) ========
// The rescuers are AI on the server and act through the mod's own request, as a player's menu does.
["eleven carries that go wrong", {
    LFT_lanesOut = nil; LFT_lanesSeen = nil;
    private _all = []; for "_i" from 0 to 10 do {_all pushBack (_i call LFT_pat)};
    ["server", {[_this] spawn LFT_S_lanes; true}, _all] call LFT_on;
    if !([{!isNil "LFT_lanesOut"}, 75] call LFT_wait) exitWith {["the server's lanes came to an end", false, "no result in 75 s"] call LFT_ok};
    // every machine must agree afterwards. The three players go along the row, so that they are told what is near.
    {
        _x params ["_kind", "_o", "_p"];
        if (!isNull _o || {!isNull _p}) then {
            private _at = getPosATL ([_o, _p] select (isNull _o)); _at set [2, 0];
            [_at vectorAdd [0, -4, 0], 0] call LFT_put;
            {if (_x in LFT_machines) then {[_x, {params ["_at"]; [_at, 0] call LFT_put; true}, [_at vectorAdd ([[-2, -4, 0], [2, -4, 0]] select (_x == "helper"))], 5] call LFT_on}} forEach ["helper", "watch"];
            sleep 1;
            [_kind, _o, _p] call LFT_snap;
        };
    } forEach LFT_lanesOut;
    private _dead = ((LFT_lanesOut select {(_x select 0) == "casualty dies"}) param [0, ["", objNull, objNull]]) select 2;
    if (!isNull _dead) then {
        private _o = [_dead] call LFT_litter;
        ["a dead casualty can be unstrapped", !isNull _o && {[_o, 0.9, 0] call LFT_at; sleep 0.5; [_o, "acme_sked_unstrapObj"] call LFT_act} && {[14] call LFT_bar; [{isNull ([_dead] call LFT_litter)}, 5] call LFT_wait}, _o call LFT_name] call LFT_ok;
    };
    LFT_lanesSeen = true; publicVariable "LFT_lanesSeen";
}, 140] call LFT_step;
