/* Which portable oxygen tank a unit's next breath is drawn from: "M9", "D", or "" when he carries no charged tank.
   [unit] call ACME_fnc_oxygenTankCarried

   Every consumer (BVM, NRB, ventilator, through ACM_breathing_fnc_useOxygenTankReserve) draws by this one rule, so
   the answer here is the tank that will really be debited:
   - the loose charged tank with the LEAST charge left goes first, so a started tank is finished before a full
     one is opened;
   - on equal charge the M9 goes before the D (the row order of ACME_fnc_oxygenTankTypes), then uniform before
     vest before backpack;
   - with no loose charged tank, a tank packed in an Enhanced First Aid Kits kit counts, M9 first. A packed tank's
     charge is not exposed, so the least-charge rule cannot be applied inside kits.
   A kit that is put away while he lies on a litter or in the HPMK-I counts as carried (ACME_fnc_oxygenStored):
   the tanks lie beside him.
   It only reads container contents (magazinesAmmoCargo of uniform, vest and backpack), which every machine sees
   for any unit, so it answers the same for a unit that is not local.

   [unit, true] returns the detail the drawing code needs: [short name, full class, empty class,
   container index (0 uniform, 1 vest, 2 backpack, 3 a bottle handed to him, 4 in the kit that is put away,
   -1 packed in a kit), charge left (-1 when packed),
   litres when full, units when full], or [] when none. */
params [["_unit", objNull, [objNull]], ["_detail", false, [false]]];
private _none = ["", []] select _detail;
if (isNull _unit) exitWith {_none};

private _types = call ACME_fnc_oxygenTankTypes;
// [charge left, row in _types, container index]
private _best = [];
private _worn = [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
private _held = _unit getVariable ["ACME_nrb_handBottle",objNull];
private _hand = !isNull _held && {_unit getVariable ["ACME_nrb_on",false]};
if (_hand) then {_worn = [objNull,objNull,objNull,_held];};
private _cargos = _worn apply {magazinesAmmoCargo _x};
if (!_hand && {(_unit getVariable ["acme_sked_gear",[]]) isNotEqualTo []}) then {
    _cargos append [[],[_unit,"list"] call ACME_fnc_oxygenStored];
};
{
    private _containerIndex = _forEachIndex;
    // A missing container (no vest, no backpack) reads as empty cargo.
    {
        _x params ["_class", "_charge"];
        if (_charge > 0) then {
            private _row = [_class, _types] call ACME_fnc_oxygenTankFamily;
            if (_row >= 0 && {
                count _best == 0
                || {_charge < (_best select 0)}
                || {_charge == (_best select 0) && {_row < (_best select 1)}}
            }) then {
                _best = [_charge, _row, _containerIndex, _class];
            };
        };
    } forEach _x;
} forEach _cargos;

if (!_hand && {count _best == 0} && {!isNil "efak_medical_fnc_drawCharge"}) then {
    private _row = _types findIf {([_unit, _x select 0] call ACME_fnc_itemCount) > 0};
    if (_row >= 0) then {_best = [-1, _row, -1];};
};
if (count _best == 0) exitWith {_none};

_best params ["_charge", "_row", "_containerIndex"];
(_types select _row) params ["_full", "_empty", "_units", "_litres", "_short"];
if (_detail) exitWith {[_short, _best param [3, _full], _empty, _containerIndex, _charge, _litres, _units]};
_short
