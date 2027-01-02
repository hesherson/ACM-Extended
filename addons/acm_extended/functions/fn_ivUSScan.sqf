/* A transverse plane in the IV canvas. Only sites on the current face can score. */
params ["_u","_v"];
private _bp = toLower (uiNamespace getVariable ["ACME_IV_BodyPart",""]);
private _view = uiNamespace getVariable ["ACME_IV_View",""];
private _patient = uiNamespace getVariable ["ACME_IV_Patient",objNull];
if (isNull _patient || {_view == ""} || {_v < 0} || {_v > 1}) exitWith {[]};
private _neck = _bp == "ej";
private _site = "";
private _bounds = [_bp,_view,_v] call ACME_fnc_ivLimbBounds;
if (_neck) then {
    if (count _bounds == 2 && {_u >= _bounds select 0} && {_u <= _bounds select 1}) then {_site = ["right","left"] select (_u >= 0.5);};
} else {
    _site = [_u,_v] call ACME_fnc_ivSiteAtPoint;
};
if (_site == "") exitWith {[]};
private _data = [_bp,_site] call ACME_fnc_ivSiteData;
if (count _data < 7 || {(_data select 0) != _view}) exitWith {[]};
_data params ["","","","","_baseU","_baseV","_label"];
private _arm = _bp in ["leftarm","rightarm"];
private _region = if (_neck) then {2} else {[1,0] select _arm};
private _index = if (_neck) then {6} else {
    ([3,0] select _arm) + (["upper","middle","lower"] find _site)
};
private _left = _bp in ["leftarm","leftleg"] || {_neck && {_site == "left"}};
private _sign = [-1,1] select _left;
private _span = [0.092,0.104] select _neck;
private _along = _v - _baseV;
private _heading = 0;
private _axis = _baseU;
if (_neck) then {
    _heading = _sign * 8;
    _axis = _baseU + _along * tan _heading;
} else {
    // Deep landmarks and the probe follow the limb. Superficial IV sites
    // already have patient coordinates from the palpation model below.
    private _origin = [_bp,_view,_baseV] call ACME_fnc_ivLimbBounds;
    private _before = [_bp,_view,_v-0.032] call ACME_fnc_ivLimbBounds;
    private _after = [_bp,_view,_v+0.032] call ACME_fnc_ivLimbBounds;
    if (count _origin == 2 && {count _bounds == 2}) then {
        private _ratio = (_baseU-(_origin select 0)) / (((_origin select 1)-(_origin select 0)) max 0.001);
        _axis = (_bounds select 0) + _ratio * ((_bounds select 1)-(_bounds select 0));
        if (count _before == 2 && {count _after == 2}) then {
            private _dx = ((_after select 0)+(_after select 1)-(_before select 0)-(_before select 1))/2;
            _heading = (atan (_dx/0.064)) max -29 min 29;
        };
    };
};
private _center = 0.5 + (_axis-_u)/_span;
private _patency = ([_patient,_bp,uiNamespace getVariable ["ACME_IV_Gauge",16],_site] call ACME_fnc_ivSiteDifficulty) select 0;
([_patient,_patency,_bp,_site] call ACME_fnc_ivUSPerfusion) params ["_deficit","_arrest","_bpm",["_phase",-1],["_class",0]];
([_index,_center,_sign,_along,_deficit,_arrest] call ACME_fnc_ivUSAnatomy) params ["_other","_landmarks","_depth","_baseY"];
private _catalog = [_bp,_site] call ACME_fnc_ivVeinCatalog;
private _caliber = _catalog getOrDefault ["caliber",0.7];
private _candidates = if (_neck) then {
    [[_baseU,_baseV,0.085,1,_label]]
} else {
    [_patient,_bp,_site,_baseU,_baseV] call ACME_fnc_ivVeinSet
};
private _veins = [];
{
    _x params ["_vu","_vv","_half","_quality","_name"];
    private _cx = if (_neck) then {_center} else {0.5 + (_vu-_u)/_span};
    private _dy = switch (_name) do {
        case "Median Cubital": {-0.018};
        case "Basilic": {0.036};
        case "Median Basilic": {0.007};
        case "Median Cephalic": {-0.024};
        default {0};
    };
    private _cy = _baseY + _dy + 0.014 * sin (1350 * _along);
    private _rx = ((0.036 + 0.056 * _caliber) * sqrt _quality) max 0.032 min 0.105;
    if (_neck) then {_rx = 0.071;};
    // Use the same finite strip as ivVeinNearest. A tapered extension past
    // its end would look like another patent vein without a playable target.
    if (abs (_v-_vv) <= _half && {_cx+_rx >= 0} && {_cx-_rx <= 1}
        && {_neck || {_vu >= (_bounds select 0) && {_vu <= (_bounds select 1)}}}) then {
        _veins pushBack [_cx,_cy,_rx,0.81*_rx,0,round (100000*_vu)];
    };
} forEach _candidates;
// On the ordinary neck view the deeper IJ is a second *peripheral*
// target. Use its existing anatomical projection only once. Wall dynamics
// are applied with the EJ and the needle scores the same live section.
if (_index == 6 && {_v >= 0.444} && {_v <= 0.575}) then {
    private _ij = _other findIf {(_x select 4) == 9};
    if (_ij >= 0) then {
        private _context = _other deleteAt _ij;
        _veins pushBack [_context select 0,_context select 1,0.135,0.109,0,[70001,70002] select _left,7];
    };
};
[_site,_span,_veins,_other,_region,_bpm,_label,_deficit,_arrest,_landmarks,_index,[0,1] select _left,_phase,_depth,_class,_heading]
