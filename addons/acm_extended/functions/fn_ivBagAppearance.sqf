// Container, optional texture override, and matching hand grip size.
params ["_fluid","_volume"];
if (_fluid == "propofol") exitWith {["ACME_PropofolBottle","",250]};
private _vol = if (_volume <= 375) then {250} else {if (_volume <= 750) then {500} else {1000}};
private _model = switch (_vol) do {
    case 250: {"ACME_IVBagObject_250"};
    case 1000: {"ACME_IVBagObject_1000"};
    default {"ACME_IVBagObject"};
};
private _texture = if (_fluid == "plasmalyte") then {
    format ["\acm_extended\data\iv_bag\IVBag_plasmalyte_%1ml_ca.paa",_vol]
} else {
    private _label = if (_fluid in ["blood","plasma"]) then {_fluid} else {"saline"};
    format ["\z\ace\addons\medical_treatment\data\IVBag_%1_%2ml_ca.paa",_label,_vol]
};
[_model,_texture,_vol]
