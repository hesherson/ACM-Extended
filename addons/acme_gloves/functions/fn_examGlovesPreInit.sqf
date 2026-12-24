// Nitrile gloves (acme_gloves): settings. A medic who starts a treatment puts on a pair of nitrile exam gloves (over a bare hand
// or a thin glove; an ACE AX uniform's own gloves are taken off for the while), they get bloody with the bloody
// treatments, and they come off again a while after the last treatment, giving back what was there before.

[
    "ACME_examGloves_enabled",
    "CHECKBOX",
    ["Nitrile gloves", "When ON, a medic treating a casualty wears nitrile gloves (in the facewear slot), which get bloody with bandaging, packing, direct pressure, chest tubes, suturing and the like, and comes out of them a while after the last treatment. A CBRN gas mask is never taken off for them."],
    ["ACME: Equipment", "Nitrile gloves"],
    true,
    1,
    {},
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_color",
    "LIST",
    ["Glove color", "The color of your own nitrile gloves. It is yours alone (each player picks their own) and everyone sees it. A pair you chose in the arsenal keeps its own color."],
    ["ACME: Equipment", "Nitrile gloves"],
    [[0, 1, 2, 3, 4, 5], ["Blue", "Purple", "Black", "Khaki", "Gray", "Random, a new color for each pair"], 0],
    0,
    {
        // changed while gloved: the pair on now changes color too, blood and all
        params ["_value"];
        if (isNull player || {!hasInterface}) exitWith {};
        private _state = player getVariable ["ACME_examGloves_state", []];
        if (_state isEqualTo [] || {_state param [8, false]}) exitWith {};
        if (_value isEqualType "") then {_value = parseNumber _value};
        _state set [3, [_value, floor random 5] select (_value > 4)];
        player setVariable ["ACME_examGloves_state", _state];
        private _class = [_state select 3, _state select 5, _state param [9, 0]] call ACME_fnc_examGlovesClass;
        if (goggles player isNotEqualTo _class) then {player addGoggles _class; if (goggles player isNotEqualTo _class) then {removeGoggles player; player addGoggles _class;};};
    },
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_hideOwn",
    "CHECKBOX",
    ["Take off uniform gloves", "When ON, a uniform with gloves is changed to the same uniform without gloves while the nitrile gloves are on, and back afterward (ACE AX glove options, glove and no-glove twins, hideable glove parts)."],
    ["ACME: Equipment", "Nitrile gloves"],
    true,
    0,
    {},
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_overGloved",
    "CHECKBOX",
    ["Nitrile gloves over built-in gloves", "Some uniforms have gloves drawn into their model that cannot be taken off. When OFF (default), no nitrile gloves are shown on those uniforms. When ON, they are shown anyway and the uniform's gloves poke through them."],
    ["ACME: Equipment", "Nitrile gloves"],
    false,
    0,
    {},
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_gestures",
    "CHECKBOX",
    ["Glove gestures", "When ON, a medic touches each hand to pull the gloves on when starting to treat, and rips them off when walking away from the casualty (as far as an IV line reaches)."],
    ["ACME: Equipment", "Nitrile gloves"],
    true,
    1,
    {},
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_tearActions",
    "SLIDER",
    ["Treatments until gloves tear", "How many treatments one pair can do on the same casualty before it starts to tear (small nicks); twice as many and the tears split wider, three times and it is torn open. Further wear strips the fingers in three more steps. A check counts half, and so does a treatment cut short; each hold begun (direct pressure, CPR, bagging) counts one. A fresh pair for a new casualty starts whole. 0: they never tear."],
    ["ACME: Equipment", "Nitrile gloves"],
    [0, 30, 6, 0],
    1,
    {},
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_linger",
    "SLIDER",
    ["Keep gloves on (seconds)", "How long the gloves stay on after the last treatment, while the medic is still near the casualty or in the medical menu."],
    ["ACME: Equipment", "Nitrile gloves"],
    [10, 300, 60, 0],
    1,
    {},
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_freshPerPatient",
    "CHECKBOX",
    ["New pair for each casualty", "When ON, a medic who moves on to another casualty changes into a clean pair."],
    ["ACME: Equipment", "Nitrile gloves"],
    true,
    1,
    {},
    false
] call CBA_fnc_addSetting;

[
    "ACME_examGloves_bloodRate",
    "SLIDER",
    ["Blood on gloves", "How fast the gloves get bloody. 1 is the default; 0 keeps them clean."],
    ["ACME: Equipment", "Nitrile gloves"],
    [0, 4, 1, 2],
    1,
    {},
    false
] call CBA_fnc_addSetting;
