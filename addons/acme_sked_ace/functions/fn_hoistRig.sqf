// The sling set and its curled sheet belong to the litter and are visible to JIP.
params ["_litter","_rig"];
if (!isServer || {typeOf _litter != "ACME_SKED_Wrapped"} || {_rig isEqualTo (_litter getVariable ["acme_hoistRigged",false])}) exitWith {};
private _parts = _litter getVariable ["acme_hoistParts",[]];
if (_rig) then {
    private _covered = ((_litter getVariable ["acme_strap_arcsFor",[0,0]])#0) in [1,2,true];
    {
        private _obj = createSimpleObject [_x,getPosWorld _litter];
        _obj attachTo [_litter,[0,0,0]];
        _parts pushBack _obj;
    } forEach ["acme_sked\sked_hoist_shell.p3d",["acme_sked\sked_slings_bare.p3d","acme_sked\sked_slings_covered.p3d"] select _covered];
    if (isNil {_litter getVariable "acme_hoistDeleted"}) then {
        _litter setVariable ["acme_hoistDeleted",_litter addEventHandler ["Deleted",{
            {deleteVehicle _x} forEach ((_this#0) getVariable ["acme_hoistParts",[]]);
        }]];
    };
} else {
    {deleteVehicle _x} forEach _parts;
    _parts = [];
};
_litter animateSource ["hoist_sheet",[0,1] select _rig,true];
_litter setVariable ["acme_hoistParts",_parts];
_litter setVariable ["acme_hoistRigged",_rig,true];

