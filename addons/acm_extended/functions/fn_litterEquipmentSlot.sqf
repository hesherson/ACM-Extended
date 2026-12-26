// +Y points toward the casualty's head. Measure from the loaded deck, never the handles.
params ["_litter","_kind","_object",["_shelf",false]];
private _bed = getNumber (configOf _litter >> "acmeLitterBedHeight");
private _footShift = if (_litter isKindOf "ACME_Talon_Occupied") then {0} else {-0.045};
private _bounds = 0 boundingBoxReal _object;
_bounds params ["_lo","_hi"];
private _mid = (_hi vectorAdd _lo) vectorMultiply .5;
private _floor = _bed - (_lo#2);
// B443: over a casualty wrapped in the HPMK (ACME_hpmk_state "wrapped" or "exposed") a monitor, or the suction off its
// shelf, stands on the blanket and not in it (it stood half its height into the blanket, mavis 2026-12-13). The
// blanket's top over the deck along the litter, every 5 cm from 1.05 m toward the feet, the highest of the four worn
// models within 10 cm of the middle (tools/fit_hpmk_worn.py previews; measured offline, B443).
if ((_kind in ["pro","ls"] || {_kind == "accu" && {!_shelf}}) && {
    private _patient = _litter getVariable ["acme_sked_patient", objNull];
    !isNull _patient && {(_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]}
}) then {
    private _top = [0.000, 0.091, 0.119, 0.306, 0.353, 0.360, 0.318, 0.241, 0.197, 0.175, 0.182, 0.189, 0.198, 0.198, 0.209, 0.213, 0.214, 0.217, 0.235, 0.236, 0.245, 0.245, 0.242, 0.233, 0.235, 0.235];
    // (its middle, along the casualty as he lies: the foot shift below moves the slot with him; it stands edge-on, its
    // own x along the litter, fn_equipmentTick.sqf)
    private _y = switch (_kind) do {case "ls": {-.635}; case "pro": {-.375}; default {-.49}};
    private _half = ((_hi#0) - (_lo#0)) / 2;
    private _high = 0;
    private _i0 = (floor (((_y - _half) + 1.05) / .05)) max 0;
    private _i1 = (ceil (((_y + _half) + 1.05) / .05)) min ((count _top) - 1);
    for "_i" from _i0 to _i1 do {
        _high = _high max (_top select _i);
    };
    // (a centimetre clear of its highest crease)
    _floor = _floor max (_bed + _high + .01 - (_lo#2));
};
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
