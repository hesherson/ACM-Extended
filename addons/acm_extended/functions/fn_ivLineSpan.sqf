// Return [outlet-to-insertion distance, deployed length] in metres.
params ["_anchor", "_outlet", "_rope"];
if (isNull _anchor || {isNull _outlet}) exitWith {[-1, -1]};
private _span = (_anchor modelToWorldVisualWorld [0,0,0]) vectorDistance (_outlet modelToWorldVisualWorld [0,0,0]);
private _reach = if (isNull _rope) then {-1} else {if (_rope getVariable ["ACME_lineVirtual", false]) then {_rope getVariable ["ACME_lineLength", -1]} else {ropeLength _rope}};
if (_reach <= 0) then {
    _reach = _outlet getVariable ["ACME_ivDeployedLength", -1];
    if (_reach <= 0) then {
        _reach = missionNamespace getVariable ["ACME_hang_lineLength", 3];
        if (_reach < 0) then {_reach = 0.05 max (_span + 0.12);};
        _outlet setVariable ["ACME_ivDeployedLength", _reach];
    };
};
[_span, _reach]
