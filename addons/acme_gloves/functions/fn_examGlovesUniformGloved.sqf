// Whether a unit's uniform has gloves drawn into its model (which the game cannot take off): then no nitrile gloves are
// shown on it, for they would lie inside those gloves and show through in patches (2026-12-06, mavis: "the gloves get
// laid over the top of other gloves, we need to remedy this"; chose no nitrile gloves on those uniforms).
// The game gives no positions from a character's drawn model (Arma 2.22: selectionPosition is [0,0,0] for every
// selection of a visual level of detail, on a unit and on a simple object; in-game rounds 18 and 19), so the hands
// cannot be measured. What can be read:
//   - the model has no bare skin at all (no selection "hl", which is painted with the face's skin): gloved. In the survey of the
//     game's own uniforms (rounds 19 and 20) this took one bare-handed model for a gloved one, excepted below;
//   - the game's own models that keep some bare skin (a neck) and have gloves, full or fingerless: listed here, by
//     looking at each (ACME_examGloves_glovedModels; a mission or another mod may add model paths to it, lower case,
//     without the leading backslash and without ".p3d").
// A model that is neither is taken as bare-handed (gloves are shown). Read from the unit itself, which wears the model.
params ["_unit"];
private _uniform = uniform _unit;
if (_uniform isEqualTo "") exitWith {false};
private _class = getText (configFile >> "CfgWeapons" >> _uniform >> "ItemInfo" >> "uniformClass");
private _model = toLowerANSI getText (configFile >> "CfgVehicles" >> _class >> "model");
if (_model isEqualTo "") exitWith {false};
if (_model select [0, 1] isEqualTo "\") then {_model = _model select [1];};
if (_model select [count _model - 4] isEqualTo ".p3d") then {_model = _model select [0, count _model - 4];};
private _cache = missionNamespace getVariable "ACME_examGloves_glovedCache";
if (isNil "_cache") then {_cache = createHashMap; ACME_examGloves_glovedCache = _cache;};
if (_model in _cache) exitWith {_cache get _model};
private _known = missionNamespace getVariable "ACME_examGloves_glovedModels";
if (isNil "_known") then {
    _known = [
        // full gloves
        "a3\characters_f\blufor\b_soldier_01",
        "a3\characters_f\blufor\b_soldier_02",
        "a3\characters_f\blufor\b_soldier_03",
        "a3\characters_f\blufor\b_sniper",
        "a3\characters_f\civil\c_driver_f",
        "a3\characters_f_epa\blufor\b_soldier_survival_01",
        "a3\characters_f_epb\guerrilla\ig_guerrilla5_1",
        "a3\characters_f_exp\blufor\b_ctrg_soldier_02_f",
        "a3\characters_f_exp\blufor\b_ctrg_soldier_03_f",
        "a3\characters_f_kart\civil\c_driver_f",
        "a3\characters_f_mark\blufor\b_fullghillie_f",
        "a3\characters_f_mark\indep\i_fullghillie_f",
        "a3\characters_f_mark\opfor\o_fullghillie_f",
        "a3\characters_f_exp\opfor\o_viper",
        // fingerless gloves
        "a3\characters_f\civil\c_looterjacket_01_f",
        "a3\characters_f_beta\indep\ia_soldier_01",
        "a3\characters_f_beta\indep\ia_soldier_02",
        "a3\characters_f_beta\indep\ia_sniper",
        "a3\characters_f_enoch\uniforms\i_e_soldier_01_f",
        "a3\characters_f_enoch\uniforms\i_e_soldier_01_tanktop_f",
        "a3\characters_f_epb\guerrilla\ig_guerrilla4_1",
        "a3\characters_f_bootcamp\guerrilla\ig_guerrilla_6_1"
    ];
    ACME_examGloves_glovedModels = _known;
};
private _gloved = _model in _known;
// bare hands on a model without "hl" (its skin is painted with the uniform: the game's story characters)
private _bare = ["a3\characters_f\civil\c_nikos", "a3\characters_f_epc\civil\c_nikos_aged"];
if (!_gloved && {!(_model in _bare)}) then {
    // the finest level of detail that is drawn, by its resolution (selectionNames takes no index)
    private _resolutions = ((allLODs _unit) apply {_x select 2}) select {_x < 900};
    if (_resolutions isNotEqualTo []) then {
        private _names = (_unit selectionNames (selectMin _resolutions)) apply {toLowerANSI _x};
        // a list with the hand in it is one that was read; then no "hl" means no bare skin
        _gloved = "lefthand" in _names && {!("hl" in _names)};
    };
};
_cache set [_model, _gloved];
_gloved
