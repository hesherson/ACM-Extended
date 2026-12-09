/* Sealed IV Start Kits in the owner's worn inventory that hold this item, each with its own contents
   (ACME_ivStartKitContents of its class: the 14/16/18/20G kits hold catheters of their own gauge).
   Returns [[kit class, contents], ...], one entry for every such kit carried. */
params ["_unit", ["_item", ""]];
if (isNull _unit || {!local _unit} || {!alive _unit}) exitWith {[]};
private _found = [];
{
    if (!isNull _x) then {
        (getItemCargo _x) params ["_classes", "_amounts"];
        {
            if (toLowerANSI _x find "acme_ivstartkit_" == 0) then {
                private _contents = getArray (configFile >> "CfgWeapons" >> _x >> "ACME_ivStartKitContents");
                if (_contents isNotEqualTo [] && {_item == "" || {_contents findIf {_x == _item} >= 0}}) then {
                    for "_i" from 1 to (_amounts select _forEachIndex) do {_found pushBack [_x, _contents];};
                };
            };
        } forEach _classes;
    };
} forEach [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
_found
