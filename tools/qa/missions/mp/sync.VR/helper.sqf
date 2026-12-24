// The second medic. It does what the actor asks (SYN_h), and it is the player who leaves and comes back in block D.
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
(format ["join helper, late %1", didJIP]) call SYN_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4002, 3996, 0]; player setDir 0;
call compile preprocessFileLineNumbers "lib.sqf";
MPX_helperUnit = player; publicVariable "MPX_helperUnit";
MPX_helperKit = [] call SYN_fKit;
MPX_helperIn = [didJIP, clientOwner]; publicVariable "MPX_helperIn";
if (didJIP) then {MPX_helperLate = [clientOwner, call SYN_clock]; publicVariable "MPX_helperLate"};
while {true} do {
    (format ["fps|%1|sample %2 ms", diag_fps toFixed 1, SYN_sampleMs toFixed 1]) call SYN_log; SYN_sampleMs = 0;
    sleep 10;
};
