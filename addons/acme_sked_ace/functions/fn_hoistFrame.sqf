// Switch all visible components at the load transition. An extra attachTo level
// renders a frame apart from the sling when the aircraft is moving.
params ["_litter","_root"];
if ((_litter getVariable ["acme_hoistRoot",objNull]) isEqualTo _root) exitWith {};
_litter setVariable ["acme_hoistRoot",_root,true];
{
    if (!isNull _x) then {[_x,_litter,[0,0,0]] call acme_sked_fnc_attachInLitterFrame};
} forEach ((_litter getVariable ["acme_waistParts",[]]) + (_litter getVariable ["acme_strap_arcs",[]]));
private _patient = _litter getVariable ["acme_sked_patient",objNull];
if (!isNull _patient) then {
    if (local _patient) then {
        [_patient,_litter] call acme_sked_fnc_reattach;
    } else {
        [_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal;
    };
};
