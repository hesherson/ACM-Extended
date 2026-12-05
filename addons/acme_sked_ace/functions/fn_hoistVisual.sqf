params ["_litter","_pose"];
if (_pose == (_litter getVariable ["acme_hoistVisual",""])) exitWith {};
private _path = switch (_pose) do {
    case "loaded": {""}; // the airborne mesh is already attached to the rescue hook
    case "held";
    case "linked": {"acme_sked\sked_sling_roots.p3d"};
    default {["acme_sked\sked_slings_staged_bare.p3d","acme_sked\sked_slings_staged_covered.p3d"] select ((_litter getVariable ["acme_waistFit",0]) == 1)};
};
private _parts = [];
if (_path != "") then {
    private _part = createSimpleObject [_path,getPosWorld _litter];
    _part attachTo [_litter,[0,0,0]];
    _parts pushBack _part;
};
{deleteVehicle _x} forEach (_litter getVariable ["acme_hoistParts",[]]);
_litter setVariable ["acme_hoistParts",_parts];
_litter setVariable ["acme_hoistVisual",_pose,true];
