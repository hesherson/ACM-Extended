/*
 * Where the casualty is local: undress a casualty who has been strapped on a litter, or wrapped in the HPMK-I
 * (ACME_fnc_hpmkDress; then there is no litter). Everything they wear and
 * carry is taken off (uniform, vest, pack, helmet, glasses, night vision, weapons, radio, map and the rest),
 * so they lie under the blanket as a trauma casualty does. Nothing is thrown away. The whole loadout is kept:
 *   - on the casualty, in a public variable (acme_sked_gear), which a corpse keeps too;
 *   - on the server, in its own table (a second copy, handed back when they are unstrapped);
 *   - with CBA's extended loadout, so what other mods keep with a loadout (ACE earplugs and so on) comes back;
 *   - with how the uniform and pack look (fn_gearLook.sqf): textures and materials that scripts put on them,
 *     such as ACE Arsenal Extended texture options, are not in a loadout and are lost with the uniform.
 * fn_gearShow.sqf gives it all back. An HPMK-I worn as a vest stays on, and so does an eye shield (it is worn in
 * the night vision slot, but it is a dressing: taken off with the kit, the eye lost its cover on every litter). A dead casualty keeps their gear on:
 * a corpse cannot be dressed again reliably.
 * Arguments: 0: casualty, 1: litter (none: he is undressed for the HPMK-I, and no pack is laid on his legs).
 */
params ["_patient", ["_litter", objNull]];
if (!local _patient) exitWith {};
if (!(missionNamespace getVariable ["acme_sked_strip", true])) exitWith {};
private _kept = _patient getVariable ["acme_sked_gear", []];
if (_kept isEqualTo []) then {
    if (!alive _patient) exitWith {};
    // Treatment gloves come off first, or they are saved as his own eyewear and nothing ever takes them off again.
    if (!isNil "ACME_fnc_examGlovesOff" && {(_patient getVariable ["ACME_examGloves_state", []]) isNotEqualTo []}) then {
        [_patient, false, true] call ACME_fnc_examGlovesOff;
    };
    private _saved = getUnitLoadout _patient;
    private _shield = (_saved select 9) param [5, ""];
    if ((_shield find "ACME_EyeCover") == 0) then {(_saved select 9) set [5, ""];} else {_shield = "";};
    private _extended = if (isNil "CBA_fnc_getLoadout") then {[]} else {[_patient] call CBA_fnc_getLoadout};
    // (CBA's extra loadout data is a hash map: kept as plain pairs, which every machine can be sent)
    if (_extended isEqualType [] && {count _extended == 2} && {(_extended select 1) isEqualType createHashMap}) then {
        private _map = _extended select 1;
        _extended = [_extended select 0, (keys _map) apply {[_x, _map get _x]}];
    };
    // and how the clothes look: texture options (ACE Arsenal Extended boots, gloves and so on), insignia
    _kept = [_saved, _extended, name _patient, [_patient] call acme_sked_fnc_gearLook];
    _patient setVariable ["acme_sked_gear", _kept, true];
    ["acme_sked_gearKeep", [_patient, _kept]] call CBA_fnc_serverEvent;
    // (what was used of the oxygen in it is written down from here on: ACME_fnc_oxygenStored)
    if (!isNil {_patient getVariable "acme_sked_gearOxygen"}) then {_patient setVariable ["acme_sked_gearOxygen", nil, true];};
    private _bare = [[], [], [], [], [], [], "", "", [], ["", "", "", "", "", _shield]];
    private _vest = _saved select 4;
    if (_vest isNotEqualTo [] && {((_vest select 0) find "ACME_HPMK_Worn") == 0}) then {_bare set [4, _vest];};
    _patient setUnitLoadout [_bare, false];
    ["gear hidden", _litter, _patient, [(_saved select 3) param [0, ""], (_saved select 4) param [0, ""], (_saved select 5) param [0, ""]]] call acme_sked_fnc_traceTransport;
};
if (_kept isEqualTo [] || {isNull _litter}) exitWith {};

// Their pack lies on their legs for as long as they are on the litter (a picture of it: the real one is kept).
private _class = ((_kept select 0) select 5) param [0, ""];
if (_class == "" || {!isNull (_litter getVariable ["acme_sked_bag", objNull])}) exitWith {};
private _cfg = configFile >> "CfgVehicles" >> _class;
private _model = getText (_cfg >> "model");
private _place = getArray (configOf _litter >> "acmeLitterBag");
if (_model == "" || {count _place != 3}) exitWith {};
if ((_model select [0, 1]) == "\") then {_model = _model select [1];};
if ((toLowerANSI _model) select [count _model - 4] != ".p3d") then {_model = _model + ".p3d";};
private _bag = createSimpleObject [_model, getPosWorld _litter];
if (isNull _bag) exitWith {};
{_bag setObjectTextureGlobal [_forEachIndex, _x];} forEach (getArray (_cfg >> "hiddenSelectionsTextures"));
// Laid on its back panel, its top toward the casualty's head. In a pack's own axes the wearer is on the -Y side
// (measured in game), so -Y goes down and the shoulder straps end up under the pack, not in the air. It is put
// down by the middle of its own shape, not by its origin.
(0 boundingBoxReal _bag) params ["_min", "_max"];
private _mid = (_min vectorAdd _max) vectorMultiply 0.5;
private _depth = ((_max select 1) - (_min select 1)) / 2;
private _dir = [0, 0, 1];
private _up = [0, 1, 0];
private _side = _dir vectorCrossProduct _up;
private _turned = ((_side vectorMultiply (_mid select 0)) vectorAdd (_dir vectorMultiply (_mid select 1))) vectorAdd (_up vectorMultiply (_mid select 2));
private _offset = (_place vectorAdd [0, 0, _depth]) vectorDiff _turned;
_bag setVariable ["acme_sked_bagOffset",_offset,true];
[_bag,_litter,_offset,_dir,_up] call acme_sked_fnc_attachInLitterFrame;
// (again a frame later: on an object attached in the same frame the first call does not always take)
[{
    params ["_bag", "_dir", "_up"];
    if (!isNull _bag) then {_bag setVectorDirAndUp [_dir, _up];};
}, [_bag, _dir, _up]] call CBA_fnc_execNextFrame;
_litter setVariable ["acme_sked_bag", _bag, true];
