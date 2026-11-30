params ["_display"];
private _context = (call ACME_fnc_controlledProvider) getVariable ["ACME_hang_TuneContext", []];
if (_context isEqualTo []) exitWith {};
_context params ["_vol", "_bone", "_offsetKey", "_defaultOffset"];
private _off = missionNamespace getVariable [format ["ACME_hang_handOffset_%1", _vol], ACME_hang_handOffset];
private _rot = ACME_hang_bagEuler;
private _lineEnd = missionNamespace getVariable [_offsetKey, _defaultOffset];

{
    _x params ["_idc","_min","_max","_val","_step","_page"];
    private _c = _display displayCtrl _idc;
    _c sliderSetRange [_min,_max];
    _c sliderSetSpeed [_step,_page];
    _c sliderSetPosition _val;
} forEach [
    [87101,-500,500,(_off#0)*100,1,25],
    [87102,-500,500,(_off#1)*100,1,25],
    [87103,-500,500,(_off#2)*100,1,25],
    [87104,-360,360,_rot#0,1,15],
    [87105,-360,360,_rot#1,1,15],
    [87106,-360,360,_rot#2,1,15],
    [87107,-500,500,(_lineEnd#0)*100,1,25],
    [87108,-500,500,(_lineEnd#1)*100,1,25],
    [87109,-500,500,(_lineEnd#2)*100,1,25]
];
[] call ACME_fnc_hangBagTuneUpdate;
