params ["_litter"];
private _cart = attachedTo _litter;
typeOf _cart == "ACME_WheeledLitterCarrier" && {_cart getVariable ["acme_cartLitter",objNull] isEqualTo _litter} && {isNull (_cart getVariable ["acme_cartOperator",objNull])}
