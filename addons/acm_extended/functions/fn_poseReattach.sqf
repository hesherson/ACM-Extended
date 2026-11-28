/* [provider] -> true when he was held free and is attached again.
 * ACME_fnc_poseFreeWatch lets a posed provider go (so the engine gives him his look back) and holds him in place
 * without attachTo. The CPR and BVM pose code works with the attachment: it calls this first, before it moves,
 * swaps or releases him, and then finds him attached to the same object, at the same place, facing the same way.
 */
params [["_medic", objNull, [objNull]]];
if (isNull _medic) exitWith {false};
private _free = _medic getVariable ["ACME_poseFree", []];
if (_free isEqualTo []) exitWith {false};
_medic setVariable ["ACME_poseFree", [], false];
_medic setVariable ["ACME_poseFreeTrack", [], false];
_free params ["_anchor", "_offset", "_relDir"];
if (isNull _anchor || {!local _medic} || {!alive _medic} || {!isNull objectParent _medic} || {!isNull attachedTo _medic}) exitWith {false};
// (twice: after one attachTo + setDir a unit shows facing along what it is attached to for some frames and then
// turns; done twice it faces right at once, measured in game B403)
_medic attachTo [_anchor, _offset];
_medic setDir _relDir;
_medic attachTo [_anchor, _offset];
_medic setDir _relDir;
true
