params ["_litter"];
// (B439: it sits on the carrier's seat point: fn_holder.sqf)
private _cart = [_litter] call acme_sked_fnc_holder;
typeOf _cart == "ACME_WheeledLitterCarrier" && {_cart getVariable ["acme_cartLitter",objNull] isEqualTo _litter} && {isNull (_cart getVariable ["acme_cartOperator",objNull])}
