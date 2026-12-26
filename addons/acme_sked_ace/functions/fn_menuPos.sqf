/*
 * Where a litter's interaction points are, in the litter's own axes. They float over the litter: on the deck they
 * lay inside the casualty, among his own points, and could not be reached ("move the sked ace interaction to be
 * floating a little bit above the sked because it interferes with being able to reach the interaction",
 * 2026-11-20).
 *   "mid"   the litter's menu, half a metre over its middle: over a casualty who lies on it
 *   "head"  over the two handles of the head end (a litter with four handles: the Talon II)
 *   "foot"  over the two handles of the foot end
 *   "headGrip" / "footGrip"  between the two handles of that end, at their own height (4 cm over their middle): what
 *           is done with the handles in hand (B425: a docked Talon's "Wheeled carrier" node, "the ace interaction option
 *           also needs to be near the litter [...] handles", 2026-12-08)
 * Arguments: 0: litter, 1: which. Returns: position in model space.
 */
params ["_litter", ["_which", "mid"]];
private _handles = (getArray (configOf _litter >> "acmeLitterHandles")) apply {_litter selectionPosition [_x, "Memory"]};
if (count _handles != 4 || {(_handles findIf {_x isEqualTo [0, 0, 0]}) >= 0}) exitWith {
    (_litter selectionPosition ["center", "Memory"]) vectorAdd [0, 0, 0.5]
};
if (_which == "pole") exitWith {[.353,0,.245]};
if (_which == "grip") exitWith {
    private _taken = _litter getVariable ["acme_sked_bearers",[]];
    private _near = _litter worldToModel (getPosATL ACE_player);
    private _best = 1e9;
    private _grip = _handles#0;
    {
        private _d = _near distance _x;
        if (_d < _best && {isNull (_taken param [_forEachIndex,objNull])}) then {_best = _d; _grip = _x};
    } forEach _handles;
    _grip vectorAdd [0,0,.11]
};
_handles params ["_hl", "_hr", "_fl", "_fr"];
if (_which == "headGrip") exitWith {((_hl vectorAdd _hr) vectorMultiply 0.5) vectorAdd [0, 0, 0.04]};
if (_which == "footGrip") exitWith {((_fl vectorAdd _fr) vectorMultiply 0.5) vectorAdd [0, 0, 0.04]};
if (_which in ["side0", "side1"]) exitWith {
    private _pair = [[_hl, _fl], [_hr, _fr]] select (_which == "side1");
    (((_pair select 0) vectorAdd (_pair select 1)) vectorMultiply 0.5) vectorAdd [0, 0, 0.25]
};
if (_which == "head") exitWith {((_hl vectorAdd _hr) vectorMultiply 0.5) vectorAdd [0, 0, 0.3]};
if (_which == "foot") exitWith {((_fl vectorAdd _fr) vectorMultiply 0.5) vectorAdd [0, 0, 0.3]};
private _patient = _litter getVariable ["acme_sked_patient", objNull];
// B423: in a wheeled carrier's clamps the menu floats a little over the casualty, not high over the litter ("the
// other should be raised above the casualty but not too high", 2026-12-08): as high as 0.42 m over his spine3 bone,
// which is about 0.30 m over the top of his torso as he lies on the Talon (measured in game, qa/b423-carrier).
// v1.4.1.2: over the middle of the litter, between its handles, not over his chest: "Release clamps and lift Talon"
// is in this menu and belongs in the middle (mavis 2026-12-13; the chest is 0.77 m toward the head end).
if (!isNull _patient && {typeOf ([_litter] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"}) exitWith {
    private _mid = (_hl vectorAdd _hr vectorAdd _fl vectorAdd _fr) vectorMultiply 0.25;
    private _chest = _litter worldToModelVisual (_patient modelToWorldVisual (_patient selectionPosition "spine3"));
    [_mid select 0, _mid select 1, (_chest select 2) + 0.42]
};
// (a litter that is laid out has no casualty on it: its menu need not be as high)
private _up = [0.3, 0.55] select (!isNull _patient);
((_hl vectorAdd _hr vectorAdd _fl vectorAdd _fr) vectorMultiply 0.25) vectorAdd [0, 0, _up]
