// Saved equipment and casualty poses are expressed in litter model space.
params ["_part","_litter","_offset",["_dir",[0,1,0]],["_up",[0,0,1]]];
// Give cabin equipment the same immediate parent as the casualty. Each
// additional attachTo level can be a render frame apart in a moving aircraft.
private _station = _litter getVariable ["acme_sked_vehicleFrame",[]];
private _vehicle = _litter getVariable ["acme_sked_inVehicle",objNull];
if (!isNull _vehicle && {_station isNotEqualTo []} && {(attachedTo _litter) isEqualTo _vehicle}) exitWith {
    _station params ["_origin","_heading"];
    private _rotate = {
        params ["_right","_forward","_height"];
        [_right*cos _heading + _forward*sin _heading, _forward*cos _heading - _right*sin _heading, _height]
    };
    _part attachTo [_vehicle,_origin vectorAdd (_offset call _rotate)];
    _part setVectorDirAndUp [_dir call _rotate,_up call _rotate];
};
private _root = _litter getVariable ["acme_hoistRoot",objNull];
if (isNull _root) then {
    _root = _litter;
} else {
    _offset = _offset vectorDiff (getArray (configFile >> "ACME_HoistPaths" >> "loadedPin"));
};
_part attachTo [_root,_offset];
_part setVectorDirAndUp [_dir,_up];
