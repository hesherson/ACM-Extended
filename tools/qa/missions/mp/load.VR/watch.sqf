// The observer: a player who does nothing. He stands so that he sees both groups, with two monitors within 6 m
// (that is how far the mod draws the picture on a Tempus Pro), and reads the casualties' variables (measure.sqf).
waitUntil {time > 1 && {!isNull player} && {!isNil "LOD_meterReady"}};
"join watch" call LOD_log;
disableUserInput true;
player allowDamage false;
removeAllWeapons player;
player setPosATL [4008.5, 3993.5, 0];
player setDir 0;
setViewDistance 400; setObjectViewDistance [300, 50]; setTerrainGrid 25;
LOD_watchIn = player;
publicVariable "LOD_watchIn";
[{!isNil "LOD_ended"}, 3000, []] call LOD_wait;
"watch end" call LOD_log;
