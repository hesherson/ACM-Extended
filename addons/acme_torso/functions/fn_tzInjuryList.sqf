// ACME torso zones (dev only): name the wound sites under "Body" in the medical menu's injury list.
// Handler of ace_medical_gui_updateInjuryListWounds [_ctrl, _target, _selectionN, _woundEntries, _bodyPartName].
params ["", "_target", "_selectionN", "_woundEntries"];
if (_selectionN != 1 || {isNull _target} || {!(_woundEntries isEqualType [])} || {count _woundEntries == 0}) exitWith {};
private _hits = [_target] call ACME_fnc_tzActive;
// A picked region (Chest / Abdomen and groin) names only its own sites.
private _region = missionNamespace getVariable ["ACME_tz_region", -1];
if (_region >= 0) then {
    _hits = _hits select {([_x select 2, _x select 3] call ACME_fnc_tzRegionOf) == _region};
};
if (count _hits == 0) exitWith {};
private _counts = createHashMap;
private _order = [];
{
    private _label = [_x] call ACME_fnc_tzLabel;
    if !(_label in _counts) then {_order pushBack _label;};
    _counts set [_label, (_counts getOrDefault [_label, 0]) + 1];
} forEach _hits;
{
    private _n = _counts get _x;
    _woundEntries pushBack [[format ["Wound site: %1", _x], format ["Wound site: %1 (%2x)", _x, _n]] select (_n > 1), [0.85, 0.85, 0.85, 1]];
} forEach _order;
