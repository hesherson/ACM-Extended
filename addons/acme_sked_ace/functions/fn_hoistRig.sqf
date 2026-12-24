// The sling set and its curled sheet belong to the litter and are visible to JIP.
params ["_litter","_rig"];
if (!isServer || {typeOf _litter != "ACME_SKED_Wrapped"} || {_rig isEqualTo (_litter getVariable ["acme_hoistRigged",false])}) exitWith {};
private _parts = _litter getVariable ["acme_hoistParts",[]];
if (!_rig && {!isNull (_litter getVariable ["acme_hoistHook",objNull])}) exitWith {};
if (_rig) then {
    private _covered = ((_litter getVariable ["acme_strap_arcsFor",[0,0]])#0) in [1,2,true];
    _litter setVariable ["acme_hoistCovered",_covered,true];
    [_litter,true,_covered] call acme_sked_fnc_skedWaist;
    [_litter,"staged"] call acme_sked_fnc_hoistVisual;
    if (isNil {_litter getVariable "acme_hoistDeleted"}) then {
        _litter setVariable ["acme_hoistDeleted",_litter addEventHandler ["Deleted",{
            private _helper = (_this#0) getVariable ["acme_hoistHelper",objNull];
            if (!isNull _helper) then {["acme_sked_hoistMass",[_helper,0],_helper] call CBA_fnc_targetEvent};
            deleteVehicle ((_this#0) getVariable ["acme_hoistPivot",objNull]);
            private _hook = (_this#0) getVariable ["acme_hoistHook",objNull];
            if (!isNull _hook && {(_hook getVariable ["vtx_attachedUnit",objNull]) isEqualTo (_this#0)}) then {
                _hook setVariable ["vtx_attachedUnit",objNull,true];
            };
            {deleteVehicle _x} forEach ((_this#0) getVariable ["acme_hoistParts",[]]);
        }]];
    };
} else {
    {deleteVehicle _x} forEach _parts;
    _litter setVariable ["acme_hoistParts",[]];
    _litter setVariable ["acme_hoistVisual","",true];
    // v1.4.1.2: the SKED's own straps are either-or with the hoist slings ("make sure the sked straps are always
    // accessible except when the hoist straps are out", mavis 2026-12-14): with the slings put away the tow web comes
    // off the waist at once (it stayed stowed there, and the tow handle, handles and side lift were gone, until
    // "Release tow handle from waist" was found).
    [_litter,false] call acme_sked_fnc_skedWaist;
};
_litter setVariable ["acme_hoistRigged",_rig,true];

