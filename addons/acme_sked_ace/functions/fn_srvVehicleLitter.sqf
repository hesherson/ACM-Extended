/*
 * Server: a litter with its casualty goes onto the cabin floor of a vehicle, or comes out of it.
 * In: it hangs on the vehicle at a free place with room for it (fn_vehicleLitterSpot.sqf), handles in. The
 * casualty stays strapped in it; he hangs on the vehicle too (fn_reattach.sqf attaches him to what his litter
 * hangs on).
 * Out: it is set down beside the vehicle, on the side of the rescuer who takes it out: on the ground, or on what the
 * vehicle stands on (a ship's deck, a pier, a roof; v1.4.1.2: it went onto the ground or the sea bed below that). Not
 * where another litter lies already, and not over an edge: then farther out, then on the other side, else not at all.
 * Arguments: 0: rescuer (may be null when the vehicle is lost), 1: litter, 2: vehicle, 3: in <BOOL>, 4: any litter
 * (B445: a SKED off the rescue hoist, fn_hoistCabin.sqf; fn_vehicleLitterSpot.sqf) <BOOL> (default: false).
 * Returns: whether it was done <BOOL> (B451: a medic who asked for it hears of a refusal, fn_request.sqf).
 */
params ["_actor", "_litter", "_vehicle", "_in", ["_any", false]];
if (!isServer || {isNull _litter}) exitWith {false};
private _patient = _litter getVariable ["acme_sked_patient", objNull];
private _seatEquipment = {
    {if (!isNull _x) then {[_x,_litter,[0,0,0]] call acme_sked_fnc_attachInLitterFrame}}
        forEach (_litter getVariable ["acme_strap_arcs",[]]);
    if (!isNull (_litter getVariable ["acme_talon_pole",objNull])) then {
        [_litter,"transport"] call acme_sked_fnc_talonPole;
    };
};
if (_in) exitWith {
    if (!isNull (_litter getVariable ["acme_sked_inVehicle", objNull]) || {!isNull attachedTo _litter}) exitWith {false};
    private _spot = [_vehicle, _litter, _any] call acme_sked_fnc_vehicleLitterSpot;
    if (_spot isEqualTo []) exitWith {false};
    [_litter, "vehicle"] call acme_sked_fnc_moveStart;
    _spot params ["_index", "_offset", "_heading"];
    private _held = +(_vehicle getVariable ["acme_sked_litters", []]);
    while {count _held <= _index} do {_held pushBack objNull;};
    _held set [_index, _litter];
    _vehicle setVariable ["acme_sked_litters", _held, true];
    _litter setVariable ["acme_sked_vehicleFrame", [_offset, _heading], true];
    _litter setVariable ["acme_sked_inVehicle", _vehicle, true];
    acme_sked_vehicleLitters pushBackUnique _litter;
    _litter animateSource ["handles", 1, 3];
    _litter attachTo [_vehicle, _offset];
    // (how an attached thing is turned is set where it is local)
    ["acme_sked_turnAttached", [_litter, [sin _heading, cos _heading, 0], [0, 0, 1]], _litter] call CBA_fnc_targetEvent;
    call _seatEquipment;
    ["in vehicle", _litter, _actor, [typeOf _vehicle, _index, _offset]] call acme_sked_fnc_traceTransport;
    if (!isNull _patient) then {
        [{[_this select 0, "reattach", _this] call acme_sked_fnc_sendLocal}, [_patient, _litter], 0.4] call CBA_fnc_waitAndExecute;
    };
    true
};
_vehicle = _litter getVariable ["acme_sked_inVehicle", objNull];
// where it is set down: beside the vehicle, on the rescuer's side (to the left when nobody takes it out)
private _at = getPosATL _litter;
private _dir = getDir _litter;
private _support = [];
private _full = false;
if (!isNull _vehicle) then {
    private _side = if (isNull _actor) then {-1} else {[-1, 1] select (((_vehicle worldToModel (ASLToAGL getPosASL _actor)) select 0) > 0)};
    private _own = _vehicle worldToModel (ASLToAGL getPosASL _litter);
    private _out = missionNamespace getVariable ["acme_sked_vehicleLitterOut", 2.9];
    // what the vehicle stands on: a SKED held at the door can hang lower than that, and a litter does not go over its edge
    private _base = getPosASL _vehicle;
    private _floor = ([_base, (_base select 2) + 0.5, _vehicle, _actor] call acme_sked_fnc_dragSupport) select 0;
    private _top = ((getPosASL _litter) select 2) max (_floor + 0.5);
    private _others = (nearestObjects [_vehicle, ["ACME_SKED_Base", "ACME_WheeledLitterCarrier"], 12]) select {
        _x isNotEqualTo _litter && {(_x getVariable ["acme_sked_inVehicle", objNull]) isNotEqualTo _vehicle}
    };
    private _places = [];
    {
        private _way = _x;
        {_places pushBack (_vehicle modelToWorld [_way * (_out + _x), _own select 1, 0]);} forEach [0, 1.1, 2.2];
    } forEach [_side, -_side];
    private _fits = _places findIf {
        private _place = _x;
        _support = [_place, _top, _litter, _actor] call acme_sked_fnc_dragSupport;
        // (free: no litter or carrier within its width and length, as that one is turned, measured along the vehicle)
        (_support select 0) > _floor - 1 && {(_others findIf {
            private _off = (_vehicle worldToModel (ASLToAGL getPosASL _x)) vectorDiff (_vehicle worldToModel _place);
            private _turn = (getDir _x) - (getDir _vehicle);
            abs (_off select 0) < 0.35 + 0.35 * abs cos _turn + 1.2 * abs sin _turn
                && {abs (_off select 1) < 1.2 + 1.2 * abs cos _turn + 0.35 * abs sin _turn}
        }) < 0}
    };
    _full = _fits < 0 && {!isNull _actor};
    _at = _places select (_fits max 0);
    if (_fits < 0) then {_support = [_at, _top, _litter, _actor] call acme_sked_fnc_dragSupport;};
    _dir = getDir _vehicle;
};
if (_full) exitWith {
    ["ace_common_displayTextStructured", ["No room to put the litter down here.", 3], _actor] call CBA_fnc_targetEvent;
    false
};
if (!isNull _vehicle) then {
    private _held = +(_vehicle getVariable ["acme_sked_litters", []]);
    {if (_x isEqualTo _litter) then {_held set [_forEachIndex, objNull];};} forEach _held;
    _vehicle setVariable ["acme_sked_litters", _held, true];
};
// (asked while it still hangs on the vehicle: what it hangs on does not count as ground)
if (_support isEqualTo []) then {_support = [_at, (getPosASL _litter) select 2, _litter, _actor] call acme_sked_fnc_dragSupport;};
_support params ["_ground", "_up"];
_litter setVariable ["acme_sked_inVehicle", nil, true];
_litter setVariable ["acme_sked_vehicleFrame", nil, true];
acme_sked_vehicleLitters = acme_sked_vehicleLitters - [_litter];
detach _litter;
if (_ground > (getTerrainHeightASL [_at select 0, _at select 1]) + 0.05) then {
    // on a deck: it lies as the deck does (ACE's fixPosition looks for the terrain under it), 2 cm over it until it settles
    private _flat = [sin _dir, cos _dir, 0];
    private _ahead = vectorNormalized (_flat vectorDiff (_up vectorMultiply (_flat vectorDotProduct _up)));
    private _high = 0.02 + vectorMagnitude ((getPosWorld _litter) vectorDiff (getPosASL _litter));
    ["acme_drag_setDown", [_litter, [_at select 0, _at select 1, _ground] vectorAdd (_up vectorMultiply _high), _ahead, _up], _litter] call CBA_fnc_targetEvent;
} else {
    _litter setPosATL [_at select 0, _at select 1, 0];
    ["ace_common_setDir", [_litter, _dir], _litter] call CBA_fnc_targetEvent;
    ["ace_common_fixPosition", _litter, _litter] call CBA_fnc_targetEvent;
};
_litter animateSource ["handles", 0, 3];
call _seatEquipment;
["out of vehicle", _litter, _actor, [typeOf _vehicle, getPosATL _litter]] call acme_sked_fnc_traceTransport;
if (!isNull _patient) then {
    [{[_this select 0, "reattach", _this] call acme_sked_fnc_sendLocal}, [_patient, _litter], 0.4] call CBA_fnc_waitAndExecute;
};
true
