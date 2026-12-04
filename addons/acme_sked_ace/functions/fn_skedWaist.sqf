// Server-owned secured tow web and head sheet. A released handle can be dragged normally.
params ["_litter","_stowed",["_covered",false]];
if (!isServer || {typeOf _litter != "ACME_SKED_Wrapped"}) exitWith {};
private _old = _litter getVariable ["acme_waistParts",[]];
private _fit = [-1,[0,1] select _covered] select _stowed;
if (_fit == (_litter getVariable ["acme_waistFit",-1])) exitWith {};
{deleteVehicle _x} forEach _old;
private _parts = [];
if (_stowed) then {
    {
        private _part = createSimpleObject [_x,getPosWorld _litter];
        _part attachTo [_litter,[0,0,0]];
        _parts pushBack _part;
    } forEach ["acme_sked\sked_hoist_shell.p3d",["acme_sked\sked_waist_bare.p3d","acme_sked\sked_waist_covered.p3d"] select _covered];
    if (isNil {_litter getVariable "acme_waistDeleted"}) then {
        _litter setVariable ["acme_waistDeleted",_litter addEventHandler ["Deleted",{
            {deleteVehicle _x} forEach ((_this#0) getVariable ["acme_waistParts",[]]);
        }]];
    };
};
_litter animateSource ["hoist_sheet",[0,1] select _stowed,true];
_litter setVariable ["acme_waistFit",_fit];
_litter setVariable ["acme_waistParts",_parts];
_litter setVariable ["acme_waistStowed",_stowed,true];
