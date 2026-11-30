disableSerialization;
private _d = findDisplay 87100;
if (isNull _d) exitWith {};

private _off = [
    (sliderPosition 87101) / 100,
    (sliderPosition 87102) / 100,
    (sliderPosition 87103) / 100
];
private _rot = [sliderPosition 87104, sliderPosition 87105, sliderPosition 87106];
private _lineEnd = [
    (sliderPosition 87107) / 100,
    (sliderPosition 87108) / 100,
    (sliderPosition 87109) / 100
];
private _medic = call ACME_fnc_controlledProvider;
private _context = _medic getVariable ["ACME_hang_TuneContext", []];
if (_context isEqualTo [] || {!(_medic getVariable ["ACME_hang_Active", false])}) exitWith {};
_context params ["_vol", "_bone", "_offsetKey"];
missionNamespace setVariable [format ["ACME_hang_handOffset_%1", _vol], _off];
missionNamespace setVariable ["ACME_hang_bagEuler", _rot];
missionNamespace setVariable [_offsetKey, _lineEnd];

(_d displayCtrl 87111) ctrlSetText format ["X  %1 m", (_off#0) toFixed 3];
(_d displayCtrl 87112) ctrlSetText format ["Y  %1 m", (_off#1) toFixed 3];
(_d displayCtrl 87113) ctrlSetText format ["Z  %1 m", (_off#2) toFixed 3];
(_d displayCtrl 87114) ctrlSetText format ["Horizontal %1 deg", round (_rot#0)];
(_d displayCtrl 87115) ctrlSetText format ["Pitch      %1 deg", round (_rot#1)];
(_d displayCtrl 87116) ctrlSetText format ["Roll       %1 deg", round (_rot#2)];
(_d displayCtrl 87117) ctrlSetText format ["X  %1 m", (_lineEnd#0) toFixed 3];
(_d displayCtrl 87118) ctrlSetText format ["Y  %1 m", (_lineEnd#1) toFixed 3];
(_d displayCtrl 87119) ctrlSetText format ["Z  %1 m", (_lineEnd#2) toFixed 3];

private _bag = _medic getVariable ["ACME_hang_Bag", objNull];
if (!isNull _bag) then {
    detach _bag;
    _bag attachTo [
        _medic,
        _off,
        missionNamespace getVariable ["ACME_hang_handSel", "RightHand"],
        true
    ];
    [_bag, _rot] call BIS_fnc_setObjectRotation;
};

private _patient = _medic getVariable ["ACME_hang_Patient", objNull];
private _anchor = _medic getVariable ["ACME_hang_LineAnchor", objNull];
if (!isNull _patient && {!isNull _anchor}) then {
    detach _anchor;
    _anchor attachTo [_patient, _lineEnd, _bone, true];
};
private _placement = [_medic getVariable ["ACME_hang_VisualEpoch", -1], _off, _rot, _lineEnd];
if (_placement isNotEqualTo (_medic getVariable ["ACME_hang_VisualPlacement", []])) then {
    _medic setVariable ["ACME_hang_VisualPlacement", _placement, true];
};
