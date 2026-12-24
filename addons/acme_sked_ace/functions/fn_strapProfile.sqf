// Both the timed strap-in and the patient owner use the same fit.
// 0 bare, 1/2 insulated, 3-6 clothed torso. Add 4 for bulky trousers,
// 8 for bare legs under a vest, or 12 for shorts. Never treat an insulating wrap as armour.
params ["_patient", "_cfg"];
if (isNull _patient) exitWith {0};
private _vest = vest _patient;
if (_vest find "ACME_HPMK_Worn" == 0) exitWith {
    [1,2] select (_vest in ["ACME_HPMK_Worn_Open","ACME_HPMK_Worn_Open_Sked"] && {isArray (_cfg >> "acmeStrapArcHpmkOpen")})
};
private _uniform = uniform _patient;
if ((_uniform == "" && {_vest == ""}) || {!isArray (_cfg >> "acmeStrapArcUniform")}) exitWith {0};
private _set = 3;
if (_vest != "") then {
    private _item = configFile >> "CfgWeapons" >> _vest >> "ItemInfo";
    private _armor = getNumber (_item >> "HitpointsProtectionInfo" >> "Chest" >> "armor");
    _set = [4,5] select (_armor >= 10 || {_vest find "V_PlateCarrier" == 0});
    if (_vest find "V_PlateCarrierSpec" == 0 || {_vest find "V_PlateCarrierGL" == 0}) then {_set = 6;};
};
if (_uniform == "") exitWith {_set + 8};
if (_uniform find "U_C_Poloshirt" == 0) exitWith {_set + 12};
if (_uniform find "U_O_CombatUniform" == 0 || {_uniform find "U_O_T_" == 0} || {_uniform find "U_O_SpecopsUniform" == 0}) then {
    _set = _set + 4;
};
_set
