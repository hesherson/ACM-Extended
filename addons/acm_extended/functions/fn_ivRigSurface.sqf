// Cast against hard, stationary geometry. Repeated on the server before committing each anchor.
params ["_from","_to","_actor"];
private _hits = lineIntersectsSurfaces [_from,_to,_actor,objNull,true,1,"GEOM","NONE",true];
// Some camo canopies have a fire/view mesh above their solid poles.
private _canopy = lineIntersectsSurfaces [_from,_to,_actor,objNull,true,1,"FIRE","VIEW",true];
if (_canopy isNotEqualTo [] && {((_canopy#0)#2) isKindOf "CamoNet_base_F"}
    && {_hits isEqualTo [] || {_from vectorDistance ((_canopy#0)#0) < (_from vectorDistance ((_hits#0)#0))}}) then {_hits = _canopy};
if (_hits isEqualTo []) exitWith {[]};
(_hits select 0) params ["_pos","_normal","_object","_parent"];
if (isNull _object) then {_object = _parent;};
if (isNull _object) exitWith {
    private _type = toLowerANSI surfaceType (ASLToAGL _pos);
    if ((["rock","concrete","asphalt","pavement"] findIf {_type find _x >= 0}) >= 0) then {[_pos,_normal,objNull]} else {[]}
};
if (_object isKindOf "AllVehicles" || {_object isKindOf "ACME_IVCarabiner"} || {!isNull attachedTo _object}) exitWith {[]};
private _model = toLowerANSI ((getModelInfo _object) param [1,""]);
if ((["plant","tree","bush","clutter","grass"] findIf {_model find _x >= 0}) >= 0) exitWith {[]};
if (simulationEnabled _object && {toLowerANSI getText (configOf _object >> "simulation") in ["thingx","thing","ropesegment","rope"]}) exitWith {[]};
[_pos,vectorNormalized _normal,_object]
