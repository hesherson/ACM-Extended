// +Y points toward the casualty's head. Measure from the loaded deck, never the handles.
params ["_litter","_kind","_object",["_shelf",false]];
private _bed = getNumber (configOf _litter >> "acmeLitterBedHeight");
private _footShift = if (_litter isKindOf "ACME_Talon_Occupied") then {0} else {-0.045};
private _bounds = 0 boundingBoxReal _object;
_bounds params ["_lo","_hi"];
private _mid = (_hi vectorAdd _lo) vectorMultiply .5;
private _floor = _bed - (_lo#2);
switch (_kind) do {
    // O2 stands valve up. The base is the negative-Y end of the cylinder model.
    case "oxygen": {[-(_mid#0),-.83+_footShift+(_mid#2),_bed-(_lo#1)]};
    // Both monitors stand edge-on, with their narrow axis across the shins.
    case "ls": {[-(_mid#1),-.635+_footShift+(_mid#0),_floor]};
    case "pro": {[-(_mid#1),-.375+_footShift+(_mid#0),_floor]};
    // Seat the pump body; its breathing hose extends well beyond the case bounds.
    case "vent": {[0,-.145+_footShift,_bed+.030]};
    case "accu": {[0,-.49+_footShift,_floor+([0,.238] select _shelf)]};
    default {[]};
}
