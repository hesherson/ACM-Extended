// Talon +Y is the head. The carrier pickup handles are on its -Y end.
params ["_cart","_litter"];
[_litter,"mount"] call acme_sked_fnc_moveStart;
_cart setVariable ["acme_cartLitter",_litter,true];
// ACE cargo: the carrier loads only when empty and parked (no Talon in its clamps, no one pushing it)
_cart setVariable ["ace_cargo_canLoad",false,true];
// and a docked Talon is part of the carrier: not loadable on its own (cleared again on cartLift)
_litter setVariable ["ace_cargo_canLoad",false,true];
// and not carried off with ACE's Carry while in the clamps ("Release clamps and lift Talon" does that)
_litter setVariable ["ace_dragging_canCarry",false,true];
// v1.4.1.2: the carrier deleted under it (Zeus, cleanup): the Talon is carried and loaded by itself again, as after cartLift
if !(_cart getVariable ["acme_cart_litterFree",false]) then {
    _cart setVariable ["acme_cart_litterFree",true];
    _cart addEventHandler ["Deleted",{
        params ["_old"];
        private _left = _old getVariable ["acme_cartLitter",objNull];
        if (isNull _left) exitWith {};
        _left setVariable ["ace_cargo_canLoad",nil,true];
        _left setVariable ["ace_dragging_canCarry",true,true];
    }];
};
// B439: it sits on the carrier's seat point (fn_cartSeat.sqf), which was turned half round long before: fixed on it at its
// middle, it is not turned at all, so there is no turn to reach the other machines apart from the attachment. (B437
// fixed it on the carrier and turned it there in the same frame, where it is local; the turn still reached the others
// apart from the attachment and now and then before it, which the attachment undid: it was drawn the wrong way round for
// up to 30 frames, measured on a dedicated server, B437b.) Fixed where it is local, as in B437.
private _seat = [_cart] call acme_sked_fnc_cartSeat;
private _fix = {
    params ["_litter","_seat"];
    if (isNull _litter || {isNull _seat}) exitWith {};
    if (local _litter) then {
        _litter attachTo [_seat,[0,0,0]];
    } else {
        [_litter,"attachSeat",[_litter,_litter,_seat]] call acme_sked_fnc_sendLocal;
    };
};
// (a seat made just now, for a carrier that had none yet: it is turned on every machine a second after it is made,
// fn_seatMake.sqf; until then the Talon stays where it is)
private _wait = 1 - (diag_tickTime - (_seat getVariable ["acme_seat_made", -10]));
if (_wait > 0) then {[_fix, [_litter,_seat], _wait] call CBA_fnc_waitAndExecute;} else {[_litter,_seat] call _fix;};
_cart animateSource ["locked",1];
