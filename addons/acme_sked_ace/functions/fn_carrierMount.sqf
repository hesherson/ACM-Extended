// Seat the Talon's rails and publish the same clamp state for carried and preplaced beds.
params ["_cart","_litter",["_reverse",false]];
_cart setVariable ["acme_cartLitter",_litter,true];
_litter attachTo [_cart,[0,0,-.1226],"rail_seat"];
private _dir = [[0,1,0],[0,-1,0]] select _reverse;
[_litter,"carrierHeading",[_litter,_cart,_dir]] call acme_sked_fnc_sendLocal;
_cart animateSource ["locked",1];
