// Talon +Y is the head. The carrier pickup handles are on its -Y end.
params ["_cart","_litter"];
_cart setVariable ["acme_cartLitter",_litter,true];
_litter attachTo [_cart,[0,0,-.1226],"rail_seat"];
if (local _litter) then {
    _litter setVectorDirAndUp [[0,-1,0],[0,0,1]];
} else {
    [_litter,"carrierHeading",[_litter,_cart,[0,-1,0]]] call acme_sked_fnc_sendLocal;
};
_cart animateSource ["locked",1];
