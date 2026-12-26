// The stock offsets locate the centre of a 500 mL bag. Seat the hanger
// at the same height for every size, with the fittings facing outwards.
params ["_stand","_bag","_model","_slot"];
private _hook = +(ACME_ivStand_hooks#_slot);
private _height = getNumber (configFile >> "CfgVehicles" >> _model >> "ACME_hangerHeight");
_hook set [2,(_hook#2) + .122698 - _height];
private _seats = getArray (configOf _stand >> "ACME_hookSeats");
if (count _seats > _slot) then {_hook = (_seats#_slot) vectorDiff [0,0,_height]};
if (getNumber (configOf _stand >> "ACME_litterStand") == 1) then {_bag setVariable ["ACME_litterLine",true]};
_bag attachTo [_stand,_hook];
ACME_ivStand_bagVectors params ["_dir","_up"];
_bag setVectorDirAndUp [_dir vectorMultiply ([-1,1] select _slot),_up];
_bag setVariable ["ACME_ivPoleSlot",_slot];
// B452: a pole that was set down has its simulation off, and the engine places what hangs on a thing only while that
// thing is simulated: the bag kept the pole's own up, upside down, until somebody moved the pole. Setting its scale
// (to 1, so nothing changes) makes the engine place it from its attach values at once, and what is fixed to it after
// that or hangs on it already. The pole is not touched: with its physics on for one frame, a pole whose foot stands in
// a table or a wall is thrown 0.9 m, and a bag does not come back with a pole that is set back (both measured,
// tools/qa/missions/sp/b452.VR/pole.sqf). This machine's own picture: nothing is sent.
_bag setObjectScale 1;

if !(_bag getVariable ["ACME_litterLine",false]) exitWith {};
_bag setVariable ["ACME_ivPoleHead",_stand];
// Resolve the published cabin station locally, including late joiners and
// replacement hardware. Re-seat only on a mount or hardware change.
private _sync = {
    params ["_args","_id"];
    _args params ["_bag","_stand","_hook","_dir","_up","_last"];
    if (isNull _bag || {isNull _stand}) exitWith {
        if (_id >= 0) then {[_id] call CBA_fnc_removePerFrameHandler};
        // (a staged bag is this machine's own picture: with its pole deleted it would hang in the air)
        if (!isNull _bag && {(_bag getVariable ["ACME_stageAppearance",[]]) isNotEqualTo []}) then {
            {private _part = _bag getVariable [_x,objNull]; if (!isNull _part) then {deleteVehicle _part};}
                forEach ["ACME_ivInlineTail","ACME_ivStagedCoil","ACME_dripChamber","ACME_ivLumen"];
            deleteVehicle _bag;
        };
    };
    private _mount = _stand getVariable ["acme_talon_mount",[]];
    if (_mount isEqualTo []) exitWith {};
    _mount params ["_frame","_seat"];
    if (isNull _frame) exitWith {};
    private _vehicle = _frame getVariable ["acme_sked_inVehicle",objNull];
    private _station = _frame getVariable ["acme_sked_vehicleFrame",[]];
    private _tail = _bag getVariable ["ACME_ivInlineTail",objNull];
    private _coil = _bag getVariable ["ACME_ivStagedCoil",objNull];
    private _chamber = _bag getVariable ["ACME_dripChamber",objNull];
    private _lumen = _bag getVariable ["ACME_ivLumen",objNull];
    private _key = [_mount,_vehicle,_station,_tail,_coil,_chamber,_lumen];
    if (_key isEqualTo _last) exitWith {};
    _args set [5,_key];
    // Use the same parent as the hook on the litter, carrier and aircraft.
    private _base = _seat vectorAdd _hook;
    [_bag,_frame,_base,_dir,_up] call acme_sked_fnc_attachInLitterFrame;
    private _right = _dir vectorCrossProduct _up;
    private _port = _bag getVariable ["ACME_ivTailSeat",_bag selectionPosition ["iv_port","Memory"]];
    {
        _x params ["_part","_off"];
        if (isNull _part) then {continue};
        private _p = _base vectorAdd (_right vectorMultiply (_off#0)) vectorAdd (_dir vectorMultiply (_off#1)) vectorAdd (_up vectorMultiply (_off#2));
        [_part,_frame,_p,_dir,_up] call acme_sked_fnc_attachInLitterFrame;
    } forEach [[_tail,_port],[_chamber,_bag getVariable ["ACME_ivChamberSeat",_port]],[_lumen,_port],[_coil,[0,0,0]]];
};
private _args = [_bag,_stand,_hook,_dir vectorMultiply ([-1,1] select _slot),_up,[]];
[_args,-1] call _sync;
[_sync,.1,_args] call CBA_fnc_addPerFrameHandler;
