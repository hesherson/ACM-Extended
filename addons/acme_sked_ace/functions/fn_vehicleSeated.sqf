/*
 * The casualties in the seats of a vehicle: whoever is unconscious or dead and cannot get out himself. (Those on a litter on
 * its floor are not among them: they hang on it.) They come out with "Unload Litter, All" (B452).
 * Arguments: 0: vehicle. Returns: array of units.
 */
params ["_vehicle"];
(crew _vehicle) select {!([_x] call ace_common_fnc_isAwake)}
