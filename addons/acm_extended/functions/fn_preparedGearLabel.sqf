/* Read the certified contents of a magazine already found in this Gear pane.
 * A box/ground holder can legitimately contain the set before an adoption. */
params ["_holder","_class","_token"];
if (_token <= 0 || {_token >= 65535}) exitWith {""};
private _record = missionNamespace getVariable [format ["ACME_inventoryToken_%1",_token],[]];
if ((_record param [0,""]) != "prepared" || {(_record param [5,""]) != "held"}
    || {(_record param [8,"ACME_PreparedIVSet"]) != _class}) exitWith {""};
private _prior = _record select 3;
// Another player's worn backpack can itself be the externally opened container.
private _worn = !isNull _prior && {_prior isKindOf "CAManBase"} && {_holder in [
    uniformContainer _prior,vestContainer _prior,backpackContainer _prior
]};
if (!isNull _prior && {_prior isNotEqualTo _holder} && {!_worn}
    && {(([_prior,"prepared"] call ACME_fnc_inventoryLedgerNative) findIf {(_x select 0) == _token}) >= 0}) exitWith {""};

private _payload = _record select 2;
private _set = _payload param [1,[]];
private _id = _record select 1;
if (_id == "" || {(_payload param [0,""]) != _id} || {(_set param [0,""]) != _id}) exitWith {""};
private _source = {
    params ["_item"];
    private _name = getText (configFile >> "CfgWeapons" >> _item >> "displayName");
    if (_name == "") then {_item} else {_name}
};
private _kind = _set param [8,"yset"];
private _med = _payload param [2,[]];
private _name = _set param [6,""];
if (_name == "") then {
    _name = [_set select 1] call _source;
    if ((_set param [3,""]) != "") then {_name = _name + " + " + ([_set select 3] call _source);};
};
if (_med isNotEqualTo [] && {(_med param [0,""]) == _id}) then {
    _name = [_med] call ACME_fnc_formatPreparedLabel;
    if (_kind != "propofol") then {_name = _name + " in " + ([_set select 1] call _source);};
};
private _parts = [_name,switch (_kind) do {
    case "bagOnly": {"IV line required"};
    case "yset": {"Y tubing"};
    default {"IV set"};
}];
private _volume = _set param [9,0];
if (_med isEqualTo [] && {_volume > 0}) then {_parts pushBack format ["%1 mL fluid",_volume];};
private _flush = _set param [10,0];
if (_kind == "yset" && {_flush > 0}) then {_parts pushBack format ["%1 mL flush",_flush];};
if (_set param [7,false] && {(_name find "[Cooled]") < 0}) then {_parts pushBack "[Cooled]";};
if ((_set param [5,""]) != "") then {_parts pushBack "Patient-specific";};
if ([_set,"prepared","expired"] call ACME_fnc_bloodUseRow) then {_parts pushBack "[SPOILED]";};
if ((_set param [14,""]) != "") then {_parts pushBack "LifeWarmer Quantum"};
_parts joinString " | "
