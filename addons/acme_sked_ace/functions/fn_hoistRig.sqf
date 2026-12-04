// The sling set and its curled sheet belong to the litter and are visible to JIP.
params ["_litter","_rig"];
if (!isServer || {typeOf _litter != "ACME_SKED_Wrapped"} || {_rig isEqualTo (_litter getVariable ["acme_hoistRigged",false])}) exitWith {};
private _parts = _litter getVariable ["acme_hoistParts",[]];
if (_rig) then {
    private _covered = ((_litter getVariable ["acme_strap_arcsFor",[0,0]])#0) in [1,2,true];
    [_litter,true,_covered] call acme_sked_fnc_skedWaist;
    private _obj = createSimpleObject ["acme_sked\sked_slings_bare.p3d",getPosWorld _litter];
    _obj attachTo [_litter,[0,0,0]];
    _parts pushBack _obj;
    if (isNil {_litter getVariable "acme_hoistDeleted"}) then {
        _litter setVariable ["acme_hoistDeleted",_litter addEventHandler ["Deleted",{
            {deleteVehicle _x} forEach ((_this#0) getVariable ["acme_hoistParts",[]]);
        }]];
    };
} else {
    {deleteVehicle _x} forEach _parts;
    _parts = [];
};
_litter setVariable ["acme_hoistParts",_parts];
_litter setVariable ["acme_hoistRigged",_rig,true];

