/* B395: draw (or remove) a bag hung on an IV stand's hook, and its line to the casualty, on this machine
 * (fn_ivStandServer.sqf sends it to every machine, JIP included). Everything here is a local, collision-free
 * prop: the bag art is the hold's (ACE bag model with the fluid's texture), the line is the hold's IV line rope
 * from the same point on the casualty. */
if (!hasInterface && {!isServer}) exitWith {};
params ["_stand", "_slot", "_patient", "_show", ["_key", "", [""]], ["_model", ""], ["_tex", ""], ["_ropeClass", ""], ["_vol", 500], ["_part", ""], ["_site", -1], ["_iv", true], ["_length", missionNamespace getVariable ["ACME_hang_lineLength", 3]]];
if (isNil "ACME_ivStand_local") then {ACME_ivStand_local = createHashMap;};
private _localKey = if (_key != "") then {_key} else {format ["%1_%2", hashValue _stand, _slot]};

// The server already built the authoritative hook before broadcasting its resolved length.
if (_show && {_key != ""} && {_localKey in ACME_ivStand_local}) exitWith {};

// whatever this hook showed before goes first (and any drawing whose stand is gone)
private _drop = [];
{
    if (_x == _localKey || {isNull (_y param [4, objNull])} || {(_y param [4, objNull]) isEqualTo _stand && {(_y param [5, -1]) == _slot}}) then {
        _y params [["_bag", objNull], ["_anchor", objNull], ["_helper", objNull], ["_rope", objNull]];
        if (!isNull _rope) then {[_rope] call ACME_fnc_ivLineDestroy;};
        {if (!isNull _x) then {detach _x; deleteVehicle _x;};} forEach [_helper, _anchor, _bag];
        _drop pushBack _x;
    };
} forEach ACME_ivStand_local;
{ACME_ivStand_local deleteAt _x;} forEach _drop;
if (!_show || {isNull _stand} || {isNull _patient} || {_model == ""}) exitWith {};

private _hook = (missionNamespace getVariable ["ACME_ivStand_hooks", [[0, 0.13, 0.76], [0, -0.13, 0.76]]]) param [_slot, [0, 0.13, 0.76]];
private _bag = createSimpleObject [_model, [0, 0, 0], true];
_bag setObjectTexture [0, _tex];  // (_model is the bag class: a simple object made from a model path ignores textures)
_bag attachTo [_stand, _hook];
(missionNamespace getVariable ["ACME_ivStand_bagVectors", [[0, 1, 0], [0, 0, -1]]]) params ["_dir", "_up"];
_bag setVectorDirAndUp [_dir, _up];

private _endpoint = [_part, _site, _iv] call ACME_fnc_ivPatientEndpoint;
_endpoint params ["_bone", "_offset"];
private _anchor = if (_bone == "") then {objNull} else {[_patient, _offset, _bone] call ACME_fnc_ivLineAnchor};
private _bagOut = getArray (configFile >> "CfgVehicles" >> _model >> "ACME_lineOutlet");
private _helper = [_bag, _bagOut] call ACME_fnc_ivLineAnchor;
if (!isNull _helper) then {
    _helper disableCollisionWith _stand;
    if (!isNull _anchor) then {_helper disableCollisionWith _anchor;};
};
if (!isNull _helper && {_length > 0}) then {_helper setVariable ["ACME_ivDeployedLength", _length];};
private _rope = objNull;
if (hasInterface && {(missionNamespace getVariable ["ACME_hang_useRope", true])} && {!isNull _anchor} && {!isNull _helper}) then {
    _rope = [_anchor, [0, 0, 0], _helper, [0, 0, 0],
        _length, missionNamespace getVariable ["ACME_hang_lineSagSegs", 24], _ropeClass] call ACME_fnc_ivLineCreate;
};
private _drawing = [_bag, _anchor, _helper, _rope, _stand, _slot];
ACME_ivStand_local set [_localKey, _drawing];
if (!isNull _rope) then {_rope setVariable ["ACME_ivLineBinding", [_drawing, 3]];};
