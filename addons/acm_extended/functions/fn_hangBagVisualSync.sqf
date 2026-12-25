// Observer-only replicas: local props and rope preserve the provider's existing animation/physics behavior.
// B430: _slot 1 is the second bag, in the provider's other hand (fn_hangBagSecond.sqf). It has its own record,
// episode and placement under ACME_hang2_*, so the two bags are shown and retired independently.
params ["_medic", "_epoch", "_operation", ["_data", []], ["_owner", -1], ["_slot", 0]];
if (!hasInterface || {isNull _medic}) exitWith {};
private _key = ["ACME_hang_", "ACME_hang2_"] select _slot;
private _record = _medic getVariable [(_key + "RemoteVisual"), [-1, "", [], -1]];
if ((_record select 0) > _epoch) exitWith {};
if ((_record select 0) == _epoch && {(_record select 1) == "hide"}) exitWith {};
if (_operation == "show") then {
    private _episode = _medic getVariable [_key + "VisualEpisode", [-1, false]];
    if ((_episode select 0) < _epoch) exitWith {
        [{
            params ["_medic", "_epoch", "", "", "", ["_slot", 0]];
            isNull _medic || {((_medic getVariable [(["ACME_hang_", "ACME_hang2_"] select _slot) + "VisualEpisode", [-1, false]]) select 0) >= _epoch}
        }, {_this call ACME_fnc_hangBagVisualSync;}, _this, 3] call CBA_fnc_waitUntilAndExecute;
    };
};
// The wait above only exits its block. Unknown/stale episodes must not fall through to object creation.
if (_operation == "show" && {!((_medic getVariable [_key + "VisualEpisode", []]) isEqualTo [_epoch, true])}) exitWith {};
if (_operation == "show" && {local _medic} && {clientOwner == _owner}) exitWith {};
if (_operation == "show" && {(_record select 0) == _epoch} && {(_record select 1) == "show"}) exitWith {};

// Only the server can resolve remote object owners. Clients use local plus the sender's clientOwner.
private _ownerChanged = if (isServer) then {owner _medic != _owner} else {local _medic && {clientOwner != _owner}};
private _oldObjects = _record select 2;
if !(_oldObjects isEqualTo []) then {
    _oldObjects params ["_bag", "_anchor", "_bagHelper", "_rope"];
    if (!isNull _rope) then {[_rope] call ACME_fnc_ivLineDestroy;};
    {if (!isNull _x) then {detach _x; deleteVehicle _x;};} forEach [_bagHelper, _anchor, _bag];
};
if ((_record select 3) >= 0) then {[(_record select 3)] call CBA_fnc_removePerFrameHandler;};
_medic setVariable [(_key + "RemoteVisual"), [_epoch, "hide", [], -1]];
if (_operation != "show" || {!alive _medic} || {_medic getVariable ["ACE_isUnconscious", false]}
    || {!isNull objectParent _medic} || {_ownerChanged}) exitWith {};
_data params ["_patient", "_bagModel", "_bagTexture", "_handOffset", "_handSel", "_bagEuler",
    "_bone", "_lineEnd", "_bagOut", "_ropeClass", "_lineLength", "_segments", "", ["_part",""], ["_line",[]], ["_left",false]];
if (isNull _patient || {_bagModel == ""}) exitWith {};
private _bag = createSimpleObject [_bagModel, [0,0,0], true];
if (isNull _bag) exitWith {};
if (_bagTexture != "") then {_bag setObjectTexture [0,_bagTexture];};
[_bag,_medic,_handOffset,_handSel,_bagEuler,_bagModel,_left] call ACME_fnc_hangBagGrip;
private _anchor = if (_bone == "") then {objNull} else {[_patient, _lineEnd, _bone] call ACME_fnc_ivLineAnchor};
_bagOut = [_bag,_bagModel,_ropeClass,_patient,_line param [2,""],_part,_line] call ACME_fnc_ivDripChamber;
private _bagHelper = [_bag, _bagOut] call ACME_fnc_ivLineAnchor;
if (!isNull _bagHelper) then {
    _bagHelper disableCollisionWith _medic;
    if (!isNull _anchor) then {_bagHelper disableCollisionWith _anchor;};
};
private _rope = objNull;
// "IV line: draw the line" is this player's own option, as on poles (fn_ivStandVisual.sqf). The packet no longer
// decides it for everybody; its slot stays so the layout is the same.
if ((missionNamespace getVariable ["ACME_hang_useRope", true]) && {!isNull _anchor} && {!isNull _bagHelper}) then {
    _rope = [_anchor,_bagHelper,_bag,_bagOut,_lineLength,_segments,_ropeClass] call ACME_fnc_ivSetLine;
};
private _objects = [_bag, _anchor, _bagHelper, _rope];
if (!isNull _rope) then {_rope setVariable ["ACME_ivLineBinding", [_objects, 3]];};
private _record = [_epoch, "show", _objects, -1];
_medic setVariable [(_key + "RemoteVisual"), _record];
private _pfh = [{
    params ["_args", "_pfh"];
    _args params ["_medic", "_patient", "_epoch", "_owner", "_objects", "_bone", "_handSel", "_lastPlacement", ["_slot", 0]];
    private _key = ["ACME_hang_", "ACME_hang2_"] select _slot;
    // The captured local handles allow cleanup even after the provider object has been deleted.
    if (isNull _medic) exitWith {
        private _rope = _objects select 3;
        if (!isNull _rope) then {[_rope] call ACME_fnc_ivLineDestroy;};
        {if (!isNull _x) then {detach _x; deleteVehicle _x;};} forEach (_objects select [0, 3]);
        [_pfh] call CBA_fnc_removePerFrameHandler;
    };
    private _ownerChanged = if (isServer) then {owner _medic != _owner} else {local _medic && {clientOwner != _owner}};
    if (!alive _medic || {isNull _patient} || {_medic getVariable ["ACE_isUnconscious", false]}
        || {!isNull objectParent _medic} || {_ownerChanged}
        || {!((_medic getVariable [_key + "VisualEpisode", []]) isEqualTo [_epoch, true])}) then {
        [_medic, _epoch, "hide", [], -1, _slot] call ACME_fnc_hangBagVisualSync;
    } else {
        private _placement = _medic getVariable [_key + "VisualPlacement", []];
        if ((_placement param [0, -1]) == _epoch && {_placement isNotEqualTo _lastPlacement}) then {
            _placement params ["", "_handOffset", "_bagEuler", "_lineEnd"];
            _objects params ["_bag", "_anchor"];
            [_bag,_medic,_handOffset,_handSel,_bagEuler] call ACME_fnc_hangBagGrip;
            if (!isNull _anchor) then {[_patient, _lineEnd, _bone, _anchor] call ACME_fnc_ivLineAnchor;};
            _args set [7, _placement];
        };
    };
}, 0.2, [_medic, _patient, _epoch, _owner, _objects, _bone, _handSel, [], _slot]] call CBA_fnc_addPerFrameHandler;
_record set [3, _pfh];
