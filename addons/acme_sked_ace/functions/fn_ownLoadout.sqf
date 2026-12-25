/*
 * What a unit owns, as CBA's extended loadout ([loadout, extended info]), not what he happens to have on: a kit that is
 * off him for his treatment, or off the medic for his work, counts as worn, and what is only put on him for the treatment
 * does not. For whoever hands the kit to another unit: ACE's own "Save Gear" at a respawn (XEH_postInit.sqf) and the
 * reinforcement of the evacuation module (evacuation/XEH_postInit.sqf).
 *   - strapped on a litter or wrapped in the HPMK-I he is undressed, and the whole kit is kept in acme_sked_gear
 *     (fn_gearHide.sqf): without this he came back naked;
 *   - his plate carrier lies beside him for the chest (ACME_fnc_chestAccessVestAcquire, chestSealOpen, headElevateStart):
 *     it comes with what is in it now;
 *   - the shell of the HPMK-I and an eye shield stay with the body, his own vest, helmet and night vision come instead;
 *   - treatment gloves are worn in the place of the glasses, and may have changed his uniform (ACME_fnc_examGlovesOn);
 *   - rifle and launcher of a medic who holds up a bag lying down are taken off him (ACME_fnc_hangBagPrep).
 * Changes nothing on the unit.
 * Arguments: 0: unit, 1: his extended loadout (default: as he stands there now).
 * Returns: the extended loadout.
 */
params ["_unit", ["_loadout", []]];
if (isNull _unit) exitWith {_loadout};
if (count _loadout != 2) then {_loadout = [_unit] call CBA_fnc_getLoadout;};
private _kept = _unit getVariable ["acme_sked_gear", []];
if (_kept isNotEqualTo []) then {_loadout = [_kept select 0, (_kept param [1, []]) param [1, []]];};
// (the oxygen he breathed out of the kept kit is gone: ACME_fnc_oxygenStored)
if (_kept isNotEqualTo [] && {(_unit getVariable ["acme_sked_gearOxygen", []]) isNotEqualTo []}) then {
    _loadout set [0, [_unit, "settle", _loadout select 0] call ACME_fnc_oxygenStored];
};
private _own = +(_loadout select 0);
private _extra = _loadout select 1;
private _linked = _own select 9;
if (((_linked param [5, ""]) find "ACME_EyeCover") == 0) then {_linked set [5, ""];};
private _vest = _own select 4;
if (_vest isNotEqualTo [] && {((_vest select 0) find "ACME_HPMK_Worn") == 0}) then {
    (_unit getVariable ["ACME_hpmk_stowed", []]) params [["_ownVest", ""], ["_ownHelmet", ""], ["_ownNVG", ""]];
    _own set [4, [[_ownVest, _vest param [1, []]], []] select (_ownVest == "")];
    if ((_own select 6) == "") then {_own set [6, _ownHelmet];};
    if ((_linked param [5, ""]) == "") then {_linked set [5, _ownNVG];};
};
if ((_own select 4) isEqualTo []) then {
    // A carrier beside him is in the extended part (ACME_equipment_v1, entry 4: [record, class, contents]), and is put
    // back on from there, as long as the vest slot is empty. What counts is what is in it now: treatments and others take
    // from it, and the record made when it came off is no ledger (ACME_fnc_carrierCargoSnapshot).
    private _info = if (_extra isEqualType []) then {createHashMapFromArray _extra} else {+_extra};
    private _equipment = +(_info getOrDefault ["ACME_equipment_v1", []]);
    private _cargo = _unit getVariable ["ACME_carrierCargo", objNull];
    if (!isNull _cargo && {!((_cargo getVariable ["ACME_carrierPatient", objNull]) isEqualTo _unit)}) then {_cargo = objNull;};
    if (isNull _cargo) then {
        if ((_equipment param [4, []]) isEqualTo []) then {
            {
                private _off = _unit getVariable [_x, []];
                if (count _off == 2 && {!(_unit getVariable [_x + "Settled", false])}) exitWith {
                    // (its cargo is gone: the empty carrier. A record of an older version has no cargo, and is all there is)
                    _own set [4, [+_off, [_off select 0, []]] select (_unit getVariable [_x + "Live", false])];
                };
            } forEach ["ACME_chestAccess_vestLoadout", "ACME_CS_vestLoadout", "ACME_headElev_vestLoadout"];
        };
    } else {
        private _record = _cargo getVariable ["ACME_carrierSavedVar", ""];
        private _class = (_unit getVariable [_record, []]) param [0, ""];
        // (the kit he was strapped in with knows the contents of that moment: read again)
        private _fresh = _kept isNotEqualTo [] || {(_equipment param [4, []]) isEqualTo []};
        if (_class != "" && {_fresh}) then {
            private _tree = if (count _equipment > 4) then {[_cargo, 0, true] call ACME_fnc_equipmentCargoSnapshot} else {[]};
            if (_tree isNotEqualTo []) then {
                _equipment set [4, [_record, _class, _tree]];
            } else {
                // (no extended part could be made just now: worn, with the plain contents)
                private _rows = {
                    params ["_items", "_magazines", "_weapons", "_children"];
                    (_items apply {[_x, 1]}) + (_magazines apply {[_x select 0, 1, _x select 1]}) + (_weapons apply {[_x, 1]})
                        + (_children apply {[_x select 0, _x select 1]})
                };
                _own set [4, [_class, ([_cargo] call ACME_fnc_carrierCargoSnapshot) call _rows]];
                if (count _equipment > 4) then {_equipment set [4, []];};
            };
            _info set ["ACME_equipment_v1", _equipment];
            _extra = _info;
        };
    };
};
if ((_own select 7) != "" && {getNumber (configFile >> "CfgGlasses" >> (_own select 7) >> "ACME_examGloves") == 1}) then {
    _own set [7, _unit getVariable ["ACME_examGloves_facewear", ""]];
};
// (and the uniform without gloves of its own that he wears under them is not his: [.., his, the other, ..])
(_unit getVariable ["ACME_examGloves_state", []]) params ["", ["_ownUniform", ""], ["_gloveUniform", ""]];
if (_ownUniform isEqualType "" && {_ownUniform != ""} && {((_own select 3) param [0, ""]) isEqualTo _gloveUniform}) then {
    (_own select 3) set [0, _ownUniform];
};
{
    if (_forEachIndex < 2 && {_x isNotEqualTo []} && {(_own select _forEachIndex) isEqualTo []}) then {_own set [_forEachIndex, +_x];};
} forEach (_unit getVariable ["ACME_hang_savedWeaponSlots", []]);
[_own, _extra]
