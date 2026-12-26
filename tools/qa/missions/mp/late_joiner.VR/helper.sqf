// B443b: the third player. In at the start, out when the actor logs JIPGO, back in (join in progress); answers looks.
call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player}};
(format ["join helper jip %1", didJIP]) call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4024, 3988, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_helperIn = player; publicVariable "MPX_helperIn";
MPX_helperJip = player; publicVariable "MPX_helperJip";
