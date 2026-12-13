/*
 * B439: what a thing hangs on, seen through a seat point (ACME_SeatPoint, fn_seatMake.sqf): the wheeled carrier for a
 * litter in its clamps, the rescuer for a load he holds with Lift in Front. Anything else as attachedTo gives it.
 * Arguments: 0: the thing. Returns: object (objNull where it hangs on nothing).
 */
params ["_object"];
private _holder = attachedTo _object;
if (typeOf _holder == "ACME_SeatPoint") then {attachedTo _holder} else {_holder}
