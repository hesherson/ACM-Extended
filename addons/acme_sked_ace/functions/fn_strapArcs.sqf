/*
 * Server: the straps closed over the casualty of a litter that has them as models of their own (the Talon:
 * acmeStrapArcBare[], acmeStrapArcHpmk[] in its class, one model for each strap, in the order they are closed).
 * Each model is a simple object hung on the litter; the strap on the deck that was taken up for it is hidden
 * (acmeStrapArcSources[]: the animation source of each). The straps go with the litter: XEH_postInit.sqf removes
 * them when it is deleted.
 * With the HPMK opened over his chest (acmeStrapArcHpmkOpen[]) the straps that cross the chest are undone: their
 * place in the list holds an empty model, and the litter's own strap stays hidden.
 * Arguments: 0: litter, 1: the casualty is in the HPMK <BOOL>, or which set <NUMBER> (0 bare, 1 HPMK, 2 HPMK
 * opened over the chest), 2: how many of the straps are closed <NUMBER> (default: all).
 */
params ["_litter", "_wrapped", ["_count", -1]];
if (!isServer || {isNull _litter}) exitWith {};
if (!isNull (_litter getVariable ["acme_hoistHook",objNull])) exitWith {};
private _cfg = configOf _litter;
if (_wrapped isEqualType true) then {_wrapped = [0, 1] select _wrapped;};
if (_wrapped == 2 && {(getArray (_cfg >> "acmeStrapArcHpmkOpen")) isEqualTo []}) then {_wrapped = 1;};
if !(_wrapped isEqualType 0 && {_wrapped >= 0} && {_wrapped <= 18} && {_wrapped == floor _wrapped}) exitWith {};
private _models = if (_wrapped < 3) then {
    getArray (_cfg >> (["acmeStrapArcBare", "acmeStrapArcHpmk", "acmeStrapArcHpmkOpen"] select _wrapped))
} else {
    private _upper = ["Uniform","Light","Plate","Heavy"] select ((_wrapped - 3) mod 4);
    if (_wrapped == 7) then {_upper = "Padded";};
    private _parts = getArray (_cfg >> ("acmeStrapArc" + _upper));
    if (_wrapped >= 7) then {
        private _lower = getArray (_cfg >> (["acmeStrapArcPadded","acmeStrapArcBare","acmeStrapArcCasual"] select (floor ((_wrapped - 7)/4))));
        // Leg belt on the Talon. Pelvis, knees and feet on the SKED.
        { _parts set [_x,_lower#_x]; } forEach ([[0],[0,3,4]] select (count _parts > 2));
    };
    _parts
};
private _sources = getArray (_cfg >> "acmeStrapArcSources");
if (_count < 0) then {_count = count _models;};
_count = _count min (count _models);
(_litter getVariable ["acme_strap_arcsFor", [0, 0]]) params ["_wasWrapped", "_wasCount"];
if (_wasWrapped isEqualType true) then {_wasWrapped = [0, 1] select _wasWrapped;};
// Slots match the config order. Compacting a deleted leg strap would move chest into its slot.
private _straps = +(_litter getVariable ["acme_strap_arcs", []]);
if (_wasWrapped isEqualTo _wrapped && {_wasCount == _count} && {count _straps == _count} && {_straps findIf {isNull _x} == -1}) exitWith {};
_litter setVariable ["acme_strap_arcsFor", [_wrapped, _count]];
if (_litter getVariable ["acme_hoistRigged",false]) then {[_litter,false] call acme_sked_fnc_hoistRig};
// straps of the other fit, and straps that are open again
if (_wasWrapped isNotEqualTo _wrapped) then {
    {deleteVehicle _x} forEach _straps;
    _straps = [];
};
while {count _straps > _count} do {deleteVehicle (_straps deleteAt (count _straps - 1));};
{
    if (_forEachIndex < _count && {isNull (_straps param [_forEachIndex, objNull])}) then {
        private _model = _x;
        if (_model select [0, 1] == "\") then {_model = _model select [1];};
        private _strap = createSimpleObject [_model, getPosWorld _litter];
        [_strap,_litter,[0,0,0]] call acme_sked_fnc_attachInLitterFrame;
        _straps set [_forEachIndex, _strap];
    };
} forEach _models;
// The litter's own strap is hidden where a model has taken its place, and shown again where none has (a SKED has
// models for three of its straps over a bare casualty, and for all five over one in the HPMK).
{
    if (_x != "") then {_litter animateSource [_x, [0, 1] select (_forEachIndex < _count && {_forEachIndex < count _models}), true];};
} forEach _sources;
_litter setVariable ["acme_strap_arcs", _straps, true];

// B448: the tow web is stowed at the waist only while the hoist slings are staged (fn_hoistRig.sqf). Strapping all five
// straps no longer stows it, so the tow handle stays usable ("i also can't grab the tow handle on the sked anymore",
// mavis 2026-12-15); a waist stowed before is taken off here.
if (typeOf _litter == "ACME_SKED_Wrapped" && {_wasWrapped != _wrapped || {(_wasCount >= 5) != (_count >= 5)}}) then {
    [_litter,(_litter getVariable ["acme_hoistRigged",false]) && {_wrapped != 2} && {_count >= 5},_wrapped == 1] call acme_sked_fnc_skedWaist;
};
