// The observer: a player who treats nobody. Only his copy of every casualty counts.
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join watch" call SYN_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4002, 3990, 0]; player setDir 0;
MPX_watchIn = player; publicVariable "MPX_watchIn";
while {true} do {
    (format ["fps|%1|sample %2 ms", diag_fps toFixed 1, SYN_sampleMs toFixed 1]) call SYN_log; SYN_sampleMs = 0;
    sleep 10;
};
