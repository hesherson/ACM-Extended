// The stock offsets locate the centre of a 500 mL bag. Seat the hanger
// at the same height for every size, with the fittings facing outwards.
params ["_stand","_bag","_model","_slot"];
private _hook = +(ACME_ivStand_hooks#_slot);
private _height = getNumber (configFile >> "CfgVehicles" >> _model >> "ACME_hangerHeight");
_hook set [2,(_hook#2) + .122698 - _height];
_bag attachTo [_stand,_hook];
ACME_ivStand_bagVectors params ["_dir","_up"];
_bag setVectorDirAndUp [_dir vectorMultiply ([-1,1] select _slot),_up];
_bag setVariable ["ACME_ivPoleSlot",_slot];
