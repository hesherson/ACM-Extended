/*
 * B439: the seat point of a wheeled carrier's clamps (fn_seatMake.sqf): fixed at its rail_seat point, turned half round
 * (a Talon's head, +Y, points away from the carrier's pickup handles). Made by the server once per carrier, when the
 * carrier is made (XEH_postInit.sqf), so that it is there and turned on every machine long before a Talon is put in the
 * clamps; made here if it is missing. Removed with the carrier.
 * Arguments: 0: the carrier. Returns: the seat (objNull on a machine other than the server, while there is none).
 */
params ["_cart"];
if (isNull _cart) exitWith {objNull};
private _seat = _cart getVariable ["acme_cart_seat", objNull];
// (made again where it was made while the carrier was folded in its case, the clamps elsewhere: the carrier is ready
// now, fn_carrierCommand.sqf; never while a Talon sits on it)
private _fold = _cart animationSourcePhase "folded";
if (!isNull _seat && {(attachedTo _seat) isEqualTo _cart}
    && {(_seat getVariable ["acme_seat_fold", _fold]) == _fold || {(attachedObjects _seat) isNotEqualTo []}}) exitWith {_seat};
if (!isServer) exitWith {objNull};
if (!isNull _seat) then {deleteVehicle _seat;};
_seat = [_cart, [0, 0, -0.1226], [0, -1, 0], [0, 0, 1], "rail_seat", "cart"] call acme_sked_fnc_seatMake;
_seat setVariable ["acme_seat_fold", _fold];
_cart setVariable ["acme_cart_seat", _seat, true];
_seat
