/*
 * The straps of a litter are set to the casualty on it: close over a bare one, wider for one in the HPMK.
 *  - A litter whose straps are part of its model (the SKED): each strap is moved up or down by its animation
 *    source. The litter's class says by how much: acmeStrapFitBare[], acmeStrapFitHpmk[], one number (m) for
 *    each source in acmeStrapFitSources[]. The engine carries the settings to every machine.
 *  - A litter whose straps closed over the casualty are models of their own (the Talon, acmeStrapArcBare[] and
 *    acmeStrapArcHpmk[]): the server is asked to hang the right ones on it (fn_strapArcs.sqf).
 * Does nothing when the litter is already set for what the casualty wears now, so it can be called as often as
 * one likes (the pose guard calls it once a second where the casualty is local).
 * Arguments: 0: litter.
 */
params ["_litter"];
if (isNull _litter) exitWith {};
private _cfg = configOf _litter;
private _sources = getArray (_cfg >> "acmeStrapFitSources");
private _arcs = (getArray (_cfg >> "acmeStrapArcBare")) isNotEqualTo [];
if (_sources isEqualTo [] && {!_arcs}) exitWith {};
private _patient = _litter getVariable ["acme_sked_patient", objNull];
// Defer changes until the slung litter can accept replacement straps.
if (!isNull (_litter getVariable ["acme_hoistHook",objNull])) exitWith {};
private _set = [_patient,_cfg] call acme_sked_fnc_strapProfile;
private _fit = missionNamespace getVariable ["acme_strap_fitTest", getArray (_cfg >> (["acmeStrapFitBare", "acmeStrapFitHpmk"] select (_set in [1,2])))];
private _key = [_set, _fit];
// A deleted simple object must be replaced even if the patient is wearing the same kit.
if ((_litter getVariable ["acme_strap_fitFor", []]) isEqualTo _key) exitWith {
    if (_arcs && {isNull (_litter getVariable ["acme_hoistHook",objNull])}
        && {(_litter getVariable ["acme_strap_arcs", []]) findIf {isNull _x} >= 0}) then {
        ["acme_sked_strapArcs", [_litter, _set]] call CBA_fnc_serverEvent;
    };
};
_litter setVariable ["acme_strap_fitFor", _key, true];
{
    // (a whole unit of the source moves a strap 1.25 m: measured in game, it is not what model.cfg's offsets say)
    _litter animateSource [_x, ((_fit param [_forEachIndex, 0]) / 1.25) max -1 min 1];
} forEach _sources;
if (_arcs) then {["acme_sked_strapArcs", [_litter, _set]] call CBA_fnc_serverEvent;};
