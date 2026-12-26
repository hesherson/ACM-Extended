/* The oxygen tanks in a kit that is put away while the casualty lies on a litter or in the HPMK-I (acme_sked_gear,
   fn_gearHide.sqf). The tank stays beside him and he goes on breathing from it, but the kept loadout is only a
   list: what is used meanwhile is written down on the casualty (acme_sked_gearOxygen) and taken off the tank when
   the kit goes back on, so no gas is free and none is lost.
   acme_sked_gearOxygen: one row per opened tank, [slot (3 uniform, 4 vest, 5 backpack), full class,
   units when it was put away, units left]. Public, written by his own machine only, with every unit drawn.
   Tanks packed in an EFAK kit stay packed: they are opened through their owner, who does not wear the kit.

   [unit, "list"]                          the tanks with something left: [full class, units left, slot, row or -1]
   [unit, "draw", full class, units left]  one unit out of that tank, where the unit is local. Returns whether it was
   [unit, "emptied"]                       whether one of them was used up
   [unit, "settle", loadout]               a copy of that loadout with the used units taken off */
params [["_unit",objNull,[objNull]],["_mode","list",[""]],["_what","",["",[]]],["_left",0,[0]]];
private _used = +(_unit getVariable ["acme_sked_gearOxygen",[]]);
if (_mode == "emptied") exitWith {(_used findIf {(_x select 3) < 1}) >= 0};
if (_mode == "settle") exitWith {
    private _loadout = +_what;
    {
        _x params ["_slot","_class","_was","_now"];
        private _rows = (_loadout select _slot) param [1,[]];
        // Not there any more: the kit was cleared meanwhile (evacuation), and the tank went with it.
        private _at = _rows findIf {count _x == 3 && {(_x select 0) isEqualTo _class} && {(_x select 2) == _was}};
        if (_at >= 0) then {
            private _row = _rows select _at;
            if ((_row select 1) > 1) then {_row set [1,(_row select 1) - 1];} else {_rows deleteAt _at;};
            if (_now > 0) then {_rows pushBack [_class,1,_now];} else {
                private _types = call ACME_fnc_oxygenTankTypes;
                _rows pushBack [(_types select ([_class,_types] call ACME_fnc_oxygenTankFamily)) select 1,1];
            };
        };
    } forEach _used;
    _loadout
};

private _types = call ACME_fnc_oxygenTankTypes;
private _loadout = (_unit getVariable ["acme_sked_gear",[]]) param [0,[]];
private _tanks = [];
private _open = [];
{
    private _slot = _x;
    (_loadout param [_slot,[]]) params [["_worn",""],["_rows",[]]];
    // A shell worn as a vest stays on him: its pockets are still his own.
    if (_slot != 4 || {(_worn find "ACME_HPMK_Worn") != 0}) then {
        {
            // (a magazine is [class, count, rounds])
            if (count _x == 3 && {(_x select 0) isEqualType ""} && {(_x select 2) > 0}
                && {([_x select 0,_types] call ACME_fnc_oxygenTankFamily) >= 0}) then {
                _x params ["_class","_count","_charge"];
                for "_i" from 1 to _count do {
                    private _at = _used findIf {(_x select [0,3]) isEqualTo [_slot,_class,_charge]};
                    if (_at < 0) then {_tanks pushBack [_class,_charge,_slot,-1];} else {
                        private _now = (_used select _at) select 3;
                        _used set [_at,[-1,"",0,0]];  // each written row is one tank
                        if (_now > 0) then {_tanks pushBack [_class,_now,_slot,_at];};
                    };
                };
            };
        } forEach _rows;
    };
} forEach [3,4,5];
if (_mode == "list") exitWith {_tanks};

if (_mode != "draw" || {!local _unit}) exitWith {false};
private _tank = _tanks param [_tanks findIf {(_x select 0) == _what && {(_x select 1) == _left}},[]];
if (_tank isEqualTo []) exitWith {false};
_tank params ["_class","_charge","_slot","_at"];
private _record = +(_unit getVariable ["acme_sked_gearOxygen",[]]);
if (_at < 0) then {_record pushBack [_slot,_class,_charge,_charge - 1];} else {(_record select _at) set [3,_charge - 1];};
_unit setVariable ["acme_sked_gearOxygen",_record,true];
true
