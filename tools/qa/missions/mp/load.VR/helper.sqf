// The second medic: treats the casualties of his own group when the actor says so.
waitUntil {time > 1 && {!isNull player} && {!isNil "LOD_meterReady"}};
"join helper" call LOD_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4017, 3994, 0];
player setDir 0;
setViewDistance 400; setObjectViewDistance [300, 50]; setTerrainGrid 25;
call compile preprocessFileLineNumbers "medic.sqf";
call LOD_ready;
[1] call LOD_toMiddle;
LOD_hcmd = [];
"LOD_hcmd" addPublicVariableEventHandler {
    (_this select 1) spawn {
        scriptName "lod_helper";
        params ["_serial", "_from", "_to"];
        [{count LOD_pats >= (_this select 0)}, 20, [_to]] call LOD_wait;
        [1, _from, _to] call LOD_treatAll;
        LOD_hdone = _serial;
        publicVariable "LOD_hdone";
    };
};
LOD_helperIn = player;
publicVariable "LOD_helperIn";
[{!isNil "LOD_ended"}, 3000, []] call LOD_wait;
"helper end" call LOD_log;
