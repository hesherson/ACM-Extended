// The helper (second rescuer) and the watch (the medic). They wait for the actor's orders (LFT_ask, lib.sqf).
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"} && {!isNil "ace_interact_menu_fnc_compileMenu"}};
("INFO|" + LFT_me + "|join " + LFT_me) call LFT_log;
disableUserInput true;
player allowDamage false;
player addBackpack "B_Carryall_khk";
if (LFT_me == "watch") then {
    {for "_i" from 1 to 40 do {player addItemToBackpack _x}} forEach ["ACME_IV_16g"];
    setViewDistance 500; setObjectViewDistance [400, 50];
};
{if (!isNil "LFT_station") then {[LFT_station vectorAdd _x, 0] call LFT_put}} forEach [[[-4, -5, 0], [4, -5, 0]] select (LFT_me == "helper")];
sleep 2;
missionNamespace setVariable [format ["LFT_in_%1", LFT_me], [player, didJIP, diag_tickTime], true];
// after a respawn he may be hurt no more than before
player addEventHandler ["Respawn", {params ["_new"]; _new allowDamage false; LFT_newBody = [_new, _this select 1]; publicVariable "LFT_newBody";}];
["INFO", LFT_me, format ["ready, joined late %1", didJIP]] call LFT_tell;
