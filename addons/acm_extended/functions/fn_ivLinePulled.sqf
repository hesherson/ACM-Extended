// State belongs to this outlet. A new bag, or even one slack sample, starts a fresh pull.
params ["_outlet", "_span", "_reach", "_now"];
if (isNull _outlet) exitWith {false};
private _since = _outlet getVariable ["ACME_ivTautSince", -1];
if (_reach <= 0 || {_span < _reach}) exitWith {
    if (_since >= 0) then {_outlet setVariable ["ACME_ivTautSince", nil];};
    false
};
if (_since < 0) exitWith {_outlet setVariable ["ACME_ivTautSince", _now]; false};
_now - _since >= 1.5
