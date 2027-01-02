// Build chart text from the actual component doses. Syringe preparation labels can contain a whole recipe.
params ["_doses","_part","_site","_iv"];
private _siteText = [_part,"display"] call ACME_fnc_bodyPartName;
private _pij = _iv && {_part == "head"} && {_site == 2};
if (_pij) then {_siteText = "Peripheral IJ IV";};
if (_iv && {!_pij} && {missionNamespace getVariable ["ACME_hc_descriptors",false]}) then {
    if (_site >= 0) then {
        _siteText = [if (_part == "head") then {"ej"} else {_part},_site] call ACME_fnc_ivLogSite;
    } else {
        private _side = switch (_part) do {
            case "leftarm"; case "leftleg": {"L "};
            case "rightarm"; case "rightleg": {"R "};
            default {""};
        };
        _siteText = _side + ([_part,0,true] call ACME_fnc_skSiteName);
    };
};
private _amounts = createHashMap;
private _order = [];
{
    _x params ["_class","_dose","","_label"];
    private _name = switch (true) do {
        case (_label == "B13_MEASURED_EPI"): {"Push-dose Epinephrine"};
        case (_class in ["EpinephrineCardiac","EpinephrineCardiac_IV"]): {"Cardiac Epinephrine"};
        case (_class in ["CalciumGluconate","CalciumGluconate_IV"]): {"Calcium Gluconate"};
        case (_class in ["CalciumChloride","CalciumChloride_IV"]): {"Calcium Chloride"};
        case (_class == "ACME_HTSBullet"): {"Hypertonic Saline"};
        case (_class == "ACME_MannitolVial"): {"Mannitol"};
        default {
            if ((_class select [(count _class - 3) max 0]) == "_IV") then {_class select [0,count _class - 3]} else {_class}
        };
    };
    _order pushBackUnique _name;
    _amounts set [_name,(_amounts getOrDefault [_name,0]) + _dose];
} forEach _doses;
private _components = _order apply {
    private _amount = _amounts get _x;
    private _dose = switch (_x) do {
        case "Hypertonic Saline": {format ["%1mL",_amount]};
        case "Mannitol": {format ["%1g",_amount]};
        case "Hyaluronidase": {format ["%1U",_amount]};
        default {[_x,_amount] call ACME_fnc_formatDose};
    };
    format ["%1 %2",_dose,_x]
};
[_components joinString " + ",_siteText]
