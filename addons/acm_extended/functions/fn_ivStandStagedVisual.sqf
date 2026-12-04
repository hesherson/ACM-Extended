/* B397: draw (or remove) a staged set's bag on an IV stand's hook on this machine (fn_ivStandServer.sqf "stage",
 * a JIP event per hook). A local, collision-free prop made from the bag's class, so its fluid's picture shows; it
 * goes with the stand when the stand is dragged (attached to it).
 * [stand, hook, show, fluid ("blood", "plasma", "plasmalyte", "fluid"), volume] */
if (!hasInterface) exitWith {};
params ["_stand", "_slot", "_show", ["_fluid", "fluid"], ["_volume", 500],["_branch",[]],["_warm",false]];
if (isNil "ACME_ivStand_stagedLocal") then {ACME_ivStand_stagedLocal = createHashMap;};
private _key = format ["%1_%2", hashValue _stand, _slot];
private _old = ACME_ivStand_stagedLocal getOrDefault [_key, objNull];
if (_show && {!isNull _old} && {attachedTo _old isEqualTo _stand} && {(_old getVariable ["ACME_stageAppearance",[]]) isEqualTo [_fluid,_volume,_branch,_warm]}) exitWith {};
if (!isNull _old) then {detach _old; deleteVehicle _old;};
ACME_ivStand_stagedLocal deleteAt _key;
// Retire props whose stand disappeared before the removal event arrived.
{if (isNull attachedTo _y) then {deleteVehicle _y; ACME_ivStand_stagedLocal deleteAt _x;};} forEach +ACME_ivStand_stagedLocal;
if (!_show || {isNull _stand}) exitWith {};

([_fluid,_volume] call ACME_fnc_ivBagAppearance) params ["_model","_tex"];
private _hook = (missionNamespace getVariable ["ACME_ivStand_hooks", [[0, 0.13, 0.76], [0, -0.13, 0.76]]]) param [_slot, [0, 0.13, 0.76]];
private _bag = createSimpleObject [_model, [0, 0, 0], true];
_bag setVariable ["ACME_stageAppearance",[_fluid,_volume,_branch,_warm]];
if (_tex != "") then {_bag setObjectTexture [0,_tex];};
if (_stand isKindOf "ACME_IVCarabiner") then {
    [_stand,_bag,_model] call ACME_fnc_ivRigBag;
} else {
    _bag attachTo [_stand, _hook];
    (missionNamespace getVariable ["ACME_ivStand_bagVectors", [[0, 1, 0], [0, 0, -1]]]) params ["_dir", "_up"];
    _bag setVectorDirAndUp [_dir, _up];
};
_bag setVariable ["ACME_ivStagedWarm",_warm];
private _coil = objNull;
if (_stand isKindOf "ACME_IVCarabiner") then {
    private _path = getText (configFile >> "CfgVehicles" >> _model >> "ACME_stagedTube");
    if (_branch isNotEqualTo []) then {
        _path = "\acm_extended\models\qtts_coil_" + getText (configFile >> "CfgVehicles" >> _model >> "ACME_setSize") + ".p3d";
    };
    if (_warm && {_branch isEqualTo []}) then {
        _path = "\acm_extended\models\qtts_coil_single_" + getText (configFile >> "CfgVehicles" >> _model >> "ACME_setSize") + ".p3d";
    };
    _coil = createSimpleObject [_path,getPosWorld _bag,true];
    _coil attachTo [_bag,[0,0,0]];
    _bag setVariable ["ACME_ivStagedCoil",_coil];
};
[_bag,_model,_fluid,objNull,"","",[],_coil,_branch] call ACME_fnc_ivDripChamber;
ACME_ivStand_stagedLocal set [_key, _bag];
