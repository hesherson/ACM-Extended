// Append the visible seizure phase to the general patient findings.
params ["_target", "_entries"];
if (isNull _target) exitWith {};

private _state = _target getVariable ["ACME_lido_seizureState", ""];
if (_state == "") exitWith {};
// Paralysis can mask a seizure even while the underlying cerebral activity continues.
if (_target getVariable ["ACME_roc_paralyzed", false]) exitWith {};

switch (_state) do {
    case "active": {
        _entries pushBack ["SEIZING (active)", (["danger", 1] call ACME_fnc_a11yColor)];
    };
    case "postictal": {
        _entries pushBack ["Postictal", (["warning", 1] call ACME_fnc_a11yColor)];
    };
    default {};
};
