// Use the existing silhouette layer so ACE and addon device markers keep their own draw order.
params ["_group","_target"];
if (isNull _group) exitWith {};
private _state = _target getVariable ["ACME_hpmk_state",""];
private _wasActive = _group getVariable ["ACME_hpmkBackgroundActive",false];
private _active = _state in ["prepped","wrapped","exposed"];
if (!_active && {!_wasActive}) exitWith {};
private _background = _group getVariable ["ACME_hpmkBackground",controlNull];
if (isNull _background) then {
    private _children = allControls _group;
    private _index = _children findIf {toLowerANSI (ctrlClassName _x) == "background"};
    if (_index >= 0) then {
        _background = _children select _index;
        _group setVariable ["ACME_hpmkBackground",_background];
    };
};
if (isNull _background) exitWith {};
if (!_wasActive) then {_group setVariable ["ACME_hpmkBaseTexture",ctrlText _background];};
_group setVariable ["ACME_hpmkBackgroundActive",_active];
private _texture = switch (_state) do {
    case "prepped": {"\acm_extended\ui\items\body_background_prepped.paa"};
    case "wrapped": {"\acm_extended\ui\items\body_background_wrapped.paa"};
    case "exposed": {"\acm_extended\ui\items\body_background_exposed.paa"};
    default {_group getVariable "ACME_hpmkBaseTexture"};
};
if (ctrlText _background != _texture) then {_background ctrlSetText _texture;};
