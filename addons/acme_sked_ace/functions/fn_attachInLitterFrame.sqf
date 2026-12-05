// Saved equipment and casualty poses are expressed in litter model space.
params ["_part","_litter","_offset",["_dir",[0,1,0]],["_up",[0,0,1]]];
private _root = _litter getVariable ["acme_hoistRoot",objNull];
if (isNull _root) then {
    _root = _litter;
} else {
    _offset = _offset vectorDiff (getArray (configFile >> "ACME_HoistPaths" >> "loadedPin"));
};
_part attachTo [_root,_offset];
_part setVectorDirAndUp [_dir,_up];
