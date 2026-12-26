/* Read actual loose reserve units of every portable tank (M9 and D, ACME_fnc_oxygenTankTypes); packed EFAK
   cylinders retain their native charge API. No inventory mutation.
   Return [available, units, litres]; units and litres are -1 when only a packed charge exists (not exposed).
   Litres are summed per tank from its own size, so a mixed M9 and D load reads its real amount.
   It counts where ACME_fnc_oxygenTankCarried draws from: a bottle handed to him alone, or else what he wears and the
   kit that is put away while he lies on a litter or in the HPMK-I. */
params [["_source",objNull,[objNull]]];
if (isNull _source) exitWith {[false,0,0]};
private _types=call ACME_fnc_oxygenTankTypes;
private _units=0;
private _litres=0;
private _held=_source getVariable ["ACME_nrb_handBottle",objNull];
private _hand=!isNull _held && {_source getVariable ["ACME_nrb_on",false]};
private _cargos=(if (_hand) then {[_held]} else {
    [uniformContainer _source,vestContainer _source,backpackContainer _source]
}) apply {magazinesAmmoCargo _x};
if (!_hand && {(_source getVariable ["acme_sked_gear",[]]) isNotEqualTo []}) then {
    _cargos pushBack ([_source,"list"] call ACME_fnc_oxygenStored);
};
{
    {
        _x params ["_class","_charge"];
        if (_charge>0) then {
            private _row=[_class, _types] call ACME_fnc_oxygenTankFamily;
            if (_row>=0) then {
                (_types select _row) params ["","","_full","_size"];
                _units=_units+_charge;
                _litres=_litres+_charge*_size/_full;
            };
        };
    } forEach _x;
} forEach _cargos;
if (_units>0) exitWith {[true,_units,_litres]};
if (([_source] call ACME_fnc_oxygenTankCarried)!="") exitWith {[true,-1,-1]};
[false,0,0]
