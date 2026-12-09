// One local physics rope per visible oxygen circuit. Its two helpers ride the fittings.
params ["_line", ["_cylinder", objNull], ["_inlet", objNull]];
_line params [["_rope",objNull], ["_from",objNull], ["_to",objNull], ["_length",0]];
if (!isNull _rope && {!isNull _cylinder} && {!isNull _inlet}
    && {attachedTo _from isEqualTo _cylinder} && {attachedTo _to isEqualTo _inlet}) exitWith {_line};
if (!isNull _rope) then {[_rope] call ACME_fnc_ivLineDestroy;};
{if (!isNull _x) then {deleteVehicle _x;};} forEach [_from,_to];
if (isNull _cylinder || {isNull _inlet}) exitWith {[]};
private _anchor = {
    params ["_object","_socket","_offset"];
    private _point = (_object selectionPosition [_socket,"Memory"]) vectorAdd _offset;
    private _helper = "ace_fastroping_helper" createVehicleLocal (_object modelToWorld _point);
    _helper hideObject true;
    _helper allowDamage false;
    _helper disableCollisionWith _object;
    _helper attachTo [_object,_point];
    _helper
};
_from = [_cylinder,"o2_barb",[0,0.008,0]] call _anchor;
_to = [_inlet,"o2_inlet",[0,0,0]] call _anchor;
_from disableCollisionWith _to;
_length = 6;
_rope = [_from,[0,0,0],_to,[0,0,0],_length,63,"ACME_OxygenHose"] call ACME_fnc_ivLineCreate;
if (isNull _rope) exitWith {deleteVehicle _from; deleteVehicle _to; []};
private _lineState = [_rope,_from,_to,_length];
// B431: the hose is the IV tube's kind of line (5 cm links, the same solving), and its first link at each fitting is
// rigid along the fitting, pushed on over it. Where each fitting points, in its model's own axes: the regulator's
// barb back along the cylinder, the Pocket BVM's nipple out of the inlet valve's side, the NRB mask's out of the
// valve housing to the casualty's right (measured from the models; test_b431_oxygen_hose.py holds them to that).
// The barb points at the cylinder's shoulder, 6 mm inside the cylinder's radius, so the rigid link off it leans
// 12 degrees out from the cylinder: straight on it went into the shoulder after 3 cm.
private _barbAxis = [-0.2079,-0.9781,0];
private _portAxis = [[0.9929,0.0683,-0.0976],[1,0,0]] select (_inlet isKindOf "ACME_PBVM_Bag_Visual");
private _barb = (_cylinder selectionPosition ["o2_barb","Memory"]) vectorAdd [0,0.008,0];
private _port = (_inlet selectionPosition ["o2_inlet","Memory"]) vectorDiff (_portAxis vectorMultiply 0.006);
[_rope,_cylinder,_inlet,_length,true,_barb,_port,-1,"acm_extended\models\acme_o2_tube_link.p3d",_barbAxis,_portAxis] call ACME_fnc_pinnedCord;
_lineState
