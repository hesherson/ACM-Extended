// The other machine: writes down what it knows of the actor when it is asked, and joins again near the end.
waitUntil {time > 1 && {!isNull player}};
"join helper" call GAS_log;
player allowDamage false; player setPosATL [3900, 3900, 0];
GAS_helperIn = player; publicVariable "GAS_helperIn";
"GAS_get" addPublicVariableEventHandler {
    params ["", "_v"];
    _v params ["_reply", "_code", "_args"];
    missionNamespace setVariable [_reply, _args call compile _code, true];
};
