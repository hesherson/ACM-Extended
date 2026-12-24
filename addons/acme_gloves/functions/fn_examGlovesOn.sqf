// Put exam gloves on a medic who starts treating a casualty (where the medic is local), or keep the pair on: the
// medic's own facewear is kept and given back by ACME_fnc_examGlovesOff, and a uniform with gloves is changed to the
// same uniform without them (its ACE AX variant, or its twin model; setting ACME_examGloves_hideOwn) or has its gloves
// selection hidden; on a uniform with gloves drawn into its model and no way to take them off no gloves are shown
// (ACME_fnc_examGlovesUniformGloved). A medic in a CBRN gas mask keeps the mask on and gets no
// gloves shown. Moving on to another casualty, the medic changes into a clean pair (ACME_examGloves_freshPerPatient).
//
// The medic's ACME_examGloves_state, while gloved (on the medic's machine):
//   0 own facewear, 1 own uniform ("" when not changed), 2 the uniform worn instead, 3 color (0..4),
//   4 blood (0..1), 5 stage (0..6), 6 the casualty, 7 when last treating (CBA_missionTime),
//   8 whether the medic chose this pair in the arsenal (then its color is kept, and a clean pair stays on after),
//   9 tearing (0 whole, 1 nicked, 2 split, 3 torn, 4..6 stripped), 10 wear from treatments on the present casualty with this pair (ACME_fnc_examGlovesWear),
//   11 the uniform's own gloves selections hidden for the time, [[index, texture], ...], 12 the uniform they are on
// and, public, ACME_examGloves_facewear: the own facewear, which ACM's eye protection and CBRN checks read instead of
// the gloves while they are on.
params ["_unit", ["_patient", objNull]];
if (!local _unit || {!alive _unit} || {!(missionNamespace getVariable ["ACME_examGloves_enabled", true])}) exitWith {false};
if (!isNull objectParent _unit && {!isNull _patient} && {objectParent _unit isNotEqualTo objectParent _patient}) exitWith {false};

private _pickColor = {
    private _c = missionNamespace getVariable ["ACME_examGloves_color", 0];
    if (_c isEqualType "") then {_c = parseNumber _c};
    [_c, floor random 5] select (_c > 4)
};

private _state = _unit getVariable ["ACME_examGloves_state", []];
if (_state isNotEqualTo []) exitWith {
    // a treatment begun while the gloves were being pulled off: the doff is cancelled and the pair stays on
    if (_unit getVariable ["ACME_examGloves_ripping", false]) then {
        _unit setVariable ["ACME_examGloves_ripping", nil];
        if ((toLowerANSI (gestureState _unit)) find "acme_glovesoff" == 0) then {_unit switchGesture ["GestureEmpty", 0, 1, false];};
    };
    private _was = _state select 6;
    if (!isNull _patient && {_patient isNotEqualTo _was}) then {
        if (!isNull _was && {_patient isNotEqualTo _unit} && {missionNamespace getVariable ["ACME_examGloves_freshPerPatient", true]}) then {
            // a new casualty: a clean pair
            if !(_state param [8, false]) then {_state set [3, call _pickColor];};
            _state set [4, 0];
            _state set [5, 0];
            _state set [9, 0];
            _state set [10, 0];
            private _class = [_state select 3, 0] call ACME_fnc_examGlovesClass;
            if (goggles _unit isNotEqualTo _class) then {_unit addGoggles _class; if (goggles _unit isNotEqualTo _class) then {removeGoggles _unit; _unit addGoggles _class;};};
        };
        _state set [6, _patient];
    };
    _state set [7, CBA_missionTime];
    _unit setVariable ["ACME_examGloves_state", _state];
    true
};

private _facewear = goggles _unit;
private _color = -1;
if (getNumber (configFile >> "CfgGlasses" >> _facewear >> "ACME_examGloves") == 1) then {
    private _kept = _unit getVariable "ACME_examGloves_facewear";
    if (isNil "_kept") then {
        // Nitrile Gloves the medic put on in the arsenal: they stay on, in their own color; after treating, a clean
        // pair of that color
        _color = ["blue", "purple", "black", "khaki", "grey"] find getText (configFile >> "CfgGlasses" >> _facewear >> "ACME_examGlovesColor");
        _facewear = [_color max 0, 0] call ACME_fnc_examGlovesClass;
    } else {
        // a pair left on by an earlier session that did not end (a crash, a saved game): its own facewear is recorded
        _facewear = _kept;
    };
};
private _ppe = missionNamespace getVariable ["ACM_cbrn_PPE_List", createHashMap];
if (_facewear in (_ppe getOrDefault ["gasmask", []])) exitWith {false};

private _chosen = _color >= 0;
if (!_chosen) then {_color = call _pickColor;};
private _ownUniform = "";
private _variant = "";
private _hidden = [];
if (missionNamespace getVariable ["ACME_examGloves_hideOwn", true]) then {
    // the uniform without its gloves: by ACE AX, or else its twin model
    _variant = [_unit] call ACME_fnc_examGlovesUniformVariant;
    if (_variant isEqualTo "") then {_variant = [_unit] call ACME_fnc_examGlovesUniformTwin;};
    if (_variant isNotEqualTo "") then {
        private _own = uniform _unit;
        if ([_unit, _variant] call ACME_fnc_examGlovesSwapUniform) then {_ownUniform = _own;} else {_variant = "";};
    };
    // no such uniform: gloves that are a selection of their own are not drawn for the time
    if (_variant isEqualTo "") then {_hidden = [_unit] call ACME_fnc_examGlovesHideSelections;};
};
// gloves drawn into the uniform's model, and no way to take them off: no nitrile gloves are shown (they would lie
// inside the uniform's gloves). A pair the medic chose in the arsenal is left as it is.
if (_variant isEqualTo "" && {_hidden isEqualTo []} && {!_chosen}
    && {!(missionNamespace getVariable ["ACME_examGloves_overGloved", false])}
    && {[_unit] call ACME_fnc_examGlovesUniformGloved}) exitWith {false};
_unit setVariable ["ACME_examGloves_facewear", _facewear, true];
removeGoggles _unit;
_unit addGoggles ([_color, 0] call ACME_fnc_examGlovesClass);
[_unit, "on"] call ACME_fnc_examGlovesGesture;
_unit setVariable ["ACME_examGloves_state", [_facewear, _ownUniform, _variant, _color, 0, 0, _patient, CBA_missionTime, _chosen, 0, 0, _hidden, uniform _unit]];

private _units = missionNamespace getVariable ["ACME_examGloves_units", []];
_units pushBackUnique _unit;
ACME_examGloves_units = _units;
if ((missionNamespace getVariable ["ACME_examGloves_pfh", -1]) < 0) then {
    ACME_examGloves_pfh = [{call ACME_fnc_examGlovesTick}, 1] call CBA_fnc_addPerFrameHandler;
};
true
