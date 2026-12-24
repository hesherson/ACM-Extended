params ["_source","_kind"];
private _name = ["SKED","Talon"] select (_source isKindOf "ACME_Talon_Occupied");
switch (_kind) do {
    case "seat": {
        if ([_source] call acme_sked_fnc_isFieldCot) exitWith {"Move patient to seat"};
        format ["Move patient to seat (stow %1)",_name]
    };
    case "rack": {format ["Load whole %1 onto cabin floor",_name]};
    case "cot": {"Move patient to cot"};
    case "litter": {"Move patient to empty litter"};
    default {"Aim at destination"};
}
