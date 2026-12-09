// Talon +Y is the head. The carrier pickup handles are on its -Y end.
params ["_cart","_litter"];
_cart setVariable ["acme_cartLitter",_litter,true];
// ACE cargo: the carrier loads only when empty and parked (no Talon in its clamps, no one pushing it)
_cart setVariable ["ace_cargo_canLoad",false,true];
// and a docked Talon is part of the carrier: not loadable on its own (cleared again on cartLift)
_litter setVariable ["ace_cargo_canLoad",false,true];
// and not carried off with ACE's Carry while in the clamps ("Release clamps and lift Talon" does that)
_litter setVariable ["ace_dragging_canCarry",false,true];
_litter attachTo [_cart,[0,0,-.1226],"rail_seat"];
if (local _litter) then {
    _litter setVectorDirAndUp [[0,-1,0],[0,0,1]];
} else {
    [_litter,"carrierHeading",[_litter,_cart,[0,-1,0]]] call acme_sked_fnc_sendLocal;
};
_cart animateSource ["locked",1];
