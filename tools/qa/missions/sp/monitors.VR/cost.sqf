// What eight running Tempus Pro cost a player who stands beside them.
private _before = [8] call MON_frame;
private _all = [];
for "_i" from 1 to 7 do {
    private _p = _pos vectorAdd [3 * sin (_i * 45), 3 * cos (_i * 45), 0];
    private _u = createAgent ["B_Soldier_F", _p, [], 0, "CAN_COLLIDE"];
    _u disableAI "ALL"; [_u, true, 600, true] call ace_medical_fnc_setUnconscious;
    private _m = createVehicle ["ACME_TempusPro", _p vectorAdd [0.6, 0, 0], [], 0, "CAN_COLLIDE"];
    [_m, _u] call ACME_fnc_tempusConnect;
    _m setVariable ["acme_tempus_sensors", [true, true, true, true, true], true];
    _all pushBack [_u, _m];
};
sleep 10;
private _off = [8] call MON_frame;
{[_x select 1, true] call ACME_fnc_tempusPower} forEach _all;
sleep 16;
private _running = [10] call MON_frame;
["seven more monitors cost little", _running - _off < 1.5, format ["one monitor %1 ms a frame, seven more casualties with monitors off %2 ms, on %3 ms", _before toFixed 2, _off toFixed 2, _running toFixed 2]] call MON_case;
[MON_pro, "pro_end.png"] call MON_look;
