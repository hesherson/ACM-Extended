// Block H: ACE menus of a casualty and his litter: SKED, Talon, wheeled carrier, and in vehicles.
disableSerialization;
// The parts of this block. Each one is taken off the list when it is done; what is left at a time-out is logged as SKIP.
MNU_todo = ["open litters beside a casualty", "in the SKED", "on the Talon and on the wheeled carrier", "on the Talon, awake", "empty vehicles", "casualty in a seat of the truck", "litter on the floor of a vehicle", "menus of block H"];
{[_x] call MNU_give} forEach [["ACME_SKED_Item", 1], ["ACME_HPMK", 3], ["ACE_tourniquet", 4], ["ACE_fieldDressing", 6], ["ACME_AED", 1], ["ACME_Stethoscope", 1], ["ACME_IGel", 2]];
MNU_litter = {_this getVariable ["acme_sked_litter", objNull]};
// Load a casualty the way "Load Casualty" on the litter does it.
MNU_loadLitter = {
    params ["_pat", "_open", "_full"];
    [_pat, 1.2] call MNU_side; sleep 0.5;
    MNU_ctx = "load into " + typeOf _open;
    [player, _open, _pat] call acme_sked_fnc_strapNearest;
    private _ok = [{typeOf (_pat call MNU_litter) == _full}, 30] call MNU_wait;
    sleep 4;
    _ok
};
private _a = ["down"] call MNU_mk;      // SKED
private _b = ["down"] call MNU_mk;      // Talon, then the carrier
private _c = ["down"] call MNU_mk;      // Talon, then a vehicle's floor
private _d = ["down"] call MNU_mk;      // seat of a vehicle
private _awake = ["down"] call MNU_mk;  // Talon, awake
private _mkOpen = {
    params ["_cls", "_pat", "_off"];
    createVehicle [_cls, (getPosATL _pat) vectorAdd [0, _off, 0], [], 0, "CAN_COLLIDE"]
};
private _sked = ["ACME_SKED_Open", _a, 2.4] call _mkOpen;
private _t1 = ["ACME_Talon_Open", _b, 1.4] call _mkOpen;
private _t2 = ["ACME_Talon_Open", _c, 1.4] call _mkOpen;
private _t3 = ["ACME_Talon_Open", _awake, 1.4] call _mkOpen;
// A new casualty needs about 11 s to lie still before a litter takes him. The open litters are looked at in that time.
sleep 2;
{
    _x params ["_o", "_label"];
    [_o, 1.4] call MNU_side; sleep 0.4;
    [_label, _o, false, true] call MNU_tree;
} forEach [[_sked, "SKED open, beside a casualty"], [_t1, "Talon open, beside a casualty"]];
sleep 8;
MNU_todo deleteAt 0;

private _look = {
    // The casualty's own menu, his litter's menu and the player's menu, from beside him.
    params ["_pat", "_label"];
    private _lit = _pat call MNU_litter;
    [_pat, 1.2] call MNU_side; sleep 0.4;
    [_label + ": casualty", _pat, false, true] call MNU_tree;
    if (!isNull _lit) then {[_label + ": litter", _lit, false, true] call MNU_tree};
    [_label + ": self menu beside it", player, true] call MNU_tree;
};
if ([_a, _sked, "ACME_SKED_Wrapped"] call MNU_loadLitter) then {
    [_a, "in the SKED"] call _look;
} else {["in the SKED", "the casualty was not loaded in 30 s"] call MNU_skip};
MNU_todo deleteAt 0;
if ([_b, _t1, "ACME_Talon_Occupied"] call MNU_loadLitter) then {
    [_b, "on the Talon"] call _look;
    // On the wheeled carrier.
    private _occ = _b call MNU_litter;
    private _cart = createVehicle ["ACME_WheeledLitterCarrier", (getPosATL _occ) vectorAdd [2.4, 0, 0], [], 0, "CAN_COLLIDE"];
    _cart setDir getDir _occ;
    sleep 1.5;
    [_cart, 1.3] call MNU_side; sleep 0.4;
    ["wheeled carrier, empty", _cart, false, true] call MNU_tree;
    player setPosATL ((getPosATL _occ) vectorAdd [0.9, -1.4, 0]); player setDir 45; sleep 0.5;
    MNU_ctx = "Talon onto the carrier";
    private _can = [{[player, "cartMount", _cart] call acme_sked_fnc_carrierCan}, 30] call MNU_wait;
    [player, "cartMount", _cart] call acme_sked_fnc_request;
    // (the Talon hangs on a seat point of the carrier; the mod's own function looks through it)
    if ([{typeOf ([_b call MNU_litter] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"}, 15] call MNU_wait) then {
        sleep 4;
        [_b, "on the wheeled carrier"] call _look;
        [_cart, 1.3] call MNU_side; sleep 0.4;
        ["wheeled carrier with a casualty", _cart, false, true] call MNU_tree;
    } else {["on the wheeled carrier", format ["the Talon did not go on in 15 s; offered: %1", _can]] call MNU_skip};
} else {["on the Talon", "the casualty was not loaded in 30 s"] call MNU_skip};
MNU_todo deleteAt 0;
if ([_awake, _t3, "ACME_Talon_Occupied"] call MNU_loadLitter) then {
    [_awake] call MNU_rouse;
    sleep 3;
    [_awake, "on the Talon, awake"] call _look;
} else {["on the Talon, awake", "the casualty was not loaded in 30 s"] call MNU_skip};
MNU_todo deleteAt 0;

// Vehicles: every kind the mod adds entries to, empty and with a casualty.
private _spot = [3960, 3930, 0];
private _truck = createVehicle ["B_Truck_01_medical_F", _spot vectorAdd [0, 25, 0], [], 0, "NONE"];
sleep 2;
{
    private _v = createVehicle [_x, _spot vectorAdd [0, -25, 0], [], 0, "NONE"];
    if (isNull _v) then {["vehicle " + _x, "the game did not create it"] call MNU_skip; continue};
    [_v, 3] call MNU_side; sleep 0.4;
    ["vehicle " + _x + ", empty", _v] call MNU_tree;
    deleteVehicle _v; sleep 0.1;
} forEach ["B_MRAP_01_F", "B_APC_Tracked_01_CRV_F", "B_Quadbike_01_F", "C_Van_01_transport_F", "B_T_VTOL_01_infantry_F", "B_Boat_Transport_01_F", "C_Plane_Civil_01_F", "B_Heli_Transport_01_F"];
MNU_todo deleteAt 0;
// A casualty in a seat.
MNU_ctx = "casualty into a seat";
_d setPosATL ((getPosATL _truck) vectorAdd [3, 0, 0]);
[_d] call MNU_side; sleep 0.4;
[{_this call ace_medical_treatment_fnc_loadUnit}, [player, _d, _truck]] call MNU_un;
if ([{vehicle _d == _truck}, 6] call MNU_wait) then {
    [_truck, 3] call MNU_side; sleep 0.5;
    ["truck with a casualty in a seat", _truck, false, true] call MNU_tree;
    ["casualty in a seat of the truck", _d] call MNU_tree;
    player moveInCargo _truck;
    if ([{vehicle player == _truck}, 4] call MNU_wait) then {
        sleep 0.5;
        ["the player rides in the truck: its own menu", _truck, true, true] call MNU_tree;
        ["the player rides in the truck: self menu", player, true] call MNU_tree;
        ["the player rides in the truck: casualty beside him", _d, false, true] call MNU_tree;
        moveOut player; sleep 1;
    } else {["the player rides in the truck", "no seat"] call MNU_skip};
} else {["truck with a casualty in a seat", "the casualty was not loaded in 6 s"] call MNU_skip};
MNU_todo deleteAt 0;
// A litter on the floor of a vehicle. The mod does this only in the vehicle classes named in one variable: the Hatchet
// H-60, which needs its own mod. description.ext adds two vanilla vehicles with a cargo bay, so it runs without that mod.
private _floor = objNull;
if ([_c, _t2, "ACME_Talon_Occupied"] call MNU_loadLitter) then {
    private _lit = _c call MNU_litter;
    "the litter goes into the vehicle by the server's own step; a player picks the place with the mouse, which a test can not do" call MNU_info;
    MNU_ctx = "litter into a vehicle";
    {
        if (!isNull _floor || {!isClass (configFile >> "CfgVehicles" >> _x)}) then {continue};
        private _v = createVehicle [_x, _spot vectorAdd [-40, 0, 0], [], 0, "NONE"];
        _v allowDamage false;
        sleep 2.5;
        private _place = [_v, _lit] call acme_sked_fnc_vehicleLitterSpot;
        (format ["place for a litter in %1: %2", _x, _place]) call MNU_info;
        if (_place isEqualTo []) then {deleteVehicle _v; sleep 0.2} else {_floor = _v};
    } forEach ["vtx_MH60M", "B_T_VTOL_01_vehicle_F", "B_Truck_01_flatbed_F"];
    if (!isNull _floor) then {[player, _lit, _floor, true] call acme_sked_fnc_srvVehicleLitter};
    if ([{!isNull ((_c call MNU_litter) getVariable ["acme_sked_inVehicle", objNull])}, 8] call MNU_wait) then {
        sleep 3;
        [_floor, 4] call MNU_side; sleep 0.5;
        ["vehicle with a litter on the floor", _floor, false, true] call MNU_tree;
        ["casualty on the vehicle's floor", _c] call MNU_tree;
        ["litter on the vehicle's floor", _c call MNU_litter] call MNU_tree;
        player moveInCargo _floor;
        if !([{vehicle player == _floor}, 2] call MNU_wait) then {player moveInAny _floor};   // no seat for a passenger
        if ([{vehicle player == _floor}, 4] call MNU_wait) then {
            sleep 0.5;
            ["the player rides with the litter: the vehicle's own menu", _floor, true, true] call MNU_tree;
            ["the player rides with the litter: casualty", _c, false, true] call MNU_tree;
            moveOut player; sleep 1;
        } else {["the player rides with the litter", "no seat"] call MNU_skip};
    } else {["vehicle with a litter on the floor", format ["the litter found no place in a vehicle; vehicle: %1", typeOf _floor]] call MNU_skip};
} else {["vehicle with a litter on the floor", "the casualty was not loaded in 30 s"] call MNU_skip};
MNU_todo deleteAt 0;
["menus of block H"] call MNU_treeSum;
MNU_todo deleteAt 0;
{deleteVehicle _x} forEach [_floor, _truck];
