// The optional Hatchet rescue station is on the apron west of the medical tent.
if (!isServer || {!isClass (configFile >> "CfgVehicles" >> "vtx_MH60M")}
    || {isNil "vtx_uh60_hoist_fnc_deployHook"}) exitWith {};
private _heli = createVehicle ["vtx_MH60M",[1424,3600,0],[],0,"NONE"];
_heli setDir 0;
ACME_testZoneRescueHelo = _heli;
publicVariable "ACME_testZoneRescueHelo";
sleep 2;
_heli animateSource ["hoist_hide",0,true];
_heli animateSource ["hoist_hook_hide",0,true];
if ([_heli] call vtx_uh60_hoist_fnc_canDeployHook) then {
    [_heli] call vtx_uh60_hoist_fnc_deployHook;
    [_heli] call vtx_uh60_hoist_fnc_lowerHookToGround;
};
